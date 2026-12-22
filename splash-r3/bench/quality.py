from probe import *
import io,base64
from PIL import Image,ImageDraw
im=Image.new('RGB',(640,480),'white');d=ImageDraw.Draw(im)
for i,col in enumerate(['red','blue','green','blue','blue','red','red','green','blue','red','red','green']):
 x=80+i%4*160;y=80+i//4*160
 (d.rectangle if i in (0,3,5,8,9) else d.ellipse)((x-50,y-50,x+50,y+50),fill=col)
buf=io.BytesIO();im.save(buf,'PNG')
def ask(s):return [dict(role='user',content=s)]
def visual():
 m=run('vision',ask([dict(type='image_url',image_url={'url':'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()}),dict(type='text',text='看图。从左到右、从上到下计数。只返回一个JSON数组，依次写红色图形总数、蓝色正方形数、绿色圆形数、第2行第3列图形的中文颜色名。')]),temperature=0)
 assert json.loads(m['content'])==[5,2,3,'红色']
def tool():
 tools=[dict(type='function',function=dict(name='lookup_stock',description='读取仓库库存，遇到错误按返回指示重试。',parameters=dict(type='object',properties={'sku':{'type':'string'}},required=['sku'],additionalProperties=False)))]
 msg=ask('使用 lookup_stock 查询 SKU M42 的库存。如果工具返回替代 SKU，就以新 SKU 重试。预留 17 个后剩几个？最终只回复剩余数字。')
 for i,(key,content) in enumerate([('M42','{"error":"moved","retry_sku":"Z91"}'),('Z91','{"stock":96}')]):
  m=run('tool'+str(i),msg,tools=tools,temperature=0)
  c,=m['tool_calls'];assert c['function']['name']=='lookup_stock' and json.loads(c['function']['arguments'])=={'sku':key}
  msg.extend([m,dict(role='tool',tool_call_id=c['id'],content=content)])
 assert run('tool2',msg,tools=tools,temperature=0)['content'].strip()=='79'
def chinese():
 s='\n'.join(f'第{i}批：{("东区","西区","南区")[i%3]}，数量{i%47+5}件，{"取消" if i%5==0 else "已交付"}。' for i in range(1,650))
 m=run('chinese',ask(s+'\n只统计第3、198、450、648批中的东区已交付批次。忽略其余，按批次号降序给出编号列表 ids 和总件数 total，输出 JSON。'),temperature=0,response_format={'type':'json_schema','json_schema':{'name':'delivery','strict':True,'schema':{'type':'object','properties':{'ids':{'type':'array','items':{'type':'integer'}},'total':{'type':'integer'}},'required':['ids','total'],'additionalProperties':False}}})
 assert json.loads(m['content'])==dict(ids=[648,198,3],total=sum(i%47+5 for i in (3,198,648)))
