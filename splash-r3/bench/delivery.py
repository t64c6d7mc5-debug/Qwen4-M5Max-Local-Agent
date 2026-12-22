import os
os.umask(0o077)
from pathlib import Path
import ast,json,re,subprocess,time,sys,os
raw=Path('run.py').read_text()
fn=next(n for n in ast.parse(raw).body if getattr(n,'name',None)=='writing')
d={'q':type('Q',(),{'ask':lambda x:x})}
d['send']=lambda label,text,**kw:(_ for _ in ()).throw(ValueError(text))
exec(compile(ast.Module(body=[fn],type_ignores=[]),'qa2/run.py','exec'),d)
try:d['writing']()
except ValueError as e:task=str(e)
markers=re.findall('【([^】]+)】',task.split('段首标记如下')[-1])
assert len(markers)==20
template="""长篇分批交付。同一篇作品按用户的原始要求逐批完成。保留全部段落、顺序与指定篇幅，单批交付 5 段，收到“继续”后在本会话衔接下一批，不重复前文。第一批才写标题，最后一批才写结束标记。各批只写原文，不插进度、说明、提纲或分批标记。先前出现的人名和情节保持连贯。每个段落正文一次成稿，自然展开，以符合指定的篇幅。不要调用工具。
$ARGUMENTS"""
work=Path('oc2/F').resolve();work.mkdir(exist_ok=True)
if not (work/'opencode.json').exists():
 src=Path.home()/'Library/Application Support/Qwen4 Splash R3 Public/Agent-R3';(work/'.opencode').mkdir(exist_ok=True)
 for f in ['opencode.json','.opencode/opencode.json']:(work/f).write_bytes((src/f).read_bytes())
Path('long-command.txt').write_text(template)
sid=None;chunks=[];tot=[]
for k in range(4):
 arg=template.replace('$ARGUMENTS',task) if not k else '继续。'
 arg+='\n本批对应段首标记为'+'、'.join('【'+w+'】' for w in markers[k*5:k*5+5])+'。'
 cmd=['opencode','run','--format','json','-m','omlx-local/Qwen4-35B-A3B-oQ8e-mtp#xhigh']
 if sid:cmd+=['--session',sid]
 f=Path(f'part{k}.jsonl')
 if not f.exists():
  with open(f,'x') as out:
   subprocess.run(cmd+[arg],cwd=work,env={**os.environ,'OPENCODE_CONFIG':str(work/'opencode.json')},stdout=out,timeout=370,check=True)
 ev=[json.loads(l) for l in f.read_text().splitlines() if l.startswith('{')]
 assert all(x['type'] not in ('error','tool_use') for x in ev)
 sid=sid or ev[0]['sessionID'];assert all(x['sessionID']==sid for x in ev)
 text=''.join(x['part']['text'] for x in ev if x['type']=='text')
 end=ev[-1]['part'];print(k,end.get('reason'),len(text),re.findall('【([^】]+)】',text),flush=True)
 chunks.append(text.strip())
 tot.append({a:end.get(a) for a in ['reason','tokens']})
 assert end['reason']=='stop' and len(text)>480
s='\n'.join(chunks)+'\n'
Path('long-output.txt').write_text(s)
Path('parts.json').write_text(json.dumps(tot))
d.update(send=lambda *args,**kwargs:dict(content=s),json=json,Path=Path,re=re,engine='multi')
print(d['writing']())
