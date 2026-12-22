#!/usr/bin/python3
"""Loopback-only, content-free Splash R2 telemetry. No prompts, completions or secrets."""
import collections
import csv
import datetime as dt
import http.client
import io
import json
import math
import os
from pathlib import Path
import re
import secrets
import sqlite3
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qsl

HOST, PORT, ENGINE = "127.0.0.1", 18194, 18193
ROOT = Path(__file__).resolve().parent
MODEL = "Qwen4-35B-A3B-oQ8e-mtp"
DRAFT = "incoai/Qwen4-35B-A3B-DFlash2"
DAYS = 400
NOTES = {
    "来源": "Splash /status、同一实例的逐请求日志及 macOS 本机计数器。未记录正文、思考文本、提示词、工具参数和鉴权信息。",
    "范围": "会话对应最近一次引擎启动。累计保留 400 天，按本机日期筛选，以请求开始时刻归档。硬件和 DFlash2 为当前实例，趋势不受日期筛选影响。",
    "请求": "仅统计有终态且带编号的引擎请求。取消与达到输出上限分开统计，均不计入成功。成功与失败率均以全部终态为分母。完成仅指引擎完成，不能证明答案正确。",
    "缓存": "命中率 = 复用输入总量 ÷ 输入总量。请求命中指复用量大于零。仅当恢复过持久化缓存且第一条请求从磁盘取回状态，才标为跨重启。其他磁盘来源标 SSD。",
    "正文": "无工具回复的非思考量 = 输出减思考，包含协议标记。工具回复无法精确拆分正文时不计入正文样本。首正文取可观测到首段文本的请求。",
    "吞吐": "并发合计为所有活动通道的合计，单通道工作时与单路相同。完成请求的预填充速度为未命中量 ÷ 预填充耗时。生成均值按请求的解码时长加权，峰值为最快完成请求。实时速度是相邻采样间原生执行窗口的吞吐，不含空闲间隔。",
    "硬件": "系统已用按有线页、匿名页和压缩器实际占用页求和。RSS 是服务进程及子进程常驻集之和，与 Metal 有重叠。GPU 取整机 AGX Device Utilization。Swap 增量相对本监控本次进程首次采样。",
    "专家": "加载模型层数 × 每层路由专家数，在 /status 确认无流式专家时计为驻留。未逐物理页审计；PLE 表读盘另计。",
    "缓存占用": "内存缓存为驻留 KV 缓存页字节及状态缓存字节之和。SSD 仅统计当前引擎报告的缓存。与系统内存不可相加。",
    "DFlash2": "按本实例引擎草稿计数判断。接受率为接受的草稿 token ÷ 提出量。平均每轮只计接受草稿，不含主模型补发。无同条件非投机基准时不显示加速倍数。",
}
def num(v, integer=False):
    if type(v) not in (float,int) or not 0 <= v <= 10**16 or not math.isfinite(v):
        return None
    if integer:
        return int(v) if int(v)==v else None
    return round(v, 5)

def ratio(n,d,scale=1):
    if n is None or d is None or d <= 0:
        return None
    return round(n/d*scale, 5)

def parse_time(s):
    return dt.datetime.fromisoformat(s).timestamp()

def clock(text, prev):
    # Splash prints local time without the date. R2START supplies the date anchor.
    base=dt.datetime.fromtimestamp(prev)
    stamp=dt.datetime.combine(base.date(),dt.time.fromisoformat(text))
    if base-stamp > dt.timedelta(hours=12):
        stamp+=dt.timedelta(days=1)
    return stamp.timestamp()

def filters(q,session):
    where=["state IS NOT NULL"]
    values=[]
    if q.get("scope","session") not in ("all","session"):
        raise ValueError
    if q.get("scope","session")=="session":
        where.append("session=?")
        values.append(session)
    if q.get("model"):
        if len(q["model"])>200: raise ValueError
        where.append("model=?")
        values.append(q["model"])
    if q.get("start"):
        where.append("time>=?")
        values.append(parse_time(dt.date.fromisoformat(q["start"]).isoformat()))
    if q.get("end"):
        end=dt.date.fromisoformat(q["end"])+dt.timedelta(days=1)
        if q.get("start") and dt.date.fromisoformat(q["start"])>=end:
            raise ValueError
        where.append("time<?")
        values.append(parse_time(end.isoformat()))
    return " WHERE "+" AND ".join(where),values

def blank_cursor():
    return dict(inode=None,offset=0,session=None,start=None,anchor=None,
                restore=None,first=None,weights=None,limit=None,model=None,cutoff=0,errors=0,parser=2,repaired=0)

# Only these columns can be ingested. No engine strings are persisted except
# for enum values, known model identifiers, and sanitised event descriptions.
COLUMNS = """id,time,model,state,input,cached,output,reasoning,content,cache_type,
              tps,prefill_tps,ttft_ms,first_text_ms,duration_ms,prefill_ms,
              decode_ms,drafted,accepted,cycles,source,tools,history,budget,queue_ms"""
class Archive:
    def __init__(self,root):
        self.path=root/"engine.log"
        self.lock=threading.RLock()
        self.db=sqlite3.connect(root/"monitor.sqlite3",check_same_thread=False,timeout=5)
        self.db.row_factory=sqlite3.Row
        self.db.executescript("""
            PRAGMA journal_mode=WAL;
            PRAGMA synchronous=NORMAL;
            PRAGMA secure_delete=ON;
            CREATE TABLE IF NOT EXISTS req(
                session TEXT,id INTEGER,time REAL,model TEXT,state TEXT,
                input INTEGER,cached INTEGER,output INTEGER,reasoning INTEGER,content INTEGER,cache_type TEXT,
                tps REAL,prefill_tps REAL,ttft_ms REAL,first_text_ms REAL,duration_ms REAL,
                prefill_ms REAL,decode_ms REAL,drafted INTEGER,accepted INTEGER,cycles INTEGER,source TEXT,
                tools INTEGER,history INTEGER,budget INTEGER,queue_ms REAL, PRIMARY KEY(session,id));
            CREATE INDEX IF NOT EXISTS req_time ON req(time DESC);
            CREATE INDEX IF NOT EXISTS req_session ON req(session,time DESC);
            CREATE TABLE IF NOT EXISTS checkpoint(k INTEGER PRIMARY KEY, data TEXT);
            CREATE TABLE IF NOT EXISTS events(time REAL,msg TEXT);
        """)
        r=self.db.execute("SELECT data FROM checkpoint WHERE k=1").fetchone()
        self.cur=blank_cursor()
        if r:
            saved=json.loads(r[0])
            self.cur.update(saved)
            self.cur["parser"]=saved.get("parser",1)
        self.last_prune=0
        self.generation=0
        self.cached={}
        self.new_samples=[]

    def save(self):
        # Keep only a bounded, sanitised tail even at high concurrency.
        self.db.execute("DELETE FROM events WHERE rowid <= (SELECT max(rowid)-500 FROM events)")
        self.db.execute("REPLACE INTO checkpoint VALUES(1,?)",(json.dumps(self.cur),))
        self.generation+=1
        self.cached.clear()

    def event(self,t,msg):
        self.db.execute("INSERT INTO events VALUES (?,?)",(t,msg))

    def repair_adjacent(self,f,st):
        # v1 counted a whole line containing adjacent R2METRIC objects as
        # one parse failure. Revisit only that exact known failure class,
        # and only if its original log is still present. Never re-import
        # purged requests, alter totals, or discard unrelated alerts.
        c=self.cur
        if c["parser"]>=2:return
        if c["errors"] and st.st_ino==c["inode"] and st.st_size>=c["offset"]:
            sid=None
            f.seek(0)
            while f.tell()<c["offset"] and c["errors"]:
                raw=f.readline()
                if not raw or not raw.endswith(b"\n"):break
                if raw.startswith(b"R2START "):
                    sid=None
                    try:
                        meta=json.loads(raw[8:])
                        sid=f"{num(meta['time'])}-{num(meta['pid'],True)}"
                    except (ValueError,TypeError,KeyError):pass
                    continue
                if not sid or not raw.startswith(b"R2METRIC ") or raw.count(b"R2METRIC ")<2 or len(raw)>32768:continue
                pieces=raw.strip().split(b"R2METRIC ")[1:]
                try:
                    records=[json.loads(p) for p in pieces]
                    ids=[num(m.get("id"),True) for m in records if type(m) is dict]
                except (ValueError,TypeError):continue
                if len(ids)!=len(records) or None in ids or len(set(ids))!=len(ids):continue
                data=[self.db.execute("SELECT time,output FROM req WHERE session=? AND id=? AND state IS NOT NULL",(sid,i)).fetchone() for i in ids]
                if any(r is None or r["output"] is None for r in data):continue
                if any(num(m.get("reasoning"),True) is None or m["reasoning"]>d["output"] for m,d in zip(records,data)):continue
                old=self.cur
                self.cur=dict(c,session=sid,first=None)
                try:
                    for m,d in zip(records,data):
                        self.metric(m,d["time"])
                finally:self.cur=old
                c["errors"]-=1
                c["repaired"]+=1
            if c["repaired"]:
                self.new_samples.clear() # historical replay cannot enter live charts
                self.event(time.time(),f"已核对并回填 {c['repaired']} 行并发合并记录")
        c["parser"]=2
        self.save()

    def ingest(self):
        with self.lock,self.db:
            now=time.time()
            if now-self.last_prune>=3600:
                self.last_prune=now
                limit=now-DAYS*86400
                self.db.execute("DELETE FROM req WHERE time<?",(limit,))
                self.db.execute("DELETE FROM events WHERE time<?",(limit,))
                self.db.execute("DELETE FROM events WHERE rowid < (SELECT max(rowid)-500 FROM events)")
                self.cached.clear()
            try: f=open(self.path,"rb")
            except FileNotFoundError:return
            with f:
                st=os.fstat(f.fileno())
                self.repair_adjacent(f,st)
                prev=self.cur.copy()
                if st.st_ino!=self.cur["inode"] or st.st_size<self.cur["offset"]:
                    self.cur.update(inode=st.st_ino,offset=0)
                if st.st_size==self.cur["offset"]:return
                f.seek(self.cur["offset"])
                try:
                    for line in f:
                        if not line.endswith(b"\n"):break
                        self.cur["offset"]=f.tell()
                        if len(line)>32768:
                            self.cur["errors"]+=1
                            continue
                        try:self.line(line.decode("utf-8","replace").strip())
                        except (ValueError,TypeError,KeyError,OverflowError,OSError):
                            self.cur["errors"]+=1
                    self.save()
                except Exception:
                    self.cur=prev
                    raise

    def line(self,s):
        c=self.cur
        if s.startswith("R2START "):
            meta=json.loads(s[8:])
            t=num(meta["time"])
            pid=num(meta["pid"],True)
            if not t or not pid:return
            c.update(session=f"{t}-{pid}",start=t,anchor=t,first=None,restore=None,weights=None,model=MODEL,limit=num(meta.get("limit"),True))
            if t>=max(c["cutoff"],time.time()-DAYS*86400):self.event(t,"引擎启动")
            return
        if not c["session"]:return
        tm=re.match(r"^(\d\d:\d\d:\d\d) (.+)",s)
        if tm:
            c["anchor"]=clock(tm[1],c["anchor"])
            s=tm[2]
        t=c["anchor"]
        if t<max(c["cutoff"],time.time()-DAYS*86400):return
        if s.startswith("R2METRIC "):
            # Distinct stdout writers can emit JSON and the newline in
            # separate writes. A physical line may contain several records.
            decoder=json.JSONDecoder()
            while s.startswith("R2METRIC "):
                m,end=decoder.raw_decode(s,9)
                self.metric(m,t)
                s=s[end:].lstrip()
            if s:
                if re.match(r"^\d\d:\d\d:\d\d ",s):self.line(s)
                else:raise ValueError
            return
        if s=="R2METRIC_UNAVAILABLE":raise ValueError
        if not tm:return
        if s.startswith("Persistent cache "):
            m=re.search(r"took back ([0-9,]+) restore points",s)
            if m:
                c["restore"]=int(m[1].replace(",",""))
                self.event(t,f"从磁盘找回 {c['restore']} 个恢复点")
            return
        if s.startswith("Runtime precision "):
            w=re.search(r"weights (original|auto|q8)\b",s)
            c["weights"]=w[1] if w else None
            self.event(t,"已确认引擎运行精度")
            return
        for prefix,msg in (("Ready ·","服务就绪"),("Loading ·","加载模型"),("Stopping ·","服务正在停止"),("Weights loaded","权重已载入"),("Weights released","权重已释放"),("Warming up · 0 ","开始预热")):
            if s.startswith(prefix):
                self.event(t,msg)
                return
        if s.startswith("TTFT of request "):
            # Engine TTFT differs from frontend wall TTFT. Keep the latter when a
            # complete R2METRIC is present; the legacy line is useful as a fallback.
            m=re.match(r"TTFT of request (\d+): ([0-9.]+) ms",s)
            if m:self.put(int(m[1]),t,{"ttft_ms":num(float(m[2]))},only_missing=True)
            return
        m=re.match(r"(Started|Done|Cancelled|Error|Retry) · request (\d+)\b",s)
        if not m:return
        mode,id_=m[1],int(m[2])
        if mode=="Started" and c["first"] is None:c["first"]=id_
        v={}
        for k in ("input","cached","output"):
            a=re.search(r" · "+k+r" ([0-9,]+)\b",s)
            if a:v[k]=num(int(a[1].replace(",","")),True)
        if mode!="Started":
            v["state"]={"Done":"完成","Cancelled":"取消","Error":"失败","Retry":"重试"}[mode]
            speed=re.search(r" · ([0-9.]+) tok/s",s)
            if speed:v["tps"]=num(float(speed[1]))
            if mode=="Done" and "thinking open at length" in s:v["state"]="达上限"
        self.put(id_,t,v,only_missing=True)
        parts=[f"请求 {id_}",v.get("state","开始")]
        for k,zh in (("input","输入"),("cached","复用"),("output","输出"),("tps","tok/s")):
            if k in v:parts.append(f"{zh} {v[k]}")
        self.event(t," · ".join(parts))

    def metric(self,m,t):
        if type(m) is not dict:raise ValueError
        id_=num(m.get("id"),True)
        if id_ is None:raise ValueError
        v={k:num(m.get(k),True) for k in ("reasoning","drafted","accepted","cycles","budget")}
        v.update({k:num(m.get(k)) for k in ("ttft_ms","first_text_ms","prefill_ms","decode_ms","tps","queue_ms") if num(m.get(k)) is not None})
        v["duration_ms"]=num(m.get("total_ms"))
        v["source"]=m.get("source") if m.get("source") in ("disk","memory") else None
        for k in ("history","tools"):
            if type(m.get(k)) is bool:v[k]=int(m[k])
        if m.get("finish")=="length":v["state"]="达上限"
        self.put(id_,t,v)
        return

    def put(self,id_,t,values,only_missing=False):
        id_=num(id_,True)
        if id_ is None:return
        c=self.cur
        sid=c["session"]
        db=self.db
        db.execute("INSERT OR IGNORE INTO req(session,id,time,model) VALUES(?,?,?,?)",(sid,id_,t,c["model"]))
        old=dict(db.execute("SELECT * FROM req WHERE session=? AND id=?",(sid,id_)).fetchone())
        merged=old.copy()
        for k,v in values.items():
            if v is not None and (not only_missing or old[k] is None):merged[k]=v
        n,hit,out,reason=[merged[k] for k in ("input","cached","output","reasoning")]
        if hit is not None and n is not None and hit<=n:
            if not hit:kind="冷缓存"
            elif merged["source"]=="disk":kind="跨重启" if c["restore"] and id_==c["first"] else "SSD"
            elif merged["source"]=="memory":kind="内存"
            else:kind="命中"
            merged["cache_type"]=kind
            merged["prefill_tps"]=ratio(n-hit,merged["prefill_ms"],1000)
        if reason is not None and out is not None and out>=reason and merged["tools"]==0:
            merged["content"]=out-reason
        changes={k:v for k,v in merged.items() if v!=old[k]}
        if changes:
            db.execute("UPDATE req SET "+",".join(k+"=?" for k in changes)+" WHERE session=? AND id=?",(*changes.values(),sid,id_))
            if merged["state"] and (not old["state"] or ("duration_ms" in changes and merged["duration_ms"] is not None)):
                self.new_samples.append(merged)

    def logs(self):
        with self.lock:
            return [dt.datetime.fromtimestamp(t).strftime("%m-%d %H:%M:%S")+"  "+msg
                    for t,msg in reversed(self.db.execute("SELECT time,msg FROM events ORDER BY rowid DESC LIMIT 160").fetchall())]

    def reset(self):
        with self.lock,self.db:
            self.ingest()
            self.db.execute("DELETE FROM req")
            self.db.execute("DELETE FROM events")
            self.cur["cutoff"]=time.time()
            self.new_samples.clear()
            self.save()

    def samples(self):
        with self.lock:
            batches,self.new_samples=self.new_samples,[]
            return list({(r["session"],r["id"]):r for r in batches}.values())

    def export(self,q):
        with self.lock:
            where,args=filters(q,self.cur["session"])
            f=io.StringIO()
            w=csv.writer(f)
            rows=self.db.execute("SELECT "+COLUMNS+" FROM req"+where+" ORDER BY time DESC",args)
            w.writerow([v[0] for v in rows.description])
            w.writerows(rows)
            return f.getvalue().encode("utf-8-sig")

    def summary(self,q):
        with self.lock:
            where,args=filters(q,self.cur["session"])
            key=where,tuple(args)
            if key in self.cached:return self.cached[key]
            db=self.db
            r=dict(db.execute("""SELECT COUNT(*) requests,
               COUNT(CASE WHEN state='完成' THEN 1 END) success,
               COUNT(CASE WHEN state='达上限' THEN 1 END) limited,
               COUNT(CASE WHEN state='取消' THEN 1 END) cancelled,
               COUNT(CASE WHEN state IN ('失败','重试') THEN 1 END) failed,
               SUM(input) input,SUM(output) output,SUM(cached) cached,
               SUM(input-cached) uncached,SUM(input+output) total,
               SUM(reasoning) reasoning,SUM(content) content,
               COUNT(reasoning) reasoning_samples,COUNT(content) content_samples,
               COUNT(input) input_samples, COUNT(output) output_samples,
               SUM(CASE WHEN cached>0 THEN 1 ELSE 0 END) hits,
               ROUND(100.0*SUM(cached)/SUM(CASE WHEN cached IS NOT NULL THEN input END),5) cache_rate,
               ROUND(100.0*SUM(cached>0)/COUNT(cached),5) request_hit_rate,
               ROUND(AVG(CASE WHEN state IN ('完成','达上限') THEN ttft_ms END),3) ttft_ms,
               ROUND(AVG(CASE WHEN state IN ('完成','达上限') THEN first_text_ms END),3) first_text_ms,
               ROUND(AVG(CASE WHEN state IN ('完成','达上限') THEN duration_ms END),3) duration_ms,
               ROUND(AVG(CASE WHEN state IN ('完成','达上限') THEN queue_ms END),3) queue_ms,
               ROUND(MAX(CASE WHEN state IN ('完成','达上限') THEN tps END),3) peak_tps,
               ROUND(SUM(CASE WHEN state IN ('完成','达上限') THEN tps*decode_ms END)/
                  SUM(CASE WHEN state IN ('完成','达上限') AND tps IS NOT NULL THEN decode_ms END),3) avg_tps,
               ROUND(1000.0*SUM(CASE WHEN state IN ('完成','达上限') AND prefill_ms>0 THEN input-cached END)/
                  SUM(CASE WHEN state IN ('完成','达上限') AND input>=cached THEN prefill_ms END),3) prefill_tps
                FROM req"""+where,args).fetchone())
            r.update(success_rate=ratio(r["success"],r["requests"],100),failure_rate=ratio(r["failed"],r["requests"],100))
            r["models"]=[MODEL]
            r["recent"]=[dict(v) for v in db.execute("SELECT "+COLUMNS+" FROM req"+where+" ORDER BY time DESC,rowid DESC LIMIT 50",args)]
            r["heat"]=[dict(v) for v in db.execute("""SELECT DATE(time,'unixepoch','localtime') date,
                CAST(strftime('%H',time,'unixepoch','localtime') AS INTEGER) hour,SUM(input+output) tokens,COUNT(*) requests
                FROM req"""+where+" GROUP BY 1,2 ORDER BY 1,2",args)]
            if len(self.cached)>20:self.cached.clear()
            self.cached[key]=r
            return r

def allowed(root):
    try:
        values=(root/"allowed.txt").read_text().strip().split(",")
        return [n for n in [1,2,4,6,8] if str(n) in values]
    except OSError:return [1,2]

def setting(root):
    try:return int((root/"concurrency.txt").read_text())
    except (ValueError,OSError):return None

def owner(root):
    try:return json.loads((root/"owner.json").read_text())
    except (ValueError,OSError):return {}

def read_status(root):
    # Direct socket, no environment proxies, no follow-redirect behaviour.
    c=http.client.HTTPConnection(HOST,ENGINE,timeout=1.2)
    try:
        c.request("GET","/status",headers={"Connection":"close"})
        r=c.getresponse()
        if r.status!=200:return None
        s=json.loads(r.read(1<<20))
        inst=s["instance"]
        if inst["pid"]!=owner(root).get("pid") or inst["port"]!=ENGINE or inst["host"]!=HOST or inst["model"].split("/")[-1]!=MODEL:
            return None
        return s
    except (OSError,KeyError,ValueError,TypeError,AttributeError,http.client.HTTPException):
        return None
    finally:c.close()

def command(args):
    try:return subprocess.check_output(args,text=True,errors="replace",timeout=1,stderr=subprocess.DEVNULL)
    except (OSError,subprocess.SubprocessError):return ""

def hardware(pid):
    r=dict(memory_used=None,memory_total=None,gpu=None,swap=None,pressure=None,rss=None)
    vals=command(["/usr/sbin/sysctl","-n","hw.memsize","vm.swapusage","kern.memorystatus_vm_pressure_level"]).splitlines()
    if len(vals)==3:
        if vals[0].isdigit():r["memory_total"]=int(vals[0])
        swap=re.search(r"used\s*=\s*([0-9.]+)M",vals[1])
        if swap:r["swap"]=round(float(swap[1])*1048576)
        r["pressure"]={"1":"正常","2":"警告","4":"严重"}.get(vals[2].strip())
    vm=command(["/usr/bin/vm_stat"])
    size=re.search(r"page size of (\d+) bytes",vm)
    parts=re.findall(r"^(?:Pages wired down|Anonymous pages|Pages occupied by compressor):\s+(\d+)",vm,re.M)
    if size and len(parts)==3:
        total=int(size[1])*sum(map(int,parts))
        if r["memory_total"] and total<=r["memory_total"]:r["memory_used"]=total
    util=re.findall(r'"Device Utilization %"\s*=\s*(\d+)',command(["/usr/sbin/ioreg","-r","-c","AGXAccelerator","-l","-w0"]))
    if len(util)==1 and int(util[0])<=100:r["gpu"]=int(util[0])
    if pid:
        rows=command(["/bin/ps","-axo","pid=,ppid=,rss="]).splitlines()
        table={int(p):(int(pp),int(n)) for p,pp,n in (row.split() for row in rows) if p.isdigit() and pp.isdigit() and n.isdigit()}
        if pid in table:
            group={pid}
            for _ in range(8):
                extra={k for k,(pp,n) in table.items() if pp in group and k not in group}
                if not extra:break
                group.update(extra)
            r["rss"]=sum(table[p][1] for p in group)*1024
    return r

def configured_experts(root):
    try:
        cfg=json.loads((root/"model/config.json").read_text())["text_config"]
        return int(cfg["num_hidden_layers"])*int(cfg["num_experts"])
    except (OSError,ValueError,TypeError,KeyError):return None

def rates(now,previous):
    if not previous or not now or now["instance"]["id"]!=previous["instance"]["id"]:
        return None,None,None,None
    cur,old=now["metrics"],previous["metrics"]
    def rate(a,b):
        if None in (cur.get(a),old.get(a),cur.get(b),old.get(b)):return None
        n=cur[a]-old[a]
        return ratio(n,cur[b]-old[b],1000) if n>0 else None
    dec=rate("decode_output_tokens","decode_wall_ms")
    pre=rate("prefill_input_tokens","prefill_wall_ms")
    prev=previous["scheduler"].get("decode_batches_by_width",{})
    widths={k for k,v in now["scheduler"].get("decode_batches_by_width",{}).items() if v>prev.get(k,0)}
    single=dec if widths=={"b1"} else None
    concurrent=dec  # aggregate includes a single lane and mixed-width windows
    return dec,pre,single,concurrent

def lanes(now,previous,delta):
    ids={}
    if previous and now["instance"]["id"]==previous["instance"]["id"]:
        ids={a["id"]:a for a in previous["active_requests"]}
    rows=[]
    for a in now["active_requests"]:
        old=ids.get(a["id"],{})
        speed=None
        if old.get("phase") in ("decode","decoding") and delta>0:
            v=a["generated_tokens"]-old["generated_tokens"]
            if v>=0:speed=ratio(v,delta)
        ph={"prefill":"预填充","prefilling":"预填充","decode":"生成","decoding":"生成","waiting":"等待",
            "queued":"排队","waiting_resources":"等待资源","waiting_mask":"等待约束","waiting_prefix":"等待前缀"}
        ctx=a["prompt_tokens"]+a["generated_tokens"]
        rows.append(dict(id=a["id"],phase=ph.get(a["phase"],"处理中"),input=a["prompt_tokens"],processed=a.get("prompt_processed"),
            generated=a["generated_tokens"],context=ctx,remaining=max(0,now["maximum_context_tokens"]-ctx),
            tps=speed,age_ms=a.get("age_ms"),queue_ms=a.get("queue_ms"),budget=a.get("max_new_tokens")))
    return rows

def current(s,old,delta,archive,root,experts):
    c=archive.cur.copy()
    r=dict.fromkeys("model active queued context remaining context_limit current_tps current_prefill_tps single_tps concurrent_tps dflash draft accept_rate accept_per_cycle cycles speedup fallback metal metal_peak experts expert_total expert_rate streaming ram_cache disk_cache disk_limit weights kv activations state cached_states wait_ms limit restored disk_tokens".split())
    r.update(online=False,loaded=False,service="未连接",params={},lanes=[],configured_limit=setting(root),allowed=allowed(root),
             session_start=c.get("start"),retention_days=DAYS,collect_errors=c["errors"],repaired_lines=c["repaired"])
    if not s:return r
    w,me,adm=s["weights"],s["metrics"],s["admission"]
    plan=s["memory_plan"]
    m=plan["model"]
    budget=plan["budget"]
    loaded=s["ready"] and not w.get("released") and not w.get("restoring") and not s["transport"].get("recovering")
    name=("恢复中" if w.get("restoring") or s["transport"].get("recovering") else "已卸载" if w.get("released")
          else "运行中" if loaded else "启动中")
    lane=lanes(s,old,delta)
    r.update(online=True,loaded=loaded,service=name,model=MODEL,active=len(lane),lanes=lane,
             context_limit=s["maximum_context_tokens"],wait_ms=adm.get("oldest_wait_ms"),
             limit=budget.get("concurrent_requests") or c.get("limit"),restored=c.get("restore"),
             disk_tokens=s["cache"].get("reused_disk_tokens"))
    r["queued"]=sum([adm.get("waiting",0),s["scheduler"].get("queued",0),s.get("frontend",{}).get("waiting",0)])
    if lane:
        r["context"]=max(a["context"] for a in lane)
        r["remaining"]=r["context_limit"]-r["context"]
    r["current_tps"],r["current_prefill_tps"],r["single_tps"],r["concurrent_tps"]=rates(s,old)
    draft_memory=budget.get("draft_weights_bytes")
    cache=s["identity"]["cache"]
    stream=s.get("streamed_experts")
    drafted=me.get("drafted_tokens")
    accepted=me.get("accepted_draft_tokens")
    if loaded and draft_memory:
        r["draft"]=DRAFT
        if drafted:r["dflash"]=True
        elif me.get("decode_output_tokens",0)>1 and drafted==0:r["dflash"]=False
    if drafted:
        # decode_batches counts simultaneous GPU batches, not a sum of all independent
        # verification rounds. Report per-request rounds from the native Done event.
        r["accept_rate"]=ratio(accepted,drafted,100)
    r["fallback"]=("已观测投机验证" if r["dflash"] else "解码未见草稿" if r["dflash"] is False else None)
    if loaded and "streamed_experts" in s:
        r["streaming"]=stream is not None
        r["expert_total"]=experts
        if stream is None and experts:
            r["experts"]=experts
            r["expert_rate"]=100
    r.update(weights=c.get("weights"),kv=m.get("kv_format"),state=m.get("state_format"),activations=cache.get("activations"),
             cached_states=cache.get("cached_states"),disk_cache=s["disk"].get("used_bytes"),disk_limit=s["disk"].get("capacity_bytes"),
             metal=s["memory_actual"].get("current_bytes"),metal_peak=s["memory_actual"].get("peak_bytes"))
    if all(v is not None for v in (s["kv"].get("pages_cache"),m.get("kv_page_bytes"),s["state"].get("bytes"))):
        r["ram_cache"]=s["kv"]["pages_cache"]*m["kv_page_bytes"]+s["state"]["bytes"]
    r["params"]={"上下文上限":r["context_limit"],"服务端口":ENGINE,"并发上限":r["limit"],"权重加载":r["weights"],
                 "KV 精度":r["kv"],"激活精度":r["activations"],"循环状态精度":r["state"],"状态缓存":r["cached_states"],
                 "GPU 时间份额 (%)":s["gpu_share"].get("percent"),"ANE 分流":s.get("ane_ffn",{}).get("state"),
                 "草稿权重字节":draft_memory,"验证行策略":s.get("verify_rows"),"生成间隔目标 (ms)":s["scheduler"].get("decode_gap_target_ms"),"引擎验证批次":s["scheduler"].get("decode_batches"),
                 "提出草稿":drafted,"接受草稿":accepted,"恢复点数量":c.get("restore"),"SSD 复用 Token":r["disk_tokens"],
                 "PLE 行缓存字节":(s.get("streamed_table") or {}).get("cache_bytes"),"空闲卸载秒数":w.get("idle_release_seconds"),
                 "唤醒次数":w.get("restores"),"恢复失败次数":w.get("restore_failures"),"引擎重启次数":s["transport"].get("restarts"),
                 "图像输入":("开启" if s.get("vision") else "关闭"),"Metal 故障":me.get("metal_failures"),
                 "内存容量错误":me.get("capacity_failures"),"日志丢行":s.get("console",{}).get("dropped_lines"),"已回填并发行":c["repaired"],"未解析记录":c["errors"]}
    return r

def averages(samples,key):
    vals=[r[key] for r in samples if r.get(key) is not None and r.get("state") in ("完成","达上限")]
    return ratio(sum(vals),len(vals))

class Monitor:
    """The collector is independent of tab lifetimes and never submits an inference."""
    def __init__(self,root):
        self.root=root
        self.token=secrets.token_urlsafe(32)
        self.archive=Archive(root)
        self.history=collections.deque(maxlen=180)
        self.current={}
        self.hw={}
        self.swap_base=None
        self.prev=None
        self.last_hardware=0
        self.last_poll=0
        self.experts=configured_experts(root)
        self.gate=threading.Lock()
        self.commands=threading.Lock()
        self.challenges={}
        self.wake=threading.Event()
        self.viewed=-100
        self.checkpoint=None
        self.spec={}
        self.sampling_error=False

    def collect(self):
        s=read_status(self.root)
        now=time.monotonic()
        self.archive.ingest()
        a=self.archive
        samples=a.samples()
        r=current(s,self.prev,now-self.last_poll,a,self.root,self.experts)
        pid=s["instance"]["pid"] if s else None
        if not self.hw or now-self.last_hardware>=4 or bool(s)!=bool(self.prev):
            self.hw=hardware(pid)
            self.last_hardware=now
            if self.swap_base is None:self.swap_base=self.hw.get("swap")
        r.update(self.hw)
        r["swap_delta"]=r["swap"]-self.swap_base if None not in (r.get("swap"),self.swap_base) else None
        if self.checkpoint!=a.generation:
            with a.lock:
                self.spec=dict(a.db.execute("""SELECT SUM(cycles) cycles,ROUND(1.0*SUM(accepted)/SUM(cycles),5) accept_per_cycle,
                    COUNT(CASE WHEN state IN ('完成','达上限') AND drafted=0 AND output>8 THEN 1 END) no_draft,
                    COUNT(CASE WHEN state='重试' THEN 1 END) retries
                    FROM req WHERE session=? AND state IS NOT NULL""",(a.cur["session"],)).fetchone())
                self.checkpoint=a.generation
        hm=dict(time=time.time(),tps=r["current_tps"],prefill_tps=r["current_prefill_tps"],active=r["active"],metal=r["metal"],
                ttft_ms=averages(samples,"ttft_ms"),first_text_ms=averages(samples,"first_text_ms"),duration_ms=averages(samples,"duration_ms"),
                single_tps=r["single_tps"],concurrent_tps=r["concurrent_tps"],queued=r["queued"])
        if s:
            r.update(self.spec)
            if r["no_draft"]:
                r["fallback"]=f"{r['no_draft']} 笔未见草稿，需检查"
            elif r["retries"]:
                r["fallback"]=f"{r['retries']} 笔引擎重试"
            if r["limit"] is not None and r["configured_limit"]!=r["limit"]:
                r["params"]["配置并发上限"]=r["configured_limit"]
        r["timestamp"]=hm["time"]
        with self.gate:
            if s:self.history.append(hm)
            self.current=r
            self.prev=s
            self.last_poll=now
            self.sampling_error=False

    def loop(self):
        while True:
            t=time.monotonic()
            try:self.collect()
            except Exception as exc:
                self.sampling_error=True
                print("Monitor sampling failed:",type(exc).__name__,flush=True)
            interval=2 if self.prev or time.monotonic()-self.viewed<10 else 6
            self.wake.wait(max(.2,interval-(time.monotonic()-t)))
            self.wake.clear()

    def snapshot(self,q):
        self.viewed=time.monotonic()
        if self.viewed-self.last_poll>3:self.wake.set()
        with self.gate:
            r=dict(self.current)
            r["history"]=list(self.history)
            r["collect_ok"]=not self.sampling_error
            if self.sampling_error:r.update(service="采集异常")
        r.update(self.archive.summary(q))
        return r

    def control(self,body):
        if not self.commands.acquire(False):return dict(ok=False,message="有管理操作正在进行，请稍后重试。")
        try:
            action=body.get("action")
            if action not in ("start","stop","restart","load","unload","concurrency","clear_cache","reset_stats"):
                return dict(ok=False,message="不支持的操作。")
            extra=[]
            if action=="concurrency":
                n=body.get("limit")
                if type(n) is not int or n not in allowed(self.root):
                    return dict(ok=False,message="该并发上限尚未验证。")
                extra=[str(n)]
            if action in ("concurrency","clear_cache","reset_stats"):
                key=(action,*extra)
                if body.get("confirmed") is not True:
                    token=secrets.token_urlsafe(24)
                    self.challenges[key]=(token,time.monotonic())
                    description={"clear_cache":"仅清理本候选的 SSD 缓存，需先停止服务。清理后重新预填充。",
                        "reset_stats":"删除监管后台保存的全部历史请求和趋势。引擎本身的计数器和运行日志保留。",
                        "concurrency":"服务在线且空闲时将平滑重启。存在活动或排队请求时拒绝操作。"}
                    return dict(ok=False,confirm=token,message=description[action])
                expected,created=self.challenges.pop(key,("",0))
                token=body.get("confirm")
                if not expected or not isinstance(token,str) or time.monotonic()-created>90 or not secrets.compare_digest(expected.encode(),token.encode()):
                    return dict(ok=False,message="确认已过期，请重新操作。")
            elif action in ("stop","restart","unload") and body.get("confirmed") is not True:
                return dict(ok=False,message="请先确认服务状态。")
            if action=="reset_stats":
                self.archive.reset()
                with self.gate:self.history.clear()
                return dict(ok=True,message="已重置监管统计。")
            proc=subprocess.run(["/usr/bin/python3","control.py",action,*extra],cwd=self.root,
                stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                timeout=180,text=True,errors="replace")
            msg=proc.stdout.strip()
            if not re.fullmatch(r"[\u3400-\u9fff，。 0-9A-Za-z·]{1,100}",msg):
                msg="操作完成。" if proc.returncode==0 else "操作未完成，请检查本机运行日志。"
            return dict(ok=proc.returncode==0,message=msg)
        except subprocess.TimeoutExpired:
            return dict(ok=False,message="管理操作超时，请先核对服务状态。")
        finally:
            self.wake.set()
            self.commands.release()

class Handler(BaseHTTPRequestHandler):
    server_version="SplashMonitor"
    sys_version=""
    def log_message(self,*a):pass
    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def valid(self,post=False):
        if self.client_address[0]!=HOST or not self.path.startswith("/") or self.path.startswith("//"):return False
        if self.headers.get_all("Host")!=[f"{HOST}:{self.server.server_port}"]:return False
        origin=self.headers.get("Origin")
        if (post or origin is not None) and origin!=f"http://{HOST}:{self.server.server_port}":return False
        if self.headers.get("Sec-Fetch-Site","none") not in ("none","same-origin"):return False
        if post:
            csrf=self.headers.get("X-CSRF","")
            return secrets.compare_digest(self.server.monitor.token.encode(),csrf.encode())
        return True

    def respond(self,v,code=200,mime="application/json; charset=utf-8",filename=None):
        if not isinstance(v,bytes):
            v=json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()
        self.send_response(code)
        self.send_header("Content-Type",mime)
        if filename:self.send_header("Content-Disposition",f'attachment; filename="{filename}"')
        self.send_header("Content-Length",str(len(v)))
        self.send_header("Cache-Control","no-store")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cross-Origin-Resource-Policy","same-origin")
        self.send_header("Content-Security-Policy","default-src 'none'; script-src 'unsafe-inline' 'self'; style-src 'unsafe-inline' 'self'; connect-src 'self'; img-src 'self' data:; font-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        if self.command!="HEAD":self.wfile.write(v)

    def do_HEAD(self):self.do_GET()

    def do_GET(self):
        if not self.valid():return self.respond(dict(ok=False,message="仅限本机访问。"),403)
        app=self.server.monitor
        try:
            url=urlsplit(self.path)
            q=dict(parse_qsl(url.query,max_num_fields=10))
            if url.path in ("/","/index.html"):
                return self.respond((app.root/"index.html").read_bytes(),mime="text/html; charset=utf-8")
            if url.path=="/health":
                return self.respond(dict(ok=True,pid=os.getpid(),service="splash-r2-monitor"))
            if url.path=="/favicon.ico":return self.respond(b"",204)
            if url.path=="/api/logs":return self.respond(dict(lines=app.archive.logs()))
            if url.path=="/api/export.csv":
                return self.respond(app.archive.export(q),mime="text/csv; charset=utf-8",filename="splash-usage.csv")
            if url.path=="/api/report.json":
                return self.respond(dict(app.snapshot(q),notes=NOTES,filters={k:q[k] for k in ("scope","start","end","model") if k in q}),
                    filename="splash-report.json")
            if url.path=="/api/status":
                return self.respond(dict(app.snapshot(q),csrf=app.token,notes=NOTES))
            return self.respond(dict(ok=False,message="未找到。"),404)
        except (ValueError,OverflowError):return self.respond(dict(ok=False,message="筛选值或时间范围不正确。"),400)
        except (ConnectionError,TimeoutError):pass
        except Exception:return self.respond(dict(ok=False,message="采集服务暂不可用。"),500)

    def do_POST(self):
        if not self.valid(True):return self.respond(dict(ok=False,message="验证已过期，请刷新页面。"),403)
        if self.path!="/api/action":return self.respond(dict(ok=False,message="未找到。"),404)
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=2048 or self.headers.get_content_type()!="application/json" or self.headers.get("Transfer-Encoding"):
                raise ValueError
            body=json.loads(self.rfile.read(n))
            if not isinstance(body,dict):raise ValueError
            return self.respond(self.server.monitor.control(body))
        except (TypeError,ValueError,RecursionError):return self.respond(dict(ok=False,message="操作参数无效。"),400)
        except (ConnectionError,TimeoutError):pass
        except Exception:return self.respond(dict(ok=False,message="操作未完成。"),500)

def main():
    os.umask(0o077)
    os.chdir(ROOT)
    with ThreadingHTTPServer((HOST,PORT),Handler) as server:
        server.monitor=Monitor(ROOT)
        server.monitor.collect()
        threading.Thread(target=server.monitor.loop,daemon=True).start()
        server.serve_forever(poll_interval=1)

if __name__=="__main__":
    main()
