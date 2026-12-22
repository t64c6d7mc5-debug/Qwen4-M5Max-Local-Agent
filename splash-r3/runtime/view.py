import os,sys,subprocess,json,time,urllib.request as u
from pathlib import Path
root=Path(__file__).resolve().parent
os.chdir(root);os.umask(0o077)
url='http://127.0.0.1:18194/'
def running():
 try:
  j=json.load(u.urlopen(url+'health',timeout=1))
  return j['ok'] and j['service']=='splash-r2-monitor' and str(root/'monitor.py') in subprocess.check_output(['/bin/ps','-p',str(j['pid']),'-o','command='],text=True)
 except Exception:return False
def start():
 if not running():
  with open('monitor.log','a') as f:
   subprocess.Popen(['/usr/bin/python3',str(root/'monitor.py')],cwd=root,stdin=subprocess.DEVNULL,stdout=f,stderr=f,start_new_session=True)
  for _ in range(80):
   if running():break
   time.sleep(.15)
  else:raise RuntimeError('监管服务无法启动')
if __name__=='__main__':
 start()
 if '--background' not in sys.argv:subprocess.run(['/usr/bin/open',url],check=True)
