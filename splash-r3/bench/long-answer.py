from lanes import *
if sys.argv[1:] not in (['K'],['M']):raise SystemExit('expected K or M')
# A long verifiable production-style inventory export. Only completeness metrics are persisted.
names=['北门','东港','西场','南站','中庭','新桥','老街']
T=[f'{sys.argv[1]}{i:04} | {names[(i*23)%7]} | {13+(i*7)%993} 件 | {("已到货" if i%5 else "待复核")}' for i in range(1,241)]
s='发给交接班同事的清单当前是倒序，请按编号从小到大恢复正序。每条原样保留，不改数值、空格、状态，不加标题，不用代码围栏。末尾另起一行写【清单结束】。只输出完整的 240 行和结束标记。\n'+'\n'.join(reversed(T))
r,a=stream(user(s))
ls=[x.rstrip() for x in a.strip().splitlines()]
r.update(ok=ls==T+['【清单结束】'],lines=len(ls),miss=len(set(T)-set(ls)),foreign=len(set(ls)-set(T+['【清单结束】'])),duplicates=len(ls)-len(set(ls)),ordered=sum(x==y for x,y in zip(T,ls)),ended=ls[-1:]==['【清单结束】'],chars=len(a))
Path('long-answer-'+sys.argv[1]+'.json').write_text(json.dumps(r))
print(r)
