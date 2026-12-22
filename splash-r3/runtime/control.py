#!/usr/bin/python3
import json,fcntl,os,re,signal,subprocess,sys,socket,time,urllib.request as u
from pathlib import Path
os.umask(0o077)
root=Path(__file__).resolve().parent
os.chdir(root)
port=18193
addr='http://127.0.0.1:18193/'
py='/usr/bin/python3'
runtime=Path.home()/'Library/Application Support/Qwen4 Local Runtime V3'
def get(url='status',body=None,timeout=4):
 return json.load(u.urlopen(u.Request(addr+url,None if body is None else json.dumps(body).encode(),headers={'Content-Type':'application/json'}),timeout=timeout))
def log(*s):
 with open('events.log','a') as f:print(time.strftime('%Y-%m-%d %H:%M:%S'),*s,file=f)
def lock(name,flag=fcntl.LOCK_EX):
 f=open(name,'a' if isinstance(name,str) else 'rb')
 try:fcntl.flock(f,flag|fcntl.LOCK_NB)
 except OSError:raise RuntimeError('服务正在切换或已有其他实例')
 return f
def bound(p=port):
 with socket.socket() as s:
  s.settimeout(.35)
  return s.connect_ex(('127.0.0.1',p))==0
def process(pid):
 return subprocess.run(['/bin/ps','-p',str(pid),'-o','lstart=,comm='],capture_output=True,text=True).stdout.strip()
def owner():
 try:
  m=json.loads(Path('owner.json').read_text())
  if m['birth'] and m['birth']==process(m['pid']) and str(root/'cli')+'/' in m['birth']:return m['pid']
 except (OSError,ValueError,KeyError):pass
def conflict():
 return any(bound(x) for x in (18085,18191,18192)) or '/Applications/千问4 · OpenCode.app/Contents/MacOS/Launcher' in subprocess.check_output(['/bin/ps','-axo','comm='],text=True).splitlines()
def native():
 if not bound(8000):return False
 try:
  key=json.load(open(Path.home()/'.omlx/settings.json'))['auth']['api_key']
  r=json.load(u.urlopen(u.Request('http://127.0.0.1:8000/api/status',headers={'Authorization':'Bearer '+key}),timeout=2))
  return bool(r['loaded_models'] or any(r[k] for k in ['active_requests','waiting_requests','models_loading']))
 except Exception:return True
def mem():
 t=subprocess.check_output(['/usr/sbin/sysctl','-n','kern.memorystatus_vm_pressure_level','vm.swapusage'],text=True)
 return int(t.splitlines()[0]),float(re.search(r'used = ([\d.]+)M',t)[1])
def supervise():
 lease=lock(runtime/'setup.lock',fcntl.LOCK_SH)
 sessions=lock(runtime/"sessions.lock",fcntl.LOCK_SH)
 single=lock('service.lock')
 if conflict() or native() or bound() or mem()[0]!=1:raise RuntimeError('其他引擎正在运行或系统内存压力偏高')
 base=mem()[1]
 with open('engine.log','a',buffering=1) as lf:
  p=subprocess.Popen(['/bin/bash','start.sh'],stdout=lf,stderr=lf,start_new_session=True)
  print('R2START '+json.dumps(dict(time=time.time(),pid=p.pid,limit=int(Path("concurrency.txt").read_text()))),file=lf)
  try:
   def end(*_):
    if p.poll() is None:p.terminate()
   signal.signal(signal.SIGTERM,end)
   for _ in range(120):
    b=process(p.pid)
    if str(root/'cli')+'/' in b:break
    if p.poll()!=None:raise RuntimeError('启动失败')
    time.sleep(.05)
   if str(root/'cli')+'/' not in b:raise RuntimeError('未能确认引擎归属')
   Path('owner.tmp').write_text(json.dumps(dict(pid=p.pid,birth=b,guard=os.getpid(),swap_base=base)))
   os.replace('owner.tmp','owner.json')
   n=0;i=0
   while p.poll() is None:
    pressure,sw=mem(); n=n+1 if pressure>1 else 0
    if i%5==0 or pressure!=1:
     with open('pressure.log','a') as f:print(round(time.time(),2),p.pid,pressure,sw,round(sw-base,2),file=f)
    if pressure>=4 or n>=6 or sw-base>512 or conflict() or (i%5==0 and native()):
     log('protective stop',p.pid,pressure,sw);Path('protect').write_text(str(p.pid));break
    time.sleep(2);i+=1
  finally:
   if p.poll() is None:p.terminate()
   p.wait(timeout=45);log('ended',p.pid,p.returncode)
def validate():
 if not owner():raise RuntimeError('不是本入口管理的进程')
 s=get();m=get('v1/models')['data'][0];cfg=s['memory_plan']['model']
 if not(s['ready'] and m['id']=='Qwen4-35B-A3B-oQ8e-mtp' and m['vision'] and m['max_model_len']==205824 and m['reasoning']['default']=='xhigh' and s['identity']['cache']['activations']=='bf16' and cfg['kv_format']=='bf16' and cfg['state_format']=='fp32' and s['identity']['cache']['cached_states']=='exact' and s['streamed_experts'] is None and s['verify_rows']=='all' and s['memory_plan']['budget'].get('draft_weights_bytes') and s['memory_plan']['budget']['concurrent_requests']==int(Path('concurrency.txt').read_text()) and not s['ane_ffn']['split_commands']):raise RuntimeError('实际精度、上下文或专家配置不符合要求')
 return s
def idle(s):
 if s['active_requests'] or any(s.get('admission',{}).get(k,0) for k in ('waiting','waiting_memory','waiting_concurrency')) or s.get('scheduler',{}).get('queued'):raise RuntimeError('有活动或等待中的请求，未中断，请稍后重试')
def start():
 if owner():return validate()
 if bound() or conflict() or native():raise RuntimeError('检测到其他推理实例或端口占用，已保留原服务')
 with open('supervisor.log','a') as logf:
  g=subprocess.Popen([py,'control.py','_serve'],stdin=subprocess.DEVNULL,stdout=logf,stderr=logf,start_new_session=True)
 for _ in range(200):
  if g.poll()!=None:raise RuntimeError('启动失败，请检查 supervisor.log 和 engine.log')
  try:
   if owner() and get('health',timeout=.6)['status']=='ok':
    try:return validate()
    except RuntimeError:
     g.terminate();raise
  except OSError:pass
  time.sleep(.5)
 g.terminate()
 raise RuntimeError('服务就绪超时')
def stop():
 pid=owner()
 if not pid:
  if bound():raise RuntimeError('端口由外部实例持有，未操作')
  return
 idle(get())
 if owner()!=pid:raise RuntimeError('实例已变化')
 os.kill(pid,signal.SIGTERM)
 for _ in range(150):
  if not owner() and not bound():
   try:tmp=lock('service.lock');return
   except RuntimeError:pass
  time.sleep(.2)
 raise RuntimeError('正在等待服务释放')
def action(a):
 if a=='_serve':return supervise()
 if a=='status':
  print(json.dumps(dict(pid=owner(),online=bound(),limit=int(Path('concurrency.txt').read_text()))));return
 ctl=lock('action.lock')
 if a in ['start','load']:
  Path('manual-stop').unlink(missing_ok=True)
  s=start()
  if s['weights']['released']:
   get('v1/chat/completions',{'model':'Qwen4-35B-A3B-oQ8e-mtp','messages':[{'role':'user','content':'只回复 OK'}],'temperature':0,'max_tokens':16384,'chat_template_kwargs':{'reasoning_effort':'xhigh','preserve_thinking':True}},timeout=90)
   if validate()['weights']['released']:raise RuntimeError('未能唤醒模型')
 elif a=='stop':stop();Path('manual-stop').touch()
 elif a=='restart':stop();Path('manual-stop').unlink(missing_ok=True);start()
 elif a=='unload':
  idle(validate())
  if not get('v1/memory/release',{},30)['released']:raise RuntimeError('模型尚未释放')
 elif a=='clear_cache':
  if owner() or bound():raise RuntimeError('请先停止服务，避免清理正在使用的缓存')
  lease=lock('service.lock')
  cache=root/'cache'
  if cache.is_symlink() or not cache.is_dir():raise RuntimeError('缓存目录异常')
  name=root/('Splash-R2-cache-'+str(time.time_ns()))
  cache.rename(name);cache.mkdir()
  subprocess.run(['/usr/bin/trash',str(name)],check=True)
 elif a=='concurrency':
  n=sys.argv[2]
  if n not in Path('allowed.txt').read_text().strip().split(',') or n not in ('1','2','4','6','8'):raise RuntimeError('该并发上限尚未验证')
  file=Path('concurrency.txt');old=file.read_text()
  online=bool(owner())
  if online:stop()
  file.write_text(n)
  try:
   if online:start()
  except Exception:
   file.write_text(old)
   if online and not owner():start()
   raise
 else:raise RuntimeError('未知操作')
 log(a,'ok');print('操作完成')
if __name__=='__main__':
 try:action(sys.argv[1])
 except Exception as e:
  log('failed',sys.argv[1],type(e).__name__)
  if sys.argv[1]=='_serve':raise
  print(str(e) if isinstance(e,RuntimeError) else '服务无法完成操作，请查看运行日志');sys.exit(1)
