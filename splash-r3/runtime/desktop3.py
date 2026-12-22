import sys,os,re,signal,time,subprocess,sqlite3,json,urllib.parse
from pathlib import Path
from control import root,log,owner,lock,validate,get,action
from view import start as watch
home=Path.home()
prod=(root/'active-r3').exists()
project=home/'OpenCode-Qwen4-Local' if prod else root/'Agent-R3'
model='Qwen4-35B-A3B-oQ8e-mtp'
oc='/Applications/OpenCode.app'
def desktop():return oc+'/Contents/MacOS/OpenCode' in subprocess.check_output(['/bin/ps','-axo','comm='],text=True).splitlines()
def db():
 return sqlite3.connect((home/'.local/share/opencode/opencode.db').as_uri()+'?mode=ro',uri=True,timeout=4)
def verify():
 c=json.load(open(project/'opencode.json'))
 for k in ('omlx-local','omlx-summary'):
  assert c['providers'][k]['settings']['baseURL']=='http://127.0.0.1:18193/v1'
  m=c['providers'][k]['models'][model]
  assert m['limit']=={'context':205824,'input':189440,'output':16384} and m['body']['max_tokens']==16384
 assert c['model']=='omlx-local/'+model and c['providers']['omlx-local']['models'][model]['body']['chat_template_kwargs']['preserve_thinking']
 assert c['providers']['omlx-local']['models'][model]['body']['chat_template_kwargs']['reasoning_effort']=='xhigh'
 layer=json.load(open(project/'.opencode/opencode.json'))
 assert c['agents']['compaction']['model']==layer['agents']['compaction']['model']=='omlx-summary/'+model
 assert layer['model']=='omlx-local/'+model+'#xhigh'
 assert 'omlx-summary' not in layer['providers']
 assert c['providers']['omlx-summary']['models'][model]['body']['chat_template_kwargs']['enable_thinking'] is False
 assert layer['providers']['omlx-local']['models'][model]['body']['chat_template_kwargs']==dict(reasoning_effort='xhigh',preserve_thinking=True,enable_thinking=True)
def enter():
 url='opencode://open-project?'+urllib.parse.urlencode({'directory':str(project)})
 with db() as d:
  for sid,m in d.execute('select id,model from session_v2 where directory=? and parent_id is null and time_archived is null order by time_updated desc limit 50',(str(project),)):
   m=json.loads(m or '{}') or {}
   if m.get('id')==model and m.get('providerID')=='omlx-local' and m.get('variant')=='xhigh' and re.fullmatch('[A-Za-z0-9_-]{4,128}',sid):
    url='opencode://session/'+sid
    break
 subprocess.run(['/usr/bin/open','-a',oc,url],check=True)
 log('R3 desktop entered',prod,'session' in url)
def use():
 global reopen
 verify()
 sessionlock=lock(home/'Library/Application Support/OpenCode Qwen4 Lifecycle/launcher.lock')
 local=lock('desktop.lock')
 if not (root/'lab-mode').exists():watch()
 had=owner()
 action('start')
 own=not had or prod
 pid=owner();validate()
 try:
  enter()
  for i in range(100):
   if desktop():break
   time.sleep(.35)
  else:raise RuntimeError('OpenCode 未启动')
  # Open once per production launch. Reopen signals only refocus OpenCode.
  if prod and not (root/'lab-mode').exists():
   try:
    from view import running, url as dashboard_url
    if running():
     subprocess.run(['/usr/bin/open',dashboard_url],check=True,timeout=5)
     log('R3 dashboard opened')
    else:log('R3 dashboard unavailable')
   except Exception as exc:
    log('R3 dashboard error',type(exc).__name__)
  recovered=False
  while True:
   if reopen:reopen=False;enter()
   if not desktop():
    time.sleep(3)
    if desktop():continue
    if owner() and get()['active_requests']:continue
    break
   if not owner():
    if (root/'manual-stop').exists() or (root/'protect').exists() and (root/'protect').read_text()==str(pid):
     if not (root/'manual-stop').exists():break
    elif not recovered:
     time.sleep(4)
     if not owner() and not (root/'manual-stop').exists():
      for i in range(60):
       try:
        if owner() or (root/'manual-stop').exists():break
        action('start');break
       except RuntimeError as ex:
        if '正在切换' not in str(ex):raise
        time.sleep(1)
     recovered=True
    else:raise RuntimeError('服务再次异常退出')
   if owner():pid=owner()
   time.sleep(1.5)
 finally:
  log('R3 desktop end',own)
  if own and owner() and not desktop():
   for _ in range(60):
    if not owner() or desktop():break
    try:
     action('stop')
     break
    except RuntimeError:time.sleep(2)
reopen=False
def again(*a):
 global reopen
 reopen=True
signal.signal(signal.SIGUSR1,again)
try:use()
except Exception as e:
 log('R3 desktop error',type(e).__name__);raise
