from lanes import *
from pathlib import Path
from length import fixture
import os
orig=['D363J9QU','BWKSJFP9','7JCGKGJB']
codes=[['E563R2SU','MFHTDGH7','3VJDNMAR'],['T211Q7WC','BXDKRRY6','9SLCRDEQ']]
def make_pair(i):
 s=fixture([32000,128000][i])
 for a,b in zip(orig,codes[i]):
  assert s.count(a)>=1
  s=s.replace(a,b)
 return user(s)
prompts=[make_pair(i) for i in [0,1]]
def one(i):
 r,a=stream(prompts[i],response_format={'type':'json_schema','json_schema':{'name':'codes','strict':True,'schema':{'type':'array','minItems':3,'maxItems':3,'items':{'type':'string'}}}})
 try:r['correct']=json.loads(a)==codes[i]
 except Exception:r['correct']=False
 r['cross']=any(x in a for x in codes[1-i]+orig)
 return r
assert not Path('independent.json').exists()
if __name__=='__main__':
 pre=status(); assert not pre['active_requests']
 with cf.ThreadPoolExecutor(2) as pool:
  jobs=[pool.submit(one,1)]
  time.sleep(.65)
  jobs.append(pool.submit(one,0))
  r=[j.result() for j in jobs]
 after=status();old=pre['scheduler']['decode_batches_by_width']
 b={k:v-old.get(k,0) for k,v in after['scheduler']['decode_batches_by_width'].items() if v>old.get(k,0)}
 Path('independent.json').write_text(json.dumps(dict(requests=r,batches=b,metal_peak=after['memory_actual']['peak_bytes'],expert_streaming=after['streamed_experts'] is not None)))
 print([(x['p'],x['cached'],x['correct'],x['cross'],x['ttft']) for x in r],b)
