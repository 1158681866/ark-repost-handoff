#!/usr/bin/env python3
import json, time
from pathlib import Path
import requests
BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0", "Referer": "https://member.bilibili.com/"})
out = {"ts_utc": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())}
r = s.get("https://member.bilibili.com/x/web/archives", params={"pn": 1, "ps": 20, "coop": 1, "interactive": 1}, timeout=30)
j = r.json(); out["archives_code"] = j.get("code")
items = ((j.get("data") or {}).get("arc_audits") or [])
out["recent"] = []
for it in items[:10]:
    a = it.get("Archive") or it.get("archive") or it
    out["recent"].append({k: a.get(k) for k in ("bvid","aid","state","is_only_self","title","ptime")})
r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
j = r.json(); out["draft_code"] = j.get("code")
data = j.get("data")
drafts = data if isinstance(data, list) else ((data or {}).get("drafts") or (data or {}).get("list") or [])
out["drafts"] = [{k: d.get(k) for k in ("id","title","validate")} for d in drafts] if isinstance(drafts, list) else str(type(drafts))
# spaced subtitle reads for stuck follow-up
bvid, aid, cid = "BV14KCdzZEAq", 117784277161985, 44446650221
reads = []
for n in range(1, 9):
    r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": aid, "cid": cid}, timeout=30)
    lans = [x.get("lan") for x in (((r.json().get("data") or {}).get("subtitle") or {}).get("subtitles") or [])]
    rv = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": bvid}, timeout=30)
    vj = rv.json(); vd = vj.get("data") or {}
    vlans = [x.get("lan") for x in (((vd.get("subtitle") or {}).get("list")) or [])]
    reads.append({"n": n, "ts_utc": time.strftime("%H:%M:%S", time.gmtime()), "player": lans, "view": vlans, "view_code": vj.get("code")})
    print(reads[-1], flush=True)
    if n < 8:
        time.sleep(15)
out["subtitle_reads_BV14KCdzZEAq"] = reads
out["zh_hits"] = sum(1 for x in reads if any(l and l.startswith("zh") and not l.startswith("ai") for l in x["player"]+x["view"]))
print(json.dumps(out, ensure_ascii=False, indent=1))
(BASE / "state_check_20261214_2234.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
