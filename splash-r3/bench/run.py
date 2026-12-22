import json,sys,hashlib,time,os,traceback,ast,re
from pathlib import Path
import probe as p,quality as q,length
os.umask(0o077)
engine=sys.argv[1]
assert engine in ('om','sp')
if not __debug__: raise RuntimeError('Tests require Python assertions')
if engine=='om':
 p.root='http://127.0.0.1:18192/'
 p.auth={'Authorization':'Bearer '+os.environ['QA_API_KEY']}
else:
 p.root='http://127.0.0.1:18193/'
 if os.getenv('QA_API_KEY'):p.auth={'Authorization':'Bearer '+os.environ['QA_API_KEY']}
def send(label,msg,**opts):
 label=engine+'-'+label
 if Path(label+'.reply').exists():raise RuntimeError('refuse repeat '+label)
 shape=json.dumps([msg,opts],ensure_ascii=False,sort_keys=True).encode()
 with open('hashes.jsonl','a') as f:print(json.dumps([label,hashlib.sha256(shape).hexdigest()]),file=f)
 m=p.run(label,msg,**opts)
 assert p.recent['finish'] in ('stop','tool_calls') and p.recent['usage']
 return m
q.run=send
def visual():q.visual()
def tool():q.tool()
def checks():
 failed=False
 for case in sys.argv[2:]:
  if case not in ('logic','visual','tool','boundary','story','writing','code'):raise ValueError(case)
  t=time.monotonic()
  try:
   details=globals()[case]() or {}
   row=dict(engine=engine,case=case,ok=True,details=details)
  except Exception as e:
   traceback.print_exc();row=dict(engine=engine,case=case,ok=False,detail=repr(e)[:180])
  row['elapsed']=round(time.monotonic()-t,3)
  with open('checks.jsonl','a') as f:print(json.dumps(row,ensure_ascii=False),file=f)
  print(row,flush=True)
  failed |= not row['ok']
 if failed:sys.exit(1)
def logic():
 text='A、B、C、D、E、F 六位选手名次从 1 到 6 互不相同，数值越小越靠前。E 比 A 落后两名，C 紧随 B，D 在 B 之后，F 在 A 之前，A 和 B 名次之和为 6。求按 A 到 F 排列的六个名次数值。再求从 1 到 600 的正整数中可被 A 或 D 的名次数值整除、但不能被 E 的名次数值整除的所有数之和。仅输出一个 JSON 数组，共七个整数，前六为名次，末尾为所求和。不要代码围栏。'
 m=send('logic',q.ask(text),temperature=0)
 from itertools import permutations
 ranks,=[(a,b,c,d,e,f) for a,b,c,d,e,f in permutations(range(1,7)) if e==a+2 and c==b+1 and d>b and f<a and a+b==6]
 a,b,c,d,e,f=ranks
 expected=[*ranks,sum(x for x in range(1,601) if (x%a==0 or x%d==0) and x%e!=0)]
 assert json.loads(m['content'])==expected,expected
 return expected
def writing():
 topics='渡口 船票 灯塔 绳结 潮汐 海鸥 罗盘 船舱 甲板 雨衣 礁石 水手 汽笛 港湾 栈桥 仓库 旧信 日记 钥匙 钟楼'.split()
 text='给少年读者写一篇中文长篇故事《最后一班渡船》。第一人称，主角是一名寻找父亲留下的旧信的学徒。开头一行只写《最后一班渡船》。其后恰好写二十段，按以下顺序，每段写成一行，段首逐字使用给定标记（不加井号和序号），正文中也必须再次出现该段标记里的词。每段约一百五十至二百个汉字，情节连贯推进，段与段内容不能重复。最后单独一行只写【完】。不得有题外话。段首标记如下：'+'、'.join('【'+x+'】' for x in topics)
 m=send('writing',q.ask(text),temperature=1)
 lines=[x.strip() for x in m['content'].splitlines() if x.strip()]
 bodies=[x[4:] for x in lines[1:-1]]
 sizes=[len(re.findall(r'[\u4e00-\u9fff]',x)) for x in bodies]
 spans=[s[i:i+24] for s in bodies for i in range(len(s)-23)]
 report=dict(count=len(bodies),han=sum(sizes),first=lines[0],last=lines[-1],markers=sum(x.startswith('【'+w+'】') for x,w in zip(lines[1:-1],topics)),topics=sum(w in x for x,w in zip(bodies,topics)),duplicate24=len(spans)-len(set(spans)),unique=len(set(bodies)),size=sizes)
 Path(engine+'-writecheck.json').write_text(json.dumps(report,ensure_ascii=False))
 assert len(bodies)==20 and report['first']=='《最后一班渡船》' and report['last']=='【完】' and report['markers']==20 and report['topics']==20 and report['unique']==20 and report['duplicate24']==0 and sum(sizes)>=2700 and min(sizes)>=110 and max(sizes)<=250
 return report
def code():
 import subprocess
 result={}
 for name,text in [('peak','生成函数 peak(xs)，给定整数列表，求最大非空连续片段的和，列表为空时返回 0。要求单次线性遍历，负数列表也要正确。'),('gain','修复下面的函数 gain(xs)，交易只允许先买再卖一笔，返回整数价格列表中可获最大非负收益，无法获利或不足两个价格返回 0。要求单次线性遍历。\n'+bad+'\n以下为实际运行结果：'+broken())]:
  msg=q.ask(text+'\n仅输出 Python 纯函数源码，不加注解、代码围栏或解释。不改输入，必须使用 for 循环，不用库、属性、递归、while、推导式或辅助函数。仅可调用 min、max、len、range。')
  m=send('code-'+name,msg,temperature=0)
  proc=subprocess.run([sys.executable,'-I','grade.py',name],input=m['content'],capture_output=True,text=True,timeout=8)
  result[name]=proc.stdout.strip() if proc.returncode==0 else proc.stderr[-220:]
 Path(engine+'-codecheck.json').write_text(json.dumps(result,ensure_ascii=False))
 assert all(v=='366 tests passed' for v in result.values()),result
 return result
bad='def gain(xs):\n    return max(xs)-min(xs)'
def broken():
 ns={};exec(bad,ns)
 try:ns['gain']([])
 except ValueError as e:return f'gain([8,5,3]) 错误返回 {ns["gain"]([8,5,3])}；gain([]) 抛出 ValueError: {e}'
 raise ValueError()
def boundary():
 s=length.fixture(189440)
 m=send('boundary',q.ask(s),temperature=0)
 ans=m['content'].strip()
 try:json.loads(ans);strict=True
 except ValueError:strict=False
 values=re.findall('[A-Z0-9]{8}',ans)
 report=dict(strict=strict,values=values,correct=values==['D363J9QU','BWKSJFP9','7JCGKGJB'],usage=p.recent['usage']['prompt_tokens'])
 Path(engine+'-boundcheck.json').write_text(json.dumps(report))
 assert report['correct'] and strict,report
 return report
def story():
 topics='渡口 船票 灯塔 船舱 风雨 礁石 旧信 归途'.split()
 text='请以第一人称写一篇完整的中文少年冒险故事。首行只写《最后一班渡船》。主角是一名在船上寻找父亲旧信的学徒。依次写八个场景，每个场景一整段，充分展开人物、对白和情节，每段约二百字，篇幅可自然浮动，不需要逐字计数。各段分别以下列标记开头，不加其他编号：'+'、'.join('【'+w+'】' for w in topics)+'。第七段找到父亲的旧信，最后一段交代归途。末尾单独一行只写【完】。不要附注或提纲。'
 m=send('story',q.ask(text),temperature=1)
 lines=[x.strip() for x in m['content'].splitlines() if x.strip()]
 bodies=[x[4:] for x in lines[1:-1]]
 sizes=[len(re.findall(r'[\u4e00-\u9fff]',x)) for x in bodies]
 spans=[s[i:i+24] for s in bodies for i in range(len(s)-23)]
 report=dict(count=len(bodies),han=sum(sizes),first=lines[0],last=lines[-1],markers=sum(x.startswith('【'+w+'】') for x,w in zip(lines[1:-1],topics)),duplicate24=len(spans)-len(set(spans)),unique=len(set(bodies)),size=sizes)
 Path(engine+'-storycheck.json').write_text(json.dumps(report,ensure_ascii=False))
 assert len(bodies)==8 and report['first']=='《最后一班渡船》' and report['last']=='【完】' and report['markers']==8 and report['unique']==8 and report['duplicate24']==0 and sum(sizes)>=1000 and min(sizes)>=90 and max(sizes)<=380
 return report
checks()
