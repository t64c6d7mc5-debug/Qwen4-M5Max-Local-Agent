import ast,sys,json,time,hashlib,re
from pathlib import Path
import lanes
g='## 大篇幅交付\n当用户要求完整的长文或整份清单时，最终答复必须覆盖所有项目。把最终答复当作唯一的完整稿，按章节或编号依序写到末尾。创作时以情节与篇章衔接为纲，按约定的自然段篇幅展开；整理已有资料时直接依据原始数据和排序关系逐项转写，保留每个字段。核对开头、结尾、段数和要求的标记。若遇到长度中断且需要续写，衔接最后一条已完成的内容，不重复前文。\n'
# Reuse the R2 fixtures and grading functions. No answer rewriting.
def run(label,msg,**kw):
 base=hashlib.sha256(json.dumps([msg,kw],ensure_ascii=False,sort_keys=True).encode()).hexdigest()
 result,a=lanes.stream([dict(role='system',content=g),*msg],**kw)
 result['prompt_args_hash']=base
 Path('guided-'+label+'.body').write_text(a)
 Path('guided-'+label+'.json').write_text(json.dumps(result))
 print(label,result['out'],result['finish'],len(a),flush=True)
 return dict(content=a)
def inv():
 src=Path('long-answer.py').read_text().replace('r,a=stream(user(s))',"a=run('inventory',user(s),temperature=0)['content'];r={}").replace("Path('long-answer-'+sys.argv[1]+'.json')","Path('guided-inventory-score.json')")
 exec(src,dict(sys=sys,run=run))
def story():
 import types
 q=types.SimpleNamespace(ask=lanes.user)
 f=next(n for n in ast.parse(Path('run.py').read_text()).body if getattr(n,'name','')=='writing')
 d=dict(q=q,send=run,re=re,engine='guided',Path=Path,json=json)
 exec(compile(ast.Module(body=[f],type_ignores=[]),'qa2/run.py','exec'),d)
 print(d['writing']())
if __name__=='__main__':
 sys.argv=['checklong','M']
 inv()
 story()
