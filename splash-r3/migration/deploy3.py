from pathlib import Path
import os,sys,json,shutil,hashlib,subprocess,time,re
from control import root,log,lock,owner,action,conflict,native,bound
app=Path('/Applications/千问4 · OpenCode.app')
proj=Path.home()/'OpenCode-Qwen4-Local'
files=[proj/'opencode.json',proj/'.opencode/opencode.json']
production=root/'active-r3'
releases=root/'backups-R3'
candidate=root/'R3.bundle'
ready=root/'approved-r3.json'
names=['project','layer']
def check(b,msg='切换前校验不符'):
 if not b:raise RuntimeError(msg)
def digest(data):return hashlib.sha256(data).hexdigest()
def sha(p):return digest(p.read_bytes())
def apphash(p):
 return {str(f.relative_to(p)):sha(f) for f in sorted(p.rglob('*')) if f.is_file() and f.name!='.DS_Store'}
def verify(p):
 subprocess.run(['/usr/bin/codesign','--verify',str(p)],check=True)
def copy(src,dst):
 check(not dst.exists())
 subprocess.run(['/usr/bin/ditto',str(src),str(dst)],check=True)
 verify(dst)
 check(apphash(src)==apphash(dst))
def write(p,b,mode=0o600):
 tmp=p.parent/('.r3-'+str(time.time_ns()))
 with tmp.open('xb') as f:
  f.write(b);os.fsync(f.fileno())
 tmp.chmod(mode);os.replace(tmp,p)
def unwind(before,post,now):
 if before==post:return now
 if now==post or now==before:return before
 check(all(isinstance(i,dict) for i in (before,post,now)),'配置已有其他改动，保留现状')
 result=dict(now)
 for k in set(before)|set(post):
  if k in before and k in post and before[k]==post[k]:continue
  if k not in before:
   if k in now:
    # Remove only the commands and keys inserted by this migration.
    if isinstance(post[k],dict) and isinstance(now[k],dict):
     val=unwind({},post[k],now[k])
     if val:result[k]=val
     else:result.pop(k)
    else:check(now[k]==post[k]);result.pop(k)
  elif k not in post:
   check(k not in now or now[k]==before[k]);result[k]=before[k]
  else:
   check(k in now);result[k]=unwind(before[k],post[k],now[k])
 return result
def deploy(on):
 check(not any(x.endswith('/OpenCode.app/Contents/MacOS/OpenCode') for x in subprocess.check_output(['/bin/ps','-axo','comm='],text=True).splitlines()),'请先退出 OpenCode')
 check(not conflict() and not native(),'有其他引擎占用')
 gate=lock(Path.home()/'Library/Application Support/OpenCode Qwen4 Lifecycle/launcher.lock')
 desk=lock('desktop.lock')
 if owner():action('stop')
 serial=lock('action.lock')
 check(not owner() and not bound() and not conflict())
 check(on!=production.exists(),'已经是目标版本')
 check(not app.is_symlink() and all(p.is_file() and not p.is_symlink() for p in files))
 verify(app)
 old=[p.read_bytes() for p in files]
 modes=[p.stat().st_mode&0o777 for p in files]
 releases.mkdir(exist_ok=True)
 txn=releases/str(time.time_ns());txn.mkdir()
 for n,data in zip(names,old):(txn/(n+'.before')).write_bytes(data)
 copy(app,txn/'backup.bundle')
 if on:
  manifest=json.loads(ready.read_text());check(manifest['passed'] is True)
  check(manifest['before']==[digest(x) for x in old] and manifest['app']==apphash(app))
  new=[(root/('r3-'+n+'.json')).read_bytes() for n in names]
  check(manifest['after']==[digest(x) for x in new] and manifest['next']==apphash(candidate))
  source=candidate
 else:
  name=production.read_text()
  check(re.fullmatch('[0-9]{12,25}',name));before=releases/name
  source=before/'backup.bundle'
  check(apphash(source)==apphash(before/'prior.bundle') and apphash(candidate)==apphash(app))
  new=[]
  for n,now in zip(names,old):
   orig=(before/(n+'.before')).read_bytes();post=(before/(n+'.after')).read_bytes()
   if now==post:new.append(orig)
   else:new.append((json.dumps(unwind(json.loads(orig),json.loads(post),json.loads(now)),ensure_ascii=False,indent=2)+'\n').encode())
 for n,data in zip(names,new):(txn/(n+'.after')).write_bytes(data)
 staged=app.parent/('.qwen4-stage-'+txn.name+'.bundle')
 copy(source,staged)
 check(all(p.read_bytes()==b for p,b in zip(files,old)))
 stash=txn/'prior.bundle'
 try:
  app.rename(stash);staged.rename(app)
  for p,b,m in zip(files,new,modes):write(p,b,m)
  verify(app);check(all(p.read_bytes()==b for p,b in zip(files,new)))
  if on:write(production,txn.name.encode())
  else:production.unlink()
  log('R3 switched','Splash' if on else 'oMLX',txn.name)
 except BaseException:
  if stash.exists():
   if app.exists():app.rename(txn/'failed.bundle')
   stash.rename(app)
  for p,b,m in zip(files,old,modes):write(p,b,m)
  if on:production.unlink(missing_ok=True)
  else:write(production,name.encode())
  raise
if __name__=='__main__':
 check(sys.argv[1:] in (['install'],['rollback']))
 deploy(sys.argv[1]=='install')
