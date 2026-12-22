from pdfbook import *
from docx import Document
from docx.shared import Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as PA,WD_TAB_ALIGNMENT as TX
from docx.enum.table import WD_TABLE_ALIGNMENT as TA,WD_CELL_VERTICAL_ALIGNMENT as VA,WD_ROW_HEIGHT_RULE as HR
from docx.oxml import OxmlElement as el
from docx.oxml.ns import qn
from docx.enum.style import WD_STYLE_TYPE
D=Document()
cp=D.core_properties
cp.author='Qwen4 Ultimate';cp.last_modified_by='Qwen4 Ultimate';cp.title='Qwen4 Ultimate · Splash R3 技术白皮书';cp.subject='本地智能体推理系统技术白皮书';cp.comments=''
sec=D.sections[0];sec.page_height=Pt(PH);sec.page_width=Pt(PW)
sec.left_margin=Pt(44);sec.right_margin=Pt(44);sec.top_margin=Pt(51);sec.bottom_margin=Pt(47)
sec.different_first_page_header_footer=True
sec.header_distance=Pt(22);sec.footer_distance=Pt(24)
def subel(node,tag,**args):
 n=el('w:'+tag)
 for a,b in args.items():n.set(qn('w:'+a),str(b))
 node.append(n)
 return n
def font(obj,sz,cl=ink,b=False):
 obj.font.italic=False;obj.font.name='Arial';obj.font.size=Pt(sz);obj.font.bold=b;obj.font.color.rgb=RGBColor.from_string(cl)
 root=obj._element.get_or_add_rPr()
 rf=root.find(qn('w:rFonts'))
 for key in ('asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme'):rf.attrib.pop(qn('w:'+key),None)
 rf.set(qn('w:eastAsia'),'PingFang SC');rf.set(qn('w:cs'),'Arial')
 subel(root,'lang',val='en-US',eastAsia='zh-CN');subel(root,'snapToGrid',val=0)
def run(p,s,sz=11,cl=ink,b=False):
 r=p.add_run(str(s));font(r,sz,cl,b);return r
def fmtpar(p,spacing,aft=0,pre=0,align='l',keep=False):
 pf=p.paragraph_format;pf.space_before=Pt(pre);pf.space_after=Pt(aft)
 if spacing:pf.line_spacing=Pt(spacing)
 else:pf.line_spacing=1
 pf.keep_together=True;pf.keep_with_next=keep;pf.widow_control=False
 p.alignment={'l':PA.LEFT,'r':PA.RIGHT,'c':PA.CENTER}[align]
 pr=p._p.get_or_add_pPr()
 for tag in ['snapToGrid','autoSpaceDE','autoSpaceDN']:subel(pr,tag,val='0')
 return p
def add(s,sz,cl=ink,b=False,lh=None,bef=0,aft=0,sty=None,align='l',keep=False):
 p=fmtpar(D.add_paragraph(style=sty),lh or sz*1.58,aft,bef,align,keep)
 run(p,s,sz,cl,b)
 return p
def side(p,txt,size,cl=soft,b=False):
 p.paragraph_format.tab_stops.add_tab_stop(Pt(PW-89),TX.RIGHT)
 run(p,'\t'+txt,size,cl,b)
def bdr(p,pos='bottom',color=line,gap=5,sz=7):
 par=p._p.get_or_add_pPr();n=el('w:pBdr');subel(n,pos,val='single',sz=sz,space=gap,color=color);par.insert_element_before(n,'w:spacing','w:ind','w:jc','w:rPr')
def style(p,s,sz,cl,b=False):
 font(p,sz,cl,b);p.paragraph_format.space_before=Pt(0);p.paragraph_format.space_after=Pt(0);p.paragraph_format.line_spacing=1.0
for k0 in ('Normal','Heading 1','Heading 2','Title','Caption','Subtitle'):
 style(D.styles[k0],'',10.5,ink)
for name in ['图注','正文段落','封面信息','表格内容','资料索引']:
 style(D.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH),'',10,ink)
for z in sec._sectPr.findall(qn('w:docGrid')):sec._sectPr.remove(z)
# Native running heads and fields
hh=fmtpar(sec.header.paragraphs[0],13);run(hh,'QWEN4 ULTIMATE     /     SPLASH R3',9,blue,True)
side(hh,'本地智能体推理系统技术白皮书',9,soft);bdr(hh)
foot=fmtpar(sec.footer.paragraphs[0],12);run(foot,'APPLE M5 MAX     /     64 GB                        2026.12.22',8.2,soft,True)
side(foot,'',8.2);bdr(foot,'top')
def field(p,k0):
 r=run(p,'',9,ink,True)
 subel(r._r,'fldChar',fldCharType='begin');fd=subel(r._r,'instrText');fd.set(qn('xml:space'),'preserve');fd.text=' '+k0+' '
 subel(r._r,'fldChar',fldCharType='separate');subel(r._r,'t').text='28' if k0=='NUMPAGES' else '2';subel(r._r,'fldChar',fldCharType='end')
field(foot,'PAGE');run(foot,'    /    ',9,soft);field(foot,'NUMPAGES')
def mk(rows,widths,padding=4,inset=5.6):
 tb=D.add_table(rows=rows,cols=len(widths));tb.alignment=TA.CENTER;tb.autofit=False
 pr=tb._tbl.tblPr
 node=subel(pr,'tblCellMar')
 for ed,v in [('left',inset),('right',inset),('top',padding),('bottom',padding)]:subel(node,ed,w=round(v*20),type='dxa')
 for z,n in enumerate(widths):tb.columns[z].width=Pt(506*n/sum(widths))
 for i,r in enumerate(tb.rows):
  subel(r._tr.get_or_add_trPr(),'cantSplit')
  for c1,cel in enumerate(r.cells):
   cel.width=Pt(506*widths[c1]/sum(widths));cel.vertical_alignment=VA.CENTER
 return tb
def fill(c0,color):
 pr=c0._tc.get_or_add_tcPr();subel(pr,'shd',val='clear',color='auto',fill=color)
def picp(path,width,desc,pad=0,top=0):
 p=fmtpar(D.add_paragraph(),None,pad,top,'c')
 rr=p.add_run();font(rr,1)
 shape=rr.add_picture(str(path),width=Pt(width))
 shape._inline.docPr.set('descr',desc)
def makecover():
 t=add('QWEN4    /    LOCAL INFERENCE',10,blue,True,16,8,15,'封面信息');side(t,'TECHNICAL REPORT      2026.12',9,sub,True);bdr(t)
 add('Qwen4 Ultimate',46,ink,True,58,28,0,'Title')
 add('Splash R3',47,blue,True,60,0,15,'封面信息')
 add('本地智能体推理系统技术白皮书',21,ink,True,32,0,6,'封面信息')
 add('M5 Max 统一内存平台上的引擎迁移、性能实测与生产验收',12,soft,False,21,0,30,'封面信息')
 picp('graphics/wave.png',506,'蓝色和青绿色波纹装饰',20)
 t=mk(1,[1,1,1],9,10)
 for n,(key,val) in enumerate([('Apple M5 Max','40 核 GPU   /   64 GB'),('Qwen4-35B-A3B','oQ8e-MTP   /   XHigh'),('Splash 1.9.1','DFlash2   /   OpenCode')]):
  cell=t.cell(0,n);fill(cell,ice)
  run(fmtpar(cell.paragraphs[0],20),key,13,ink,True)
  run(fmtpar(cell.add_paragraph(),16),val,10,soft)
 tt=add('正式生产版     /     本机证据归档',10,jade,True,16,35);side(tt,'2026.12.22     /     01',9.5,soft,True)
def make(i,pg):
 ch,title,lead,src,blocks=pg
 p=add(f'{ch:02}    /    '+headings[ch],10,blue,True,16,0,6,'资料索引',keep=True)
 p.paragraph_format.page_break_before=True
 add(title,22,ink,True,33,0,8,'Heading 1',keep=True)
 add(lead,11.4,sub,False,18.2,0,0,'Subtitle')
 # Paragraphs following tables also carry the gap, keeping native table rows editable.
 gap={2:11,3:15,4:19,5:13,6:18,7:16,8:15,9:17,10:18,11:17,12:14,13:15,14:14,15:15,16:18,17:11,18:22,19:22,20:20,21:17,22:16,23:10,24:14,25:16,26:19,27:19,28:17}.get(i,14)
 for no,bl in enumerate(blocks):
  v=bl[0];before=gap if not no or blocks[no-1][0]!='h' else 4
  if v=='n':before=9
  if v in ['g','i']:
   file=F('graphics')/(bl[1]+'.png') if v=='g' else F(bl[1])
   picp(file,506 if v=='g' else bl[3],title+'  /  '+file.stem,0,before)
  elif v in ('p','n','h'):
   if v=='n':add(bl[1],9.2,soft,False,14.6,before,0,'图注')
   elif v=='p':add(bl[1],10.9,ink,False,18.0,before,0,'正文段落')
   else:add(bl[1],13.5,blue,True,20,before,0,'Heading 2',keep=True)
  else:
   add('',2,ink,False,before,0,0)
   if v=='f':
    cell=mk(1,[1],8,12).cell(0,0);fill(cell,'EAF6F5')
    run(fmtpar(cell.paragraphs[0],18,3),bl[1],11.6,jade,True)
    run(fmtpar(cell.add_paragraph(),16.3),bl[2],10.4,ink)
   if v=='k':
    tt=mk(1,[1,1,1],8,11)
    for n,(v1,v2) in enumerate(bl[1]):
     cell=tt.cell(0,n);fill(cell,ink)
     run(fmtpar(cell.paragraphs[0],28,2),v1,20.5,white if n!=1 else mint,True)
     run(fmtpar(cell.add_paragraph(),16),v2,9.15,'CDDBE8')
   if v=='t':
    _,wid,body,size,al,pad=bl
    tt=mk(len(body),wid,pad,5.5)
    subel(tt.rows[0]._tr.get_or_add_trPr(),'tblHeader')
    for ridx,r in enumerate(tt.rows):
     for ic,cell in enumerate(r.cells):
      fill(cell,ink if ridx==0 else (ice if ridx%2==0 else white))
      cval=body[ridx][ic]
      cp=fmtpar(cell.paragraphs[0],size*1.5,align=al[ic] if al else 'l');cp.style=D.styles['表格内容']
      run(cp,cval,size,white if not ridx else (blue if not ic else ink),not ridx or not ic)
 tt=add('依据    '+src,8.45,soft,False,13,17,0,'资料索引')
 bdr(tt,'top',line,5,5)
if __name__=='__main__':
 makecover()
 for i,pg in enumerate(pages,2):make(i,pg)
 D.save(dst/'02 可编辑技术报告.docx')
 print('Native tables',len(D.tables))
