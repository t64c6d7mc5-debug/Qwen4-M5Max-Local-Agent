from soak import *
import concurrent.futures as cf,statistics,threading,hashlib,random
from functools import lru_cache
base='http://127.0.0.1:18193/'
kw=dict(reasoning_effort='xhigh',enable_thinking=True,preserve_thinking=True)
def status():return json.load(u.urlopen(base+'status',timeout=8))
def post(msg,**opts):
 d=dict(model='Qwen4-35B-A3B-oQ8e-mtp',messages=msg,temperature=0,top_k=20,top_p=.95,max_tokens=16384,stream=True,stream_options={'include_usage':True},chat_template_kwargs=kw)
 d.update(opts)
 return u.urlopen(u.Request(base+'v1/chat/completions',json.dumps(d,ensure_ascii=False).encode(),{'Content-Type':'application/json'}),timeout=400)
def user(s):return [dict(role='user',content=s)]
def stream(msg,**opts):
 t=time.monotonic();first=body=usage=finish=None;answer='';metric={}
 with post(msg,**opts) as r:
  for l in r:
   if not l.startswith(b'data:') or l.startswith(b'data: [DONE]'):continue
   j=json.loads(l[5:]);now=time.monotonic()-t
   if 'error' in j:raise RuntimeError('engine error')
   if j.get('usage'):usage=j['usage']
   if j.get('metrics'):metric=j['metrics']
   for c in j.get('choices',[]):
    d=c.get('delta',{});a=d.get('content') or ''
    if a or d.get('reasoning_content'):first=first or now
    if a:body=body or now
    answer+=a;finish=c.get('finish_reason') or finish
 end=time.monotonic()
 if not usage:raise RuntimeError('no usage')
 l=metric.get('request_latency',{});sp=metric.get('speculation',{})
 return dict(start=t,end=end,ttft=first,body=body,duration=end-t,finish=finish,p=usage['prompt_tokens'],out=usage['completion_tokens'],cached=usage['prompt_tokens_details']['cached_tokens'],source=usage['prompt_tokens_details'].get('state_source'),tps=l.get('stream_tokens_per_second'),queue=l.get('queue_to_start_ms'),draft=sp.get('drafted_tokens'),accepted=sp.get('accepted_draft_tokens'),cycles=sp.get('cycles')),answer
@lru_cache
def prefix(n):
 if not n:return ''
 import length
 return length.fixture(n).split('Return exactly')[0]
def make(n,group,k):
 token=hashlib.sha256((group+'-'+str(k)).encode()).hexdigest().upper()[:8]
 s=prefix(n)
 # Same document, different task-specific reference split between start and end.
 return user(s+'\n本请求独立核对，库存编码均与本题无关。仅使用当前校验码 '+token+'。请按顺序输出 01 到 16 共16行，每行内容严格为两位序号、半角冒号和当前校验码，无空格，不要其他内容，不要代码围栏。'),token
def check(a,token):
 return [x.strip() for x in a.strip().splitlines() if x.strip()]==[str(i).zfill(2)+':'+token for i in range(1,17)]
def group(tag,ns):
 n=len(ns);payloads=[make(num,tag,i) for i,num in enumerate(ns)]
 barrier=threading.Barrier(n)
 def one(i):
  barrier.wait(20)
  d,a=stream(payloads[i][0]);d.update(index=i,correct=check(a,payloads[i][1]),foreign=any(t in a for j,(_,t) in enumerate(payloads) if j!=i),own=a.count(payloads[i][1]))
  return d
 pre=status();before=system();assert before[0]==1 and pre['streamed_experts'] is None and not pre['active_requests']
 mem0=pre['memory_actual']['current_bytes'];sw=before[1]
 maximum=0;peak=0;active=0;waiting=0;mp=1;last=0;simul=0;mempeak=0
 with cf.ThreadPoolExecutor(n) as pool:
  ff=[pool.submit(one,i) for i in range(n)]
  while not all(f.done() for f in ff):
   s=status();maximum=max(maximum,len(s['active_requests']));simul=max(simul,s['scheduler']['decoding']);waiting=max(waiting,s['scheduler']['queued']);peak=max(peak,s['kv']['allocated_bytes']);active=max(active,s['kv']['active_bytes']);mempeak=max(mempeak,s['memory_actual']['current_bytes'])
   if time.time()-last>1:
    pr,swap=system();mp=max(mp,pr);sw=max(sw,swap);last=time.time()
   time.sleep(.15)
  res=[f.result() for f in ff]
 postst=status()
 sizes={k:v-pre['scheduler']['decode_batches_by_width'].get(k,0) for k,v in postst['scheduler']['decode_batches_by_width'].items()}
 sizes={k:v for k,v in sizes.items() if v>0}
 def tot(k):return sum(r[k] or 0 for r in res)
 elapsed=max(r['end'] for r in res)-min(r['start'] for r in res)
 tps=[r['tps'] for r in res]
 row=dict(tag=tag,time=time.time(),n=n,ns=ns,elapsed=elapsed,tps=statistics.mean(tps),output=tot('out'),throughput=tot('out')/elapsed,ttft=tot('ttft')/n,queue=tot('queue')/n,jain=sum(tps)**2/(n*sum(x*x for x in tps)),cache=tot('cached')/tot('p'),accept=tot('accepted')/tot('draft') if tot('draft') else None,batches=sizes,active=maximum,decoding=simul,queue_max=waiting,kv=peak,kv_active=active,metal_peak=mempeak,pressure=mp,swap_delta=round(sw-before[1],2),expert_stream=postst['streamed_experts'] is not None,finished=sum(r['finish']=='stop' for r in res),correct=sum(r['correct'] for r in res),foreign=sum(r['foreign'] for r in res),requests=res)
 with open('lanes.jsonl','a') as f:print(json.dumps(row),file=f)
 print(tag,n,round(row['tps'],1),round(row['throughput'],1),sizes,mp,row['swap_delta'],row['correct'],row['foreign'],flush=True)
 if mp>1 or sw-before[1]>100 or row['expert_stream'] or row['foreign']:raise RuntimeError('pressure/quality hold')
 return row
if __name__=='__main__':
 for arg in sys.argv[1:]:
  if ':' in arg:
   tag,sizes=arg.split(':');group(tag,[int(x) for x in sizes.split(',')])
  else:
   n=int(arg)
   group('short'+arg,[0]*n)
   group('medium'+arg,[32000]*n)
   if n>1:group('mixed'+arg,[128000]+[0]*(n-1))
