"""Offline cross-check of R3's public files. Does not touch a running service."""
import hashlib
import json
import math
from pathlib import Path
import statistics
import zipfile

ROOT = Path(__file__).resolve().parents[1]
reports = ROOT / "reports"
def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf8"))

def require(ok, label):
    if not ok:
        raise ValueError(label)

for item in (reports / "SHA256SUMS.txt").read_text().splitlines():
    expected, name = item.split("  ")
    require(hashlib.sha256((reports / name).read_bytes()).hexdigest() == expected, name)
with zipfile.ZipFile(reports / "Evidence.zip") as archive:
    require(archive.testzip() is None, "zip CRC")
    entries = archive.read("SHA256SUMS.txt").decode().splitlines()
    require(len(entries) == len(archive.namelist()) - 1, "inventory")
    for item in entries:
        expected, name = item.split("  ", 1)
        require(hashlib.sha256(archive.read(name)).hexdigest() == expected, name)
        if name.startswith("06 ") and name.endswith(".png"):
            require(archive.read(name) == (ROOT / "screens" / (Path(name).name[:2]+".png")).read_bytes(), name)

base, layer = read("configs/opencode.json"), read("configs/layer.json")
require(all(x not in base for x in ("mcp", "permissions")), "private settings")
target = base["model"].split("/")[1]
require(layer["model"] == base["model"]+"#xhigh", "desktop model")
require(base["agents"]["compaction"] == layer["agents"]["compaction"] == {"model":"omlx-summary/"+target}, "summary route")
for provider, enabled in (("omlx-local",True),("omlx-summary",False)):
    record = base["providers"][provider]
    require(record["settings"] == {"baseURL":"http://127.0.0.1:18193/v1"}, "loopback")
    model = record["models"][target]
    require(model["limit"] == {"context":205824,"input":189440,"output":16384},"budgets")
    body = model["body"]
    require(body["chat_template_kwargs"]["enable_thinking"] is enabled, "thinking")
    require(body["chat_template_kwargs"]["preserve_thinking"],"history")

sheets = {r["name"]:r["rows"] for r in read("report/sheets.json")}
daily = [v for v in sheets["引擎请求"] if v[1]=="S09"]
samples = sheets["一小时采样"]
require(len(daily)==47 and len(samples)==721, "coverage")
require(sum(r[17] for r in daily)==195145 and sum(r[18] for r in daily)==60118,"drafts")
require(round(statistics.median(r[12] for r in daily),2)==97.32,"median")
require(round(max(r[7] for r in samples),2)==48.81,"Metal peak")
require(max(r[10] for r in samples)==samples[0][10], "swap peak")
groups = {r[0]:r for r in sheets["并发全组"]}
for key,result in (("all-short8",985.22),("all-medium8",838.61)):
    row = groups[key]
    require(row[9]==8 and math.isclose(row[6]/row[5],result,abs_tol=.005),key)
print("Verified five artifacts, evidence checksums, screenshots, settings and headline numbers.")
