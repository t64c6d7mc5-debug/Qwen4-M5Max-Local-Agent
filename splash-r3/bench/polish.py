import os
os.umask(0o077)
exec(open("delivery.py").read().split("s='\\n'.join(chunks)")[0])
import collections
start='《最后一班渡船》'
end='【完】'
rawlines=[l.strip() for l in '\n'.join(chunks).splitlines() if l.strip()]
assert rawlines[0]==start and rawlines[-1]==end
tag=lambda m:'【'+m+'】'
body=[l for l in rawlines[1:-1] if l.startswith('【')]
assert len(body)==20 and all(l.startswith(tag(m)) for m,l in zip(markers,body))
extra=[l for l in rawlines[1:-1] if not l.startswith('【')]
assert len(extra)==1 and '继续' in extra[0]
fix=[m for m,l in zip(markers,body) if m not in l[4:] or re.search('[a-zA-Z]|一一眼',l)]
arg='接上文进行交付前校订。第一批末尾有一行提示，不属于正文。请先准确逐字引用要删除的那一整行，然后仅重写下列问题段，逐段一行，保留段首标记。\n'+'、'.join(map(tag,fix))+'\n去掉英文杂字、错字和病句，潮汐、船舱两段须在正文再次使用对应段首词，船票段说明我是学徒，保持与其余各段情节连续。每个修订段正文约一百五十至二百汉字。不要工具、标题、解释、围栏、空行和结尾。首行只抄录多余提示，后续每行都是相应的完整替换段。'
f=Path('revision.jsonl')
if not f.exists():
 with f.open('x') as out:
  subprocess.run(cmd+[arg],cwd=work,env={**os.environ,'OPENCODE_CONFIG':str(work/'opencode.json')},stdout=out,timeout=370,check=True)
ev=[json.loads(l) for l in f.read_text().splitlines() if l.startswith('{')]
assert all(x['sessionID']==sid and x['type'] not in ('error','tool_use') for x in ev)
text=''.join(x['part']['text'] for x in ev if x['type']=='text')
rev=[l.strip() for l in text.splitlines() if l.strip()]
finish=ev[-1]['part'];print(finish['reason'],fix,rev[0],extra,len(rev))
assert finish['reason']=='stop' and len(rev)==1+len(fix) and rev[0]==extra[0]
for m,l in zip(fix,rev[1:]):
 assert l.startswith(tag(m)) and m in l[4:] and not re.search('[a-zA-Z]',l)
 body[markers.index(m)]=l
s='\n'.join([start,*body,end])+'\n'
assert '学徒' in s and not re.search('[a-zA-Z]',s)
Path('revised.txt').write_text(s)
d.update(send=lambda *args,**kwargs:dict(content=s),json=json,Path=Path,re=re,engine='revised')
print(d['writing']())
Path('editor.json').write_text(json.dumps(dict(replaced=fix,excluded=extra,tokens=finish['tokens'],reason=finish['reason'],same_session=True),ensure_ascii=False))
