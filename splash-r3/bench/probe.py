import os
os.umask(0o077)
import json,time,sys,urllib.request as u,urllib.error as e
from pathlib import Path
root='http://127.0.0.1:18193/'
kw=dict(enable_thinking=True,preserve_thinking=True,reasoning_effort='xhigh')
auth={}
def status(label):
 if auth:return None
 d=json.load(u.urlopen(root+'status',timeout=10))
 Path(label+'.status').write_text(json.dumps(d,indent=2))
 return d
def run(label,msg,**opts):
 b=dict(model='Qwen4-35B-A3B-oQ8e-mtp',messages=msg,stream=True,stream_options={'include_usage':True},temperature=1.0,top_p=.95,top_k=20,max_tokens=16384,chat_template_kwargs=kw)
 b.update(opts)
 data=json.dumps(b,ensure_ascii=False).encode()
 status(label+'.before')
 start=time.monotonic(); first=body=usage=stop=None; answer=''; reasoning=''; calls={}
 try:
  with u.urlopen(u.Request(root+'v1/chat/completions',data,{'Content-Type':'application/json',**auth}),timeout=420) as r:
   for l in r:
    if not l.startswith(b'data:') or b'[DONE]' in l[:15]:continue
    j=json.loads(l[5:]); t=time.monotonic()-start
    if 'error' in j:raise ValueError(j)
    if j.get('usage'):usage=j['usage']
    for c in j.get('choices',[]):
     d=c.get('delta',{}); a=d.get('content') or ''; q=d.get('reasoning_content') or d.get('reasoning') or ''
     if a or q or d.get('tool_calls'):first=first or t
     if a or d.get('tool_calls'):body=body or t
     answer+=a;reasoning+=q
     for tool in d.get('tool_calls',[]):
      v=calls.setdefault(tool['index'],dict(id='',type='function',function={'name':'','arguments':''}))
      if tool.get('id'):v['id']=tool['id']
      for k in ('name','arguments'):v['function'][k]+=tool.get('function',{}).get(k) or ''
     stop=c.get('finish_reason') or stop
 except e.HTTPError as x:print(x.read()[:700]);raise
 elapsed=time.monotonic()-start
 status(label)
 m=dict(role='assistant',content=answer,reasoning_content=reasoning)
 if calls:m['tool_calls']=list(calls.values())
 Path(label+'.reply').write_text(json.dumps(dict(finish=stop)))
 row=dict(label=label,ttft=first,text=body,total=elapsed,usage=usage,finish=stop,reason_chars=len(reasoning),answer=answer[:130],calls=len(calls))
 with open('results.jsonl','a') as f:print(json.dumps(row,ensure_ascii=False),file=f)
 global recent;recent=row;print(label,stop,round(elapsed,2),flush=True);return m
short=[dict(role='user',content='仓库中有一些零件，按7个一箱剩3个，按11个一箱剩5个，按13个一箱剩8个。数量在1000到2000之间。求数量，给出同余推导和逐个代回验证。')]
if __name__=='__main__':run('short',short)
