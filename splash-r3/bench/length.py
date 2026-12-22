from probe import *
import gzip
def fixture(n):
 s=Path(__file__).with_name('inventory.txt').read_text()
 if n==185000:return s
 from tokenizers import Tokenizer
 t=Tokenizer.from_file(str(Path.home()/'Library/Application Support/Qwen4 Splash R3 Public/model/tokenizer-compat/tokenizer.json'))
 fill=s.split('\n',1)[1].split('Code BRAVO')[0].strip()
 ids=t.encode(fill).ids
 part=t.decode((ids*2)[:n//2-100])
 s=f'Dataset {n}. Code ALPHA = D363J9QU.\n{part}\nCode BRAVO = BWKSJFP9.\n{part}\n'+s[s.index('Code CHARLIE'):]
 left=n-len(t.encode(s).ids)-30
 assert left>=0
 return s.replace('\nCode CHARLIE',' blue'*left+'\nCode CHARLIE')
if __name__=='__main__':
 for a in sys.argv[1:]:
  label,n=a.split('-')
  m=run(a,[dict(role='user',content=fixture(int(n)))],temperature=0)
  if json.loads(m['content'])!=['D363J9QU','BWKSJFP9','7JCGKGJB']:raise RuntimeError(a)
