import os,time,sys,json,urllib.request as u,subprocess,re
from pathlib import Path
os.umask(0o077)
T=Path.home()/'Library/Application Support/Qwen4 Splash R3 Public'
def system():
 l=subprocess.check_output(['/usr/sbin/sysctl','-n','kern.memorystatus_vm_pressure_level','vm.swapusage'],text=True)
 return int(l.splitlines()[0]),float(re.search('used = ([0-9.]+)M',l)[1])
def snap():
 s=json.load(u.urlopen('http://127.0.0.1:18193/status',timeout=4))
 m=s['metrics'];cfg=s['memory_plan']['model']
 return dict(pid=json.load(open(T/'owner.json'))['pid'],ready=s['ready'],pressure=s['memory_pressure'],thermal=s['thermal_state'],loaded=not s['weights']['released'],restores=s['weights']['restores'],expert_stream=s['streamed_experts'] is not None,kv=cfg['kv_format'],state=cfg['state_format'],active=len(s['active_requests']),queued=s['scheduler']['queued'],metal=s['memory_actual']['current_bytes'],peak=s['memory_actual']['peak_bytes'],disk=s['disk']['used_bytes'],kvb=s['kv']['allocated_bytes'],cache=s['cache']['reused_tokens'],disk_hit=s['cache']['reused_disk_tokens'],prefill=m['prefill_input_tokens'],generated=m['decode_output_tokens'],drafted=m['drafted_tokens'],accepted=m['accepted_draft_tokens'],errors=m['metal_failures'],capacity=m['capacity_failures'],**s['requests'])
def main():
 f=open('series.jsonl','x',buffering=1);start=time.monotonic()
 while True:
  r=dict(time=time.time(),elapsed=round(time.monotonic()-start,2))
  try:r.update(snap());r['mp'],r['swap']=system()
  except Exception as ex:r['error']=type(ex).__name__
  print(json.dumps(r),file=f)
  if r['elapsed']>=3601 and (Path('end').exists() or r['elapsed']>3900):break
  if r['elapsed']>=3601:Path('hour').touch()
  if Path('abort').exists():break
  time.sleep(5)
if __name__=='__main__':main()
