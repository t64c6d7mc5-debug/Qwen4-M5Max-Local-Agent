import json,copy
from pathlib import Path
model='Qwen4-35B-A3B-oQ8e-mtp'
def convert(base,layer):
 d=copy.deepcopy(base); top=copy.deepcopy(layer)
 for k in ['omlx-local','omlx-summary']:
  p=d['providers'][k]
  assert p['settings']['baseURL']=='http://127.0.0.1:18085/v1'
  p['settings']['baseURL']='http://127.0.0.1:18193/v1'
  p['name']='Splash R3' if k=='omlx-local' else 'Splash R3 · 自动摘要'
  assert p['models'][model]['limit']==dict(input=189440,output=16384,context=205824)
 assert d['agents']['compaction']['model']=='omlx-summary/'+model
 assert top['model']=='omlx-local/'+model+'#xhigh'
 assert set(top['providers']['omlx-summary']['models'])=={model}
 del top['providers']['omlx-summary']
 top['agents']['compaction']['model']=d['agents']['compaction']['model']
 sm=d['providers']['omlx-summary']['models'][model]
 assert not sm['body']['chat_template_kwargs']['enable_thinking']
 sm['body']['reasoning_effort']='none'
 assert top['providers']['omlx-local']['models'][model]['body']['reasoning_effort']=='xhigh'
 return d,top
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
