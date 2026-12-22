"""Offline R1 evidence replay and API contract tests. No live model reads or controls."""
import os,sys,time
from pathlib import Path
os.environ["TZ"]="Asia/Shanghai"
time.tzset()
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'runtime'))
from monitor import *
import tempfile
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parent/'fixtures'
class Verify(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(prefix="mon-check-")
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.m=Monitor(self.root)
        self.addCleanup(self.m.archive.db.close)
        self.a=self.m.archive
        self.f=self.root/"engine.log"
        self.start='R2START {"time":1797877780.091328,"pid":60395,"limit":1}\n'
        self.now=1797877857.123
        frozen=patch('time.time',return_value=self.now)
        frozen.start()
        self.addCleanup(frozen.stop)
        self.s=json.loads((R/'chinese.status').read_text())
        self.log=(R/'run3.log').read_text()
        self.m.experts=10240

    def test_actual_counts(self):
        self.f.write_text(self.start+self.log)
        self.a.ingest()
        self.a.ingest()
        d=self.a.summary({})
        self.assertEqual((d["input"],d["output"],d["cached"],d["requests"]),(646975,1877,446016,9))
        self.assertAlmostEqual(d["cache_rate"]/100,self.s["cache"]["token_hit_rate"],6)
        self.assertAlmostEqual(d["request_hit_rate"]/100,self.s["cache"]["hit_rate"],6)
        self.assertEqual(d["heat"],[dict(date="2026-12-22",hour=2,tokens=648852,requests=9)])
        self.assertEqual(self.a.summary(dict(start="2026-12-22",end="2026-12-22",model=MODEL))["requests"],9)
        self.assertEqual(self.a.summary(dict(end="2026-12-21"))["requests"],0)
        self.assertEqual(self.a.summary(dict(model="other"))["requests"],0)
        self.assertIsNone(d["reasoning"])
        self.assertIsNone(d["duration_ms"])
        a=Archive(self.root)
        a.ingest()
        self.assertEqual(len(a.logs()),len(self.a.logs()))
        self.assertEqual(a.summary({}),d)
        a.db.close()

    def test_replay_fragments_out_of_order(self):
        row=next(j for j in map(json.loads,(R/'results.jsonl').read_text().splitlines()) if j["label"]=="restored-128000")
        m=dict(id=1,reasoning=row["usage"]["completion_tokens_details"]["reasoning_tokens"],total_ms=row["total"]*1000,
            first_text_ms=row['text']*1000,source="disk",queue_ms=1.5,tools=False,history=True,secret='NEVER_STORE',
            drafted=self.s['metrics']['drafted_tokens'],accepted=self.s['metrics']['accepted_draft_tokens'])
        log=self.start+self.log.replace("02:29:47 Done · request 1", "R2METRIC "+json.dumps(m)+"\n02:29:47 Done · request 1")
        body=log.encode()
        self.f.write_bytes(body[:len(body)//2])
        self.a.ingest()
        with self.f.open("ab") as f:f.write(body[len(body)//2:])
        self.a.ingest()
        res=self.a.summary({})
        self.assertEqual(res['requests'],9)
        one=res['recent'][-1]
        self.assertEqual(one["cache_type"],"跨重启")
        self.assertEqual(one["content"],one["output"]-m["reasoning"])
        self.assertEqual(one["queue_ms"],1.5)
        self.assertEqual(res["reasoning_samples"],1)
        self.assertNotIn("NEVER_STORE",str(res))
        self.assertNotIn("NEVER_STORE",self.a.export({}).decode())
        self.assertNotIn("NEVER_STORE",str(self.a.logs()))
        self.a.reset()
        self.a.ingest()
        self.assertEqual(self.a.summary({})["requests"],0)

    def test_sessions_rotation_retention(self):
        self.f.write_text(self.start+self.log)
        self.a.ingest()
        self.f.unlink()
        self.f.write_text(self.start.replace("60395","60400")+self.log)
        self.a.ingest()
        self.assertEqual(self.a.summary({})["requests"],9)
        self.assertEqual(self.a.summary({"scope":"all"})["requests"],18)
        with patch('time.time',return_value=self.now+86400*401):
            self.a.ingest()
            self.assertEqual(self.a.summary({"scope":"all"})["requests"],0)

    def test_mixed_records_preserve_real_alerts(self):
        one='R2METRIC '+json.dumps(dict(id=1,reasoning=4,tools=False,source='disk'))
        two='R2METRIC '+json.dumps(dict(id=2,reasoning=7,tools=False,source='memory'))
        self.f.write_text(self.start+self.log+one+two+"\nR2METRIC {broken}\n")
        self.a.ingest()
        records=self.a.summary({})
        self.assertEqual(records["requests"],9)
        self.assertEqual(records["reasoning_samples"],2)
        self.assertEqual(records["reasoning"],11)
        self.assertEqual(self.a.cur["errors"],1)
        self.assertEqual(records["recent"][-1]["cache_type"],"跨重启")
        self.assertEqual(records["recent"][-2]["cache_type"],"内存")
        self.a.ingest()
        self.assertEqual(self.a.cur["errors"],1)

    def test_v1_repair_once_on_matching_log(self):
        self.f.write_text(self.start+self.log)
        self.a.ingest()
        before=self.a.summary({})
        with self.f.open("a") as stream:
            for n in (3,5):
                stream.write('R2METRIC '+json.dumps(dict(id=n,reasoning=9,tools=False,source=None)))
            stream.write("\nR2METRIC {broken}\n")
        # Recreate an old log cursor after it counted both lines as malformed.
        with self.a.db:
            self.a.cur.update(offset=self.f.stat().st_size,errors=2,parser=1)
            self.a.save()
        self.a.ingest()
        self.assertEqual((self.a.cur['errors'],self.a.cur['repaired']),(1,1))
        after=self.a.summary({})
        for k in ("requests","input","output","cached","total"):
            self.assertEqual(before[k],after[k])
        self.assertEqual(after["reasoning_samples"],2)
        self.assertEqual(after["reasoning"],18)
        self.a.ingest()
        self.assertEqual((self.a.cur['errors'],self.a.cur['repaired']),(1,1))

    def test_native(self):
        b=json.loads((R/'chinese.before.status').read_text())
        before=rates(self.s,b)
        self.assertEqual(before[0],before[2]);self.assertEqual(before[0],before[3])
        self.assertAlmostEqual(before[1],5434.8,places=1)
        self.f.write_text(self.start+self.log)
        with patch("monitor.read_status",return_value=self.s):
            self.m.collect()
            dd=self.m.snapshot({})
            self.assertEqual(dd['experts'],10240)
            self.assertEqual(dd['activations'],'bf16')
            self.assertTrue(dd['dflash'])
            self.assertIsNotNone(dd['memory_total'])
            self.assertEqual(dd["metal"],self.s["memory_actual"]["current_bytes"])
            self.assertEqual(dd['weights'],'original')
            self.assertEqual(dd['limit'],1)
            self.assertIsNone(dd['speedup'])

    def test_confirmation_scope(self):
        self.f.write_text(self.start+self.log)
        self.a.ingest()
        ch=self.m.control(dict(action='clear_cache'))
        self.assertFalse(ch["ok"])
        self.assertFalse(self.m.control(dict(action='reset_stats',confirmed=True,confirm=ch['confirm']))["ok"])
        self.assertEqual(self.a.summary({})["requests"],9)
        self.assertFalse(self.m.control(dict(action='concurrency',limit=8))['ok'])
        ch=self.m.control(dict(action="reset_stats"))
        self.assertTrue(self.m.control(dict(action="reset_stats",confirmed=True,confirm=ch["confirm"]))['ok'])
        self.assertFalse(self.m.control(dict(action="reset_stats",confirmed=True,confirm=ch["confirm"]))['ok'])
        self.assertEqual(self.a.summary({})["requests"],0)

    def test_http(self):
        with ThreadingHTTPServer((HOST,0),Handler) as srv:
            self.f.write_text(self.start+self.log)
            self.a.ingest()
            srv.monitor=self.m
            threading.Thread(target=srv.serve_forever,daemon=True).start()
            def req(url,payload=None,headers=None):
                c=http.client.HTTPConnection(HOST,srv.server_port,timeout=3)
                try:
                    c.request("POST" if payload else "GET",url,json.dumps(payload) if payload else None,headers or {})
                    r=c.getresponse();return r.status,r.read()
                finally:c.close()
            try:
                self.assertEqual(req("/health")[0],200)
                self.assertEqual(req("/health",headers={"Host":"invalid"})[0],403)
                self.assertEqual(req("/api/status?start=2027-01-01&end=2025-01-01")[0],400)
                x=json.loads(req('/api/status')[1]);self.assertEqual(x['requests'],9)
                self.assertEqual(req('/api/export.csv')[1].decode("utf-8-sig").count("\n"),10)
                self.assertNotIn(self.m.token.encode(),req('/api/report.json')[1])
                h={"Content-Type":"application/json","Origin":f"http://{HOST}:{srv.server_port}"}
                self.assertEqual(req('/api/action',dict(action="reset_stats"),h)[0],403)
                h["X-CSRF"]=x["csrf"]
                self.assertIn("confirm",json.loads(req('/api/action',dict(action="reset_stats"),h)[1]))
                h["Origin"]="https://untrusted.invalid"
                self.assertEqual(req('/api/action',dict(action="reset_stats"),h)[0],403)
            finally:srv.shutdown()
if __name__=="__main__":unittest.main(verbosity=2)
