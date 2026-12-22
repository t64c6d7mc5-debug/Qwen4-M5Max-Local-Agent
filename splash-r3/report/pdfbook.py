from art import *
DARK=navy
def table_layout(obj,scale=1):
 _,wid,body,size,al,pad=obj
 ww=[z*X/sum(wid) for z in wid]
 lns=[]
 for ir,row in enumerate(body):
  p=6.0
  rs=[wrap(v,w-2*p,size*scale,ir==0 or ix==0) for ix,(v,w) in enumerate(zip(row,ww))]
  lh=size*scale*1.44
  height=max(map(len,rs))*lh+(2*pad+1)*scale
  lns.append((rs,height,lh))
 return ww,lns
def drawblock(o,obj,y,scale=1):
 v=obj[0]
 if v=='p' or v=='n':
  size=(11.05 if v=='p' else 9.15)*scale;lh=size*(1.68 if v=='p' else 1.56)
  lines=wrap(obj[1],X,size);ht=lh*len(lines)
  if o:para(o,L,y,lines,size,lh,ink if v=='p' else soft)
 elif v=='h':
  ht=19.5*scale
  if o:at(o,L,y-14*scale,obj[1],14*scale,blue,True)
 elif v=='f':
  size=10.55*scale;lh=size*1.57
  lines=wrap(obj[2],X-30,size);ht=39*scale+lh*len(lines)
  if o:
   rec(o,L,y-ht,X,ht,'EAF6F5');rec(o,L,y-ht,3.2,ht,jade)
   at(o,L+14,y-20*scale,obj[1],11.65*scale,jade,True)
   para(o,L+14,y-27*scale,lines,size,lh,ink)
 elif v=='k':
  ht=66*scale
  if o:
   rec(o,L,y-ht,X,ht,ink)
   for i,(x1,x2) in enumerate(obj[1]):
    x=L+i*X/3
    if i:rule(o,x,y-ht+12,x,y-12,'3C5269')
    at(o,x+12,y-31*scale,x1,22.3*scale,white if i!=1 else mint,True,limit=X/3-22)
    at(o,x+12,y-51*scale,x2,9.25*scale,'C3D6EA',limit=X/3-21)
 elif v=='g':
  ht=obj[2]
  if o:o.saveState();o.translate(L,y-ht);graph(o,obj[1],ht);o.restoreState()
 elif v=='i':
  ht=obj[2]
  if o:o.drawImage(obj[1],(PW-obj[3])/2,y-ht,obj[3],ht,mask='auto')
 elif v=='t':
  ww,rws=table_layout(obj,scale);ht=sum(r[1] for r in rws)
  if o:
   sz=obj[3]*scale;al=obj[4] or 'l'*len(ww)
   yy=y
   for ir,(r,hh,lh) in enumerate(rws):
    rec(o,L,yy-hh,X,hh,ink if ir==0 else (white if ir%2 else ice))
    x=L
    for j,(ls,w) in enumerate(zip(r,ww)):
     if ir:cl=(blue if j==0 else ink)
     else:cl=white
     para(o,x+(w-6 if al[j]=='r' else (w/2 if al[j]=='c' else 6)),yy-(hh-len(ls)*lh)/2+.05*sz,ls,sz,lh,cl,ir==0 or not j,al[j])
     x+=w
    yy-=hh
   rule(o,L,yy,L+X,yy,line,.7)
 else:raise ValueError(v)
 return ht
def mark(o,x,y,c):
 for i in range(3):
  a0=x+4*i;rec(o,a0,y-i*1.4,2.3,8+i*2.3,c)
def cover(o):
 rec(o,0,0,PW,PH,navy)
 mark(o,L,PH-57,mint)
 at(o,L+20,PH-57,'QWEN4   /   LOCAL INFERENCE',10,white,True)
 at(o,PW-L,PH-57,'TECHNICAL REPORT      2026.12',9,'B1C4DB',True,'r')
 rule(o,L,PH-76,PW-L,PH-76,'39516A')
 at(o,L-2,PH-170,'Qwen4 Ultimate',53,white,True)
 at(o,L-2,PH-232,'Splash R3',56,mint,True)
 at(o,L+2,PH-277,'本地智能体推理系统技术白皮书',22,white,True)
 at(o,L+2,PH-310,'M5 Max 统一内存平台上的引擎迁移、性能实测与生产验收',12.7,'BAD0EC')
 wave(o,0,148,PW,354)
 rule(o,L,134,PW-L,134,'39516A')
 for i,(tit,sub0) in enumerate([('Apple M5 Max','40 核 GPU   /   64 GB'),('Qwen4-35B-A3B','oQ8e-MTP   /   XHigh'),('Splash 1.9.1','DFlash2   /   OpenCode')]):
  xx=L+X/3*i
  at(o,xx,107,tit,13,white,True);at(o,xx,89,sub0,10.1,'AFCDDC')
 at(o,L,40,'正式生产版     /     本机证据归档',10.05,mint,True)
 at(o,PW-L,40,'2026.12.22      /      01',9.7,'BED2DF',True,'r')
 o.showPage()
def page(o,i,pg):
 ch,title,lead,src,blocks=pg
 if o:
  mark(o,L,PH-39,blue);at(o,L+19,PH-39,'QWEN4 ULTIMATE     /     SPLASH R3',9.2,ink,True)
  at(o,PW-L,PH-39,f'{ch:02}    /    '+headings[ch],9.7,blue,True,'r')
  rule(o,L,PH-53,PW-L,PH-53)
  at(o,L,PH-94,title,24.3,ink,True,limit=X)
 y=PH-112
 leadls=wrap(lead,X,11.6)
 if o:para(o,L,y,leadls,11.6,18.9,sub)
 y-=18.9*len(leadls)
 bottom=71; room=y-bottom
 def measure(sc):return [drawblock(None,b,0,sc) for b in blocks]
 weights=[1.12]+[.43 if blocks[i-1][0]=='h' or blocks[i][0]=='n' else 1.13 if blocks[i][0]=='h' else 1 for i in range(1,len(blocks))]
 scale=1.0
 while sum(measure(scale))+sum(weights)*10.5>room and scale>.88:scale-=.01
 while sum(measure(scale))+sum(weights)*17<room and scale<1.069:scale+=.01
 hh=measure(scale)
 gap=min(32,(room-sum(hh))/sum(weights))
 for k0,block in enumerate(blocks):
  y-=weights[k0]*gap
  if i==2 and block[0]=='t' and o:
   yy=y
   for idx,rw in enumerate(table_layout(block,scale)[1]):
    if idx:
     o.linkRect('',f'pg{index[idx-1][2]}',(L,yy-rw[1],PW-L,yy),relative=0,thickness=0)
    yy-=rw[1]
  y-=drawblock(o,block,y,scale)
 if o:
  rule(o,L,56,PW-L,56)
  at(o,L,35,src,8.35,soft,limit=X-56)
  at(o,PW-L,34,f'{i:02}  /  28',9.4,ink,True,'r')
  if i>2:o.linkRect('','pg2',(PW-L-120,PH-49,PW-L,PH-22),relative=0,thickness=0)
  o.showPage()
 return i,round(scale,2),round(gap,1),round(y,2)
def base(filename,txt):
 o=canvas.Canvas(str(dst/filename),pagesize=A4,pageCompression=1,lang='zh-CN')
 o.setTitle(txt);o.setAuthor('Qwen4 Ultimate');o.setCreator('Qwen4 Ultimate  /  R3');o.setSubject('Apple M5 Max 64 GB  /  Splash 1.9.1');o.setLineJoin(1)
 return o
def build():
 o=base('01 技术白皮书.pdf','Qwen4 Ultimate · Splash R3  技术白皮书')
 o.bookmarkPage('pg1');o.addOutlineEntry('Qwen4 Ultimate · Splash R3','pg1',level=0)
 cover(o)
 for i,pg in enumerate(pages,2):
  ch=pg[0];o.bookmarkPage(f'pg{i}')
  if not ch or index[ch-1][2]==i:o.addOutlineEntry(f'{ch:02}   '+headings[ch],f'pg{i}',level=0)
  else:o.addOutlineEntry(pg[1],f'pg{i}',level=1)
  print(*page(o,i,pg))
 o.save()
def score():
 o=base('03 核心性能成绩单.pdf','Qwen4 Ultimate · Splash R3  核心性能成绩单')
 rec(o,0,PH-179,PW,179,navy); wave(o,PW-212,PH-162,247,164)
 mark(o,L,PH-38,mint);at(o,L+21,PH-38,'QWEN4 ULTIMATE      /      SPLASH R3',10,mint,True)
 at(o,L,PH-85,'本地推理核心成绩单',26.4,white,True)
 at(o,L,PH-114,'Apple M5 Max   /   40 核 GPU   /   64 GB   /   Splash 1.9.1',11,'BDD4ED',True)
 at(o,L,PH-135,'Qwen4-35B-A3B-oQ8e-MTP     ·     DFlash2     ·     XHigh',10.55,white)
 drawblock(o,k('97.32|生产解码中位 · tok/s','142 ms|生产 TTFT 中位','82.12%|生产输入复用率'),PH-156)
 def hd(y,lab,meta):
  at(o,L,y,lab,13.25,ink,True);at(o,PW-L,y,meta,9.3,soft,False,'r')
 hd(590,'01    单路解码对照','同机单次   /   tok/s   /   长输入的冷热条件分列')
 for i,(v,b) in enumerate(pidx):
  x0=L+84;y=562-20*i
  at(o,L,y,labs[i],9.5,sub,True)
  rec(o,x0,y+4.7,a[v][14]*.81,4.9,'95AAC2');rec(o,x0,y-2.4,a[b][14]*.81,5.8,blue)
  at(o,392,y,f(a[v][14]),9.7,sub,True,'r');at(o,461,y,f(a[b][14]),9.7,blue,True,'r');at(o,PW-L,y,comp(i)[3],10,jade,True,'r')
 at(o,L,442,'浅灰为 oMLX，蓝色为 Splash。短题和 32K 来自 R1，128K 为跨轮冷、热复测，189K 为 R2 自由 JSON。',9.05,soft,limit=X)
 rule(o,L,427,L+X,427)
 hd(403,'02    多会话吞吐','R2 逐行验证   /   全程合计 tok/s   /   含首 Token 等待')
 drawblock(o,t([26,14,15,15,15,15],['负载|1 路|2 路|4 路|6 路|8 路']+[[title]+[f(c[i][4]) for i in ids] for title,ids in [('短校验任务',mx),('共享 32K',md)]]+[['128K 加短任务','—']+[f(c[i][4]) for i in mix]],9.5,'lrrrrr',4),390)
 at(o,L,281,'共享 32K 八路扩展 3.64 倍，单路均速 121.77 tok/s。独立 128K 加 32K 冷请求只观察到单路解码。',9.15,soft,limit=X)
 rule(o,L,267,L+X,267)
 hd(243,'03    生产与稳定性','R2 一小时运行及 R3 切换后记录')
 for i,(key,value) in enumerate([('精度与上下文','原始权重，BF16 激活与 KV，FP32 状态。输入 189,440，输出 16,384。'),('一小时运行','721 次采样，Metal 峰值 48.81 GiB，Swap 峰值增量 0 MiB。引擎提示压力 18 次。'),('生产窗口','47 次请求，45 次正常结束，2 次达上限。草稿接受 60,118 / 195,145，即 30.81%。'),('桌面实测','看图、文件读取、拒绝、重启续聊通过。SSD 复用 99.01%，TTFT 为 120.5 ms。'),('交付边界','长清单加指令单次通过 240 条。二十段写作须分批校订。无无草稿对照加速数据。'.replace('无无草稿对照加速数据','未测关闭草稿的速度'))]):
  yy=216-28*i
  at(o,L,yy,key,10.2,blue,True);at(o,L+90,yy,value,9.7,ink,limit=X-90)
 rec(o,L,49,X,30,ice)
 at(o,L+10,60,'生产数据取自 11:42:53 至 11:53:04 的单个窗口。不同负载的速度不可直接比较。',9.3,sub)
 at(o,L,27,'QWEN4 ULTIMATE      /      R3',8.7,soft,True);at(o,PW-L,27,'2026.12.22      /      01',8.7,soft,True,'r')
 o.showPage();o.save()
if __name__=='__main__':build();score()
