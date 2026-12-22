from end import *
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor,Color
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
from functools import lru_cache
import pypdfium2 as pdfium
from PIL import Image
SF='/System/Library/Fonts/'
for tag,file,si in [('SC','STHeiti Light.ttc',1),('SB','STHeiti Medium.ttc',1),('AR','Supplemental/Arial.ttf',0),('AB','Supplemental/Arial Bold.ttf',0)]:
 pm.registerFont(TTFont(tag,SF+file,subfontIndex=si))
PW,PH=A4
L=43; X=PW-2*L
ink='10243E';sub='415973';soft='576E85';line='D5E1EB';ice='F1F6FB';white='FFFFFF';blue='1456C0';jade='007A72';mint='33F0CB';lav='9DB2C9';sand='BC560D';navy='081831'
@lru_cache(None)
def col(c):return HexColor('#'+c)
def rec(o,x,y,w,h,cl,r=0):
 o.setFillColor(col(cl))
 if r:o.roundRect(x,y,w,h,r,stroke=0,fill=1)
 else:o.rect(x,y,w,h,stroke=0,fill=1)
def rule(o,x,y,x1,y1,cl=line,wd=.7):
 o.setStrokeColor(col(cl));o.setLineWidth(wd);o.line(x,y,x1,y1)
def point(o,x,y,r,c):
 o.setFillColor(col(c));o.circle(x,y,r,stroke=0,fill=1)
def stroke(o,coords,cl,wd=1):
 o.setStrokeColor(col(cl));o.setLineWidth(wd);z=o.beginPath();z.moveTo(*coords[0])
 for pt in coords[1:]:z.lineTo(*pt)
 o.drawPath(z,fill=0,stroke=1)
def face(c,b):return ('AB' if b else 'AR') if ord(c)<128 or c in '×÷−·—–²' else ('SB' if b else 'SC')
@lru_cache(16384)
def runs(text,b):
 ls=[]
 for letter in text:
  font=face(letter,b)
  if not ls or ls[-1][0]!=font:ls.append([font,''])
  ls[-1][1]+=letter
 return ls
@lru_cache(20000)
def length(text,size,b=False):return sum(pm.stringWidth(v,k,size) for k,v in runs(str(text),b))
def at(o,x,y,val,size=10,cl=ink,b=False,align='l',limit=None):
 v=str(val)
 if limit and length(v,size,b)>limit:size*=limit/length(v,size,b)
 if align!='l':x-=length(v,size,b)*(1 if align=='r' else .5)
 o.setFillColor(col(cl))
 for k,tile in runs(v,b):
  o.setFont(k,size);o.drawString(x,y,tile);x+=pm.stringWidth(tile,k,size)
def wrap(v,w,size,b=False):
 lines=[]
 for text in str(v).split('\n'):
  words=re.findall(r"""[a-zA-Z0-9_]+(?:[.,:/'#=+\-][a-zA-Z0-9_]+)*%?|.""",text)
  cur=''
  for word in words:
   if length(cur+word,size,b)>w and cur.strip():
    if word[0] in '。，、？！”）】':word=cur[-1]+word;cur=cur[:-1]
    if cur.endswith(('“','（','「','《')):word=cur[-1:]+word;cur=cur[:-1]
    lines.append(cur.rstrip());cur=''
   if len(word)>1 and length(word,size,b)>w:
    for z in word:
     if length(cur+z,size,b)>w:lines.append(cur);cur=''
     cur+=z
   elif cur or word!=' ':cur+=word
  lines.append(cur.rstrip())
 return lines
def para(o,x,top,lines,size,lh,cl=ink,b=False,align='l'):
 for i,l in enumerate(lines):at(o,x,top-size-i*lh,l,size,cl,b,align)
def blend(a,b,z):return ''.join('%02X'%round(int(a[i:i+2],16)*(1-z)+int(b[i:i+2],16)*z) for i in [0,2,4])
def wave(o,x,y,w,h):
 o.saveState();o.translate(x,y);o.scale(w/600,h/300)
 path=o.beginPath();path.rect(0,0,600,300);o.clipPath(path,stroke=0)
 # Interleaved contours evoke the prefill and generation paths
 for j in range(84):
  u=j/83
  cc=blend('124290','378BFF',min(1,u*2)) if u<=.5 else blend('378BFF','4EFBD7',u*2-1)
  coords=[]
  for i in range(151):
   t=i/150
   a1=141+64*math.sin(6.65*t+0.28+u*2.35)+37*math.sin(11.63*t-1.45+2.67*u)+(u-.5)*97
   coords.append((t*600,a1))
  stroke(o,coords,cc,.38 if j%9 else .9)
  if j%9==0:
   for p1 in (13+j,125-j//2):point(o,*coords[p1],1.75,'B3FFED')
 o.restoreState()
def graph(o,kind,H):
 w=X; rec(o,0,0,w,H,ice)
 def key(x,y,c,lab):
  rec(o,x,y-1,13,6,c);at(o,x+19,y-2,lab,8.6,sub,True)
 def box(x,y,wi,v,v2,clr=white):
  rec(o,x,y,wi,48,clr,4)
  at(o,x+wi/2,y+28,v,11.35,ink if clr==white else white,True,'c',wi-12)
  at(o,x+wi/2,y+12,v2,8.75,soft if clr==white else 'D6EDF9',False,'c',wi-10)
 def arr(x,y,x1,y1):
  rule(o,x,y,x1,y1,blue,1.2)
  ang=math.atan2(y1-y,x1-x)
  for z in [-.52,.52]:rule(o,x1,y1,x1-5*math.cos(ang+z),y1-5*math.sin(ang+z),blue,1.2)
 if kind=='arch':
  rec(o,0,0,w,H,'EAF1F9')
  box(12,159,143,'OpenCode Desktop','会话   /   工具   /   权限')
  box(181,159,147,'千问四启动器','自检   /   加载   /   退出')
  box(354,159,143,'性能监控   18194','本机统计   /   服务控制')
  box(12,86,143,'请求与历史','XHigh   /   图像   /   摘要')
  box(181,86,147,'Splash 1.9.1   18193','Metal 推理与批调度',blue)
  box(354,86,143,'统计与日志','请求计数   /   系统采样')
  box(12,13,143,'Inco DFlash2','草稿候选   /   主模型核验',jade)
  box(181,13,147,'Qwen4  oQ8e','专家与视觉   /   BF16 KV',ink)
  box(354,13,143,'SSD 与行缓存','PLE 按需读取   /   前缀恢复')
  for v in [(181,183,155,183),(83,159,83,134),(155,110,181,110),(254,159,254,134),(328,110,354,110),(425,134,425,159),(254,86,254,61),(155,37,181,37),(354,37,328,37)]:arr(*v)
 elif kind=='weight':
  vals=[34225520640,23040516098,2982182424,912084608,893142496]
  names=['路由专家','PLE 词表','其他主干','内置 MTP','视觉塔']
  cc=[blue,jade,'4E6F97','D17A2C','7F64B3'];left=15
  for ix,x in enumerate(vals):
   wd=x/sum(vals)*(w-30);rec(o,left,H-42,wd-.75,27,cc[ix])
   if ix<2:at(o,left+9,H-33,pct(x/sum(vals),1),11,white,True)
   left+=wd
   a0=[15,124,230,327,416][ix]
   rec(o,a0,36,6,7,cc[ix]);at(o,a0+10,36,names[ix],9,sub,True)
   at(o,a0,14,f(x/1e9,3)+' GB',11.5,ink,True)
 elif kind=='compare':
  key(15,H-18,'8BA3BF','oMLX');key(99,H-18,blue,'Splash');at(o,w-16,H-20,'解码速度   /   tok/s',9,soft,True,'r')
  for i,(a0,b0) in enumerate(pidx):
   y=H-42-26.8*i;at(o,16,y-3,labs[i],9.6,ink,True)
   for j0,val in enumerate((a[a0][14],a[b0][14])):
    co0=[ '8BA3BF',blue][j0];xx=84;ww=val*1.24
    rec(o,xx,y+1-10*j0,ww,7.6,co0)
    at(o,xx+ww+5,y+1-10*j0,f(val),8.5,soft if not j0 else blue,True)
 elif kind=='scale':
  key(15,H-19,blue,'短校验任务');key(123,H-19,jade,'共享 32K');at(o,w-15,H-21,'合计吞吐   /   tok/s',9,sub,True,'r')
  for i in range(5):
   yy=28+34.6*i;rule(o,47,yy,w-30,yy,line);at(o,40,yy-3,num(250*i),8.6,soft,False,'r')
  for z in [1,2,4,6,8]:
   x=63+(z-1)*57;at(o,x,11,str(z)+' 路',9,soft,True,'c')
  for indices,clr,is2 in [(mx,blue,0),(md,jade,1)]:
   pts=[(63+(c[u][2]-1)*57,28+c[u][4]/250*34.6) for u in indices]
   stroke(o,pts,clr,2)
   for ii,((x,y),id0) in enumerate(zip(pts,indices)):
    point(o,x,y,4,white);point(o,x,y,3,clr)
    dy=8 if is2==(ii==2) else -13
    at(o,x,y+dy,f(c[id0][4],1),8.6,clr,True,'c')
 elif kind=='cold':
  key(15,H-18,'9CB4DA','等待首 Token');key(130,H-18,jade,'生成');at(o,w-15,H-20,'图 04    按首发对齐   /   秒',8.7,sub,True,'r')
  info=j('source/R2-independent.json')['requests']
  for i,r in enumerate(info):
   y=H-54-i*38;start=r['start']-info[0]['start'];x=70+start*12;d1=r['ttft']*12;d2=(r['duration']-r['ttft'])*12
   at(o,14,y+3,str(round(r['p']/1000))+'K 冷',9.5,ink,True)
   rec(o,x,y,d1,13,'9CB4DA');rec(o,x+d1,y,d2,13,jade)
   at(o,x,y+17,'首个 '+f(r['ttft'])+' s    /    全程 '+f(r['duration'])+' s',8.35,sub)
  for n in [0,5,10,15,20,25,30,35]:at(o,70+n*12,9,str(n),8.6,soft,False,'c')
  rule(o,70,23,490,23)
 elif kind=='daily':
  key(14,H-17,blue,'每次请求的解码速度');key(161,H-17,sand,'到达上限');at(o,w-16,H-19,'tok/s',9,sub,True,'r')
  for i in range(4):
   y=24+i*29;at(o,34,y-3,i*80,8,soft,False,'r');rule(o,40,y,w-15,y)
  for i,d in enumerate(day):
   x=43+i*9.57;rec(o,x,24,6.6,d['tps']/80*29,blue if d['state']=='完成' else sand)
   if i+1 in [1,5,10,15,20,25,30,35,39,46]:at(o,x+3,9,str(i+1),8.4,sand if i+1 in [39,46] else soft,True,'c')
 elif kind=='draft':
  key(13,H-18,blue,'草稿量占比');key(114,H-18,jade,'组内接受率');at(o,w-13,H-20,'按单次输出长度分组',9,sub,True,'r')
  for i,(d,lab) in enumerate(zip(duration,['少于 1,024','1,024 至 8,191','至少 8,192'])):
   y=H-42-30*i;at(o,14,y-3,lab,9.7,ink,True)
   for ii,z in enumerate([su(d,'drafted')/su(day,'drafted'),acc(d)]):
    yy=y+1-11*ii;rec(o,111,yy,z*665,8,[blue,jade][ii]);at(o,115+z*665,yy,pct(z),8.6,[blue,jade][ii],True)
 elif kind=='soak':
  key(15,H-18,blue,'Metal 使用量');key(126,H-18,jade,'SSD 持久缓存');key(245,H-18,sand,'引擎压力提示');at(o,w-13,H-20,'GiB',9,soft,True,'r')
  for i in range(6):
   y=27+25*i;rule(o,40,y,w-16,y);at(o,33,y-3,str(i*10),8.5,soft,False,'r')
  for i in range(7):at(o,40+75*i,10,f'{10*i} 分',8.3,soft,False,'c')
  for i,clr in [(6,blue),(9,jade)]:
   pts=[(40+r[0]/8,27+r[i]*2.5) for r in s];stroke(o,pts,clr,1.35)
  for r in s:
   if r[12]=='warning':rec(o,40+r[0]/8,157,.84,4,sand)
 elif kind=='vision':
  o.drawImage('source/R2-V-27.png',14,9,128,96)
  at(o,165,89,'复核原图    /    R2-V-27',11,blue,True)
  at(o,165,66,'红色图形 5 个，蓝色正方形 2 个，绿色圆形 3 个。',10.1,ink)
  at(o,165,48,'第 2 行第 3 列为红色圆形。',10.1,ink)
  at(o,165,24,'图 07   两套引擎的答案均与原始测试图片相符。',9,soft)
 elif kind=='wave':
  rec(o,0,0,X,H,navy);wave(o,0,0,X,H)
 else:raise ValueError(kind)
if __name__=='__main__':
 gf=F('graphics');gf.mkdir(exist_ok=True)
 for bl in [['g','wave',244]]+[v for p in pages for v in p[4] if v[0]=='g']:
  _,name,ht=bl
  file=gf/(name+'.pdf')
  o=canvas.Canvas(str(file),pagesize=(X,ht));graph(o,name,ht);o.showPage();o.save()
  pdf=pdfium.PdfDocument(file);pdf[0].render(scale=3.7).to_pil().save(gf/(name+'.png'));pdf.close()
 print('done')
