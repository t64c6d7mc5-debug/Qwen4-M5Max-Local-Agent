import fs from 'node:fs/promises';
import {Workbook,SpreadsheetFile,FileBlob} from '@oai/artifact-tool';
const data=JSON.parse(await fs.readFile('sheets.json','utf8'));
const dest='build'+'/Qwen4 Ultimate · Splash R3 最终技术报告/04 性能测试全表.xlsx';
await fs.mkdir(dest.slice(0,dest.lastIndexOf('/')),{recursive:true});
const font='Helvetica Neue', wb=Workbook.create({defaultFont:font});
const ink='#112944',muted='#49607C',blue='#1555BE',teal='#058477',gray='#E4EDF5',dark='#122C47',paper='#F2F6FC';
const tabs={}; const main=['总览','引擎对照','并发分析','日常分析'];
const col=(n)=>n<=26?String.fromCharCode(64+n):'A'+String.fromCharCode(64+n-26);
for (const name of [...main,...data.map(x=>x.name)]) tabs[name]=wb.worksheets.add(name);
const cell=(s,a,val)=>{const r=s.getRange(a); if(typeof val==='string'&&val.charAt(0)==='=')r.formulas=[[val]];else r.values=[[val]]; return r};
const R=(s,a)=>s.getRange(a);
function title(s,end,name,n){
 s.showGridLines=false; s.getRange('A1:A'+n).format.columnWidth=2;
 let r=R(s,'B2:'+end+n);r.format.font={name:font,size:10,color:ink};r.format.rowHeight=19;r.format.verticalAlignment='center';
 r=R(s,'B2:'+end+'2');r.format.borders={bottom:{style:'thin',color:'#B6D1DF'}};r.format.rowHeight=28;
 cell(s,'B2',name).format.font={name:font,bold:true,color:dark,size:14};
 cell(s,'B3',s.name).format.font={name:font,color:teal,bold:true,size:10};
 R(s,'B4').format.rowHeight=6; R(s,'B1').format.rowHeight=7;
}
function band(s,n,e,t){
 const r=R(s,'B'+n+':'+e+n);r.format.fill=gray;r.format.font.bold=true;r.format.rowHeight=22;
 cell(s,'B'+n,t);R(s,'A'+n).format.fill=teal
}
function head(s,n,a){let rr=s.getRangeByIndexes(n-1,1,1,a.length);rr.values=[a];rr.format.fill=dark;rr.format.font={name:font,size:10,color:'#FFFFFF',bold:true};rr.format.horizontalAlignment='center';rr.format.verticalAlignment='center';rr.format.wrapText=true;rr.format.rowHeight=30;}
function note(s,n,text){cell(s,'B'+n,text).format.font={name:font,size:10,color:muted,italic:true};R(s,'B'+n).format.rowHeight=21;}
function setWidth(s,n,w){s.getCell(1,n-1).format.columnWidth=w}
function fmt(r,f){r.setNumberFormat(f);r.format.horizontalAlignment='right'}
function dd(s,n,vs){vs.forEach((v,i)=>cell(s,col(i+2)+n,v))}
const pct='0.00%',spd='#,##0.00',whole='#,##0',secs='0.0000';
function divider(x,y){return '=IF(COUNT('+x+','+y+')<2,"n.a.",IF('+y+'=0,"n.a.",'+x+'/'+y+'))'}
function lift(x,y){return divider(x,y).replace('/'+y+'))','/'+y+'-1))')}
function numRef(s,x){return '=IF(COUNT('+s+'!'+x+')=1,'+s+'!'+x+',"n.a.")'}
for(const [idx,g] of data.entries()){
 const s=tabs[g.name],n=g.rows.length+6,e=col(g.fields.length+1);title(s,e,g.title,n);
 note(s,5,g.source);
 const b=s.getRangeByIndexes(6,1,n-6,g.fields.length);
 b.values=g.rows;
 const tbl=s.tables.add('B6:'+e+n,true,'Telemetry'+(idx+1));
 tbl.showFilterButton=true;tbl.style='TableStyleLight1';tbl.showBandedColumns=false;
 head(s,6,g.fields);
 for (let i=0;i<g.fields.length;i++){
  const raw=g.rows.map(r=>r[i]), h=g.fields[i], arr=raw.filter(v=>v!==null),c=col(i+2);
  const str=arr.some(v=>typeof v==='string');
  const len=str?Math.max(0,...arr.map(v=>String(v).replace(/[^\x00-\x7F]/g,'aa').length)):0;
  const rw=R(s,c+'7:'+c+n);
  const cw=Math.max(i===0?26:15,h.replace(/[^\x00-\x7F]/g,'aa').length+6,len+5);
  setWidth(s,i+2,cw);rw.format.horizontalAlignment=str?'left':'right';
  if (!str && arr.length>0 && typeof arr[0]==='number'){
   const f=h==='实测值'?'#,##0.0000':h.includes('率')?'0.00000%':h=='Jain'?'0.00000':h.includes('GiB')?'#,##0.000':(h==='秒数'||h.endsWith('秒')&&!h.endsWith('毫秒'))?secs:/TPS|MiB|毫秒|GB|每轮/.test(h)?spd:whole;
   fmt(rw,f);
  }
 }
 s.freezePanes.freezeRows(6);s.freezePanes.freezeColumns(2);
 if(g.name==='引擎请求')R(s,'F7:F313').conditionalFormats.add('containsText',{text:'达上限',format:{fill:'#FFE5C6',font:{color:'#874108'}}})
}
function layout(s,titleText,widths,n){title(s,col(widths.length+1),titleText,n);widths.forEach((v,i)=>setWidth(s,i+2,v)); s.tabColor=teal;}
let cc=tabs['引擎对照'];
layout(cc,'解码速度与请求延迟',[23,14,14,14,14,14,14,14,14,14,15],34);
note(cc,5,'单样本配对，速度为 tok/s，时间为秒。正向提速与耗时缩短均按正值表示。128K 为跨轮组合，其他任务见单路与同题。');
head(cc,6,['场景','oMLX','Splash','提速','旧 TTFT','新 TTFT','TTFT 缩时','旧总秒','新总秒','总缩时','轮次']);
const pairs=[['短数学',21,7,'R1'],['32K 冷',22,8,'R1'],['32K 热',23,9,'R1'],['128K 冷',24,59,'R1 / R2'],['128K 热',25,60,'R1 / R2'],['189,433 冷',38,50,'R2 all'],['逻辑',33,49,'R2 all'],['视觉',29,51,'R2 all'],['代码 peak',35,55,'R2 all'],['代码 gain',36,56,'R2 all'],['八段写作',37,57,'R2 all']];
for (const [i,[nm,a,b,rnd]] of pairs.entries()){
 const n=7+i,ref=(c,row)=>numRef("'单路与同题'",c+row);
 dd(cc,n,[nm,ref('P',a),ref('P',b),lift('D'+n,'C'+n),ref('L',a),ref('L',b),divider('G'+n,'F'+n).replace('G'+n+'/F'+n,'1-G'+n+'/F'+n),ref('N',a),ref('N',b),divider('J'+n,'I'+n).replace('J'+n+'/I'+n,'1-J'+n+'/I'+n),rnd]);
}
fmt(R(cc,'C7:K17'),spd);for(const c of ['E','H','K'])fmt(R(cc,c+'7:'+c+'17'),pct);
fmt(R(cc,'F7:G17'),secs);fmt(R(cc,'I7:J17'),secs);
note(cc,19,'短数学的 oMLX 首次请求含初始化。单轮输出长度不同，解码提升不等于任务缩时。');
function graph(s,range,type,start,end,tit,colors,axis='0'){
 const ch=s.charts.add(type,s.getRange(range));ch.setPosition(start,end);ch.title=tit;ch.titleTextStyle.fontSize=12;ch.titleTextStyle.typeface=font;
 ch.legend={position:'top',textStyle:{typeface:font,fontSize:11}};
 ch.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:11}};
 ch.yAxis={numberFormatCode:axis,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};
 ch.apply({xAxis:{majorGridlines:null},yAxis:{majorGridlines:{fill:'#E7EDF5',width:1}}});
 for(const [i,ser] of ch.series.items.entries()){ser.fill=colors[i]; if(type==='line')ser.line={fill:colors[i],width:2.5,style:'solid'};console.log('plot',ser.formula,ser.categoryFormula)}
}
graph(cc,'B6:D12','bar','B21','J34','同档解码速度（tok/s）',[muted,teal]);
const ca=tabs['并发分析'];
layout(ca,'并发扩展与请求公平性',[22,13,15,15,14,14,14,15,13,14,14,14],43);
note(ca,5,'合计为全部输出除以首发至末完的秒数。效率＝该档合计 ÷（同负载单路合计 × 路数）。混合与双长没有单路等价对照。');
head(ca,6,['负载','路数','单路均 TPS','全程合计','扩展倍数','扩展效率','最大批宽','排队毫秒','Jain','Metal GiB','复用率','接受率']);
const ns=[21,23,26,29,32,22,24,27,30,33,25,28,31,34,35,36];
for(const [idx,k] of ns.entries()){
 let row=idx+7,base=idx<5?7:12;
 const src=c=>numRef("'并发全组'",c+k);
 dd(ca,row,[idx<5?'短任务':idx<10?'共享 32K':idx<14?'128K 加短任务':idx===14?'共享 128K':'冷 95K 加短题',src('D'),src('E'),src('F'),idx<10?divider('E'+row,'$E$'+base):'n.a.',idx<10?divider('F'+row,'C'+row):'n.a.',src('K'),src('J'),src('M'),src('R'),src('N'),src('O')]);
}
fmt(R(ca,'D7:F22'),spd);fmt(R(ca,'G7:G22'),pct);fmt(R(ca,'I7:I22'),spd);fmt(R(ca,'J7:J22'),'0.00000');fmt(R(ca,'K7:K22'),'0.000');fmt(R(ca,'L7:M22'),pct);
head(ca,25,['请求路数','短任务','共享 32K']);for(let i=0;i<5;i++)dd(ca,i+26,["=C"+(7+i)+'&" 路"','=E'+(7+i),'=E'+(i+12)]);
fmt(R(ca,'C26:D30'),spd); graph(ca,'B25:D30','line','F25','M40','全程合计吞吐量（tok/s）',[blue,teal]);
note(ca,42,'各点按实测档位排列。短任务可复用少量前缀。独立冷双路在并发分路表，未计作同前缀扩展。');
const da=tabs['日常分析'];layout(da,'DFlash2 草稿接受率分解',[27,12,16,16,15,16,15,15,15,15],33);
note(da,5,'R3 日常窗口为 S09，工具调用和输出长度分别分组，两组不可相加。R2 长稳采用有分项的记录，取消请求没有分项。');
head(da,6,['分组','请求数','提出草稿','接受草稿','验证轮次','接受率','每轮接受','输入','复用','复用率']);
const sub="'引擎请求'!";
const rg=c=>sub+'$'+c+'$267:$'+c+'$313';
const cond=[[],['I','<1024'],['I','>=1024','I','<8192'],['I','>=8192'],['V',1],['V',0],['F','完成'],['F','达上限']];
for (const [i,nm] of ['日常全部','输出低于 1,024','输出 1,024 至 8,191','输出至少 8,192','有工具调用','无工具调用','正常完成','到达上限','R2 长稳分项'].entries()){
 let n=7+i,where=cond[i]||[],args=where.map((a,k)=>k%2?JSON.stringify(a):rg(a)).join(',');
 const sum=c=>i===8?'=SUM('+sub+c+'85:'+c+'231)':where.length?'=SUMIFS('+rg(c)+','+args+')':'=SUM('+rg(c)+')';
 const count=i===8?'=COUNT('+sub+'S85:S231)':where.length?'=COUNTIFS('+args+')':'=COUNT('+rg('S')+')';
 dd(da,n,[nm,count,sum('S'),sum('T'),sum('U'),divider('E'+n,'D'+n),divider('E'+n,'F'+n),sum('G'),sum('H'),divider('J'+n,'I'+n)]);
}
fmt(R(da,'C7:F15'),whole);fmt(R(da,'G7:G15'),pct);fmt(R(da,'H7:H15'),'0.000');fmt(R(da,'I7:J15'),whole);fmt(R(da,'K7:K15'),pct);
band(da,17,'K','日常交互表现');head(da,18,['样本范围','均速','速度中位','最高速度','TTFT 中位 ms','耗时中位 ms','有复用请求','输出','思考','正文代理']);
dd(da,19,['S09 请求级统计','=AVERAGE('+rg('N')+')','=MEDIAN('+rg('N')+')','=MAX('+rg('N')+')','=MEDIAN('+rg('O')+')','=MEDIAN('+rg('Q')+')','=COUNTIFS('+rg('H')+',">0")','=SUM('+rg('I')+')','=SUM('+rg('J')+')','=SUM('+rg('K')+')']);
fmt(R(da,'C19:G19'),spd);fmt(R(da,'H19:K19'),whole);
note(da,21,'正文代理只覆盖无工具的 15 项。工具输出未从正文中独立分词。思考与正文代理之和可能小于总输出。');
note(da,22,'R2 有 146 条带草稿计数的请求。一小时进程总量见证据中的连续运行汇总，计入一次取消时的在途 Token。');
const s=tabs['总览'];layout(s,'Qwen4 Ultimate   /   Splash R3',[26,16,15,18,15,15,17,17,16],37);
note(s,5,'2026 年 12 月 22 日 12:00 截止，UTC+8。空白为缺测或不适用。各表有交集，请勿跨表合计请求数。');
band(s,7,'J','正式使用窗口');head(s,8,['场景','请求数','解码中位','平均解码','TTFT 中位 ms','接受率','每轮接受','已复用','复用率']);
dd(s,9,['R3 日常','=日常分析!C7','=日常分析!D19','=日常分析!C19','=日常分析!F19','=日常分析!G7','=日常分析!H7','=日常分析!J7','=日常分析!K7']);
fmt(R(s,'D9:F9'),spd);fmt(R(s,'G9'),pct);fmt(R(s,'H9'),'0.000');fmt(R(s,'I9'),whole);fmt(R(s,'J9'),pct);
band(s,11,'J','迁移前后单路解码速度');head(s,12,['场景','oMLX','Splash','提速','旧总秒','新总秒','总缩时','版本']);
for(let i=0;i<6;i++)dd(s,13+i,['B','C','D','E','I','J','K','L'].map(c=>"='引擎对照'!"+c+(i+7)));
fmt(R(s,'C13:D18'),spd);fmt(R(s,'E13:E18'),pct);fmt(R(s,'F13:G18'),secs);fmt(R(s,'H13:H18'),pct);
band(s,20,'J','八路任务与一小时验收');head(s,21,['R2 全行验证','单路均速','合计 TPS','最大批宽','扩展效率','排队毫秒','Jain','Metal GiB','复用率']);
for(let i=0;i<2;i++)dd(s,22+i,['B','D','E','H','G','I','J','K','L'].map(c=>"='并发分析'!"+c+(i===0?11:16)));
fmt(R(s,'C22:D23'),spd);fmt(R(s,'F22:F23'),pct);fmt(R(s,'G22:G23'),spd);fmt(R(s,'H22:H23'),'0.00000');fmt(R(s,'I22:I23'),spd);fmt(R(s,'J22:J23'),pct);
head(s,25,['连续运行','样本','秒数','Metal 峰 GiB','起始 Swap','结束 Swap','SSD 起始 GiB','SSD 结束 GiB','系统压力异常']);
dd(s,26,['R2 每五秒采样',"=COUNT('一小时采样'!B7:B727)","=MAX('一小时采样'!B7:B727)","=MAX('一小时采样'!I7:I727)","='一小时采样'!L7","='一小时采样'!L727","='一小时采样'!K7","='一小时采样'!K727",'=COUNTIFS(\'一小时采样\'!M7:M727,">1")']);
fmt(R(s,'D26:I26'),spd);
note(s,28,'速度为 tok/s，Swap 为 MiB。单路为各条件一次实测。并发为校验码工作负载，全程合计含等待时间。');
band(s,30,'J','查看原始数据');note(s,31,'引擎对照、并发分析和日常分析可追溯到后续明细表。单路与同题保留了失败、未完成及自动验证行样本。');
note(s,32,'引擎请求含 R2 与 R3。S01 是早期测试，S02 含一小时长稳，S06 是候选，S07 与 S08 为正式验收，S09 为日常。');
note(s,33,'旧引擎请求、旧验证计数和小时数据记录的事件不同。早期测试和任务验收补充了旧版报告及压缩、工具和写作结果。');
note(s,34,'同机使用同一主模型。草稿、引擎和缓存实现随版本变化。正文代理为无工具时的输出减思考，可能含结束标记。');
await fs.mkdir('xlsxQA',{recursive:true});
R(s,'I13:I18').format.horizontalAlignment='center'; R(cc,'L7:L17').format.horizontalAlignment='center';wb.recalculate();
const ex=await SpreadsheetFile.exportXlsx(wb);await ex.save(dest);
console.log('saved');
for (const name of Object.keys(tabs)){
 let span=main.includes(name)?({总览:'A1:J35',引擎对照:'A1:L35',并发分析:'A1:M43',日常分析:'A1:K23'})[name]:'A1:'+col(Math.min(data.find(g=>g.name===name).fields.length+1,10))+'11';
 const p=await wb.render({sheetName:name,range:span,scale:1,format:'png'}); await fs.writeFile('xlsxQA/'+name+'.png',new Uint8Array(await p.arrayBuffer()))
}
const check=await SpreadsheetFile.importXlsx(await FileBlob.load(dest));
const inspect=await check.inspect({kind:'table',range:'总览!B8:J26',include:'values,formulas',tableMaxRows:19,tableMaxCols:9,maxChars:5200});
await fs.writeFile('xlsxQA/inspection.txt',inspect.ndjson);
console.log((await check.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:10},summary:'errors'})).ndjson.slice(-510));
const at=(t,c)=>check.worksheets.getItem(t).getRange(c);
for(const loc of ['B9:J9','B18:I18','B22:J23','B26:J26'])console.log(loc,at('总览',loc).values);
console.log(at('日常分析','C7:H15').values);
for(const g of data){const a=at(g.name,'B7:'+col(g.fields.length+1)+(g.rows.length+6)).values;if(a.length!==g.rows.length)throw Error(g.name);for(const [i,r] of g.rows.entries())for(const [k,x] of r.entries())if(x!=null&&a[i][k]!==x&&!(typeof x==='number'&&Math.abs(a[i][k]-x)<0.000001)) throw Error([g.name,i,k,a[i][k],x].join(','))}
const change=at('单路与同题','P7');
for (const value of [100,0,null,285]){change.values=[[value]];check.recalculate();console.log('edit test',value,at('总览','E13').values)}
console.log('reopen complete');
