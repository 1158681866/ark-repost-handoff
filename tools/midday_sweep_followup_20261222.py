#!/usr/bin/env python3
import json, time
from pathlib import Path
import requests
BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
                  "Referer": "https://member.bilibili.com/"})
items = ["BV1qzmozfE6z"]
recs = json.loads((Path.home()/"workspace/goals/ark-build-tutorial-repost-backlog/hidden_files/midday_subtitle_sweep_20261222.json").read_text())
by = {r["bvid"]: r for r in recs}
out = {b: {"title": by[b]["title"], "reads": [], "view_subs": []} for b in items}
for i in range(6):
    if i: time.sleep(20)
    for b in items:
        r = by[b]
        j = {}
        for attempt in range(3):
            resp = s.get("https://api.bilibili.com/x/player/v2", params={"aid": r["aid"], "cid": r["cid"]}, timeout=30)
            try:
                j = resp.json(); break
            except Exception:
                print("non-json player read", resp.status_code, resp.text[:80], flush=True); time.sleep(10)
        subs = ((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or []
        out[b]["reads"].append([x.get("lan") for x in subs])
        time.sleep(0.3)
    print("round", i+1, [(b, out[b]["reads"][-1]) for b in items], flush=True)
for b in items:
    j = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": b}, timeout=30).json()
    subs = (((j.get("data") or {}).get("subtitle") or {}).get("list")) or []
    out[b]["view_subs"] = [[x.get("lan"), x.get("type")] for x in subs]
    zh = sum(1 for rd in out[b]["reads"] if any(l in ("zh","zh-Hans") for l in rd))
    print("RESULT", b, out[b]["title"], f"followup_zh {zh}/6", out[b]["reads"], "view", out[b]["view_subs"], flush=True)
(Path.home()/"workspace/goals/ark-build-tutorial-repost-backlog/hidden_files/midday_sweep_followup_20261222.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
# New-public check: any archive newer than sweep's newest, or private in flight
j = s.get("https://member.bilibili.com/x/web/archives", params={"pn":1,"ps":10,"coop":1,"interactive":1}, timeout=30).json()
for it in ((j.get("data") or {}).get("arc_audits") or []):
    a = it.get("Archive") or it
    print("LATEST", a.get("bvid"), a.get("state"), a.get("is_only_self"),
          time.strftime("%m-%d %H:%M", time.gmtime((a.get("ptime") or a.get("ctime") or 0)+8*3600)),
          a.get("title"), "in_sweep" if a.get("bvid") in by else "NOT_IN_SWEEP", flush=True)
