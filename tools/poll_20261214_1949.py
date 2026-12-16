#!/usr/bin/env python3
import json, time
from pathlib import Path
import requests
BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0", "Referer": "https://member.bilibili.com/"})
OUT = BASE / "poll_20261214_1949.json"
rec = {"steps": []}
for i in range(10):
    r = s.get("https://member.bilibili.com/x/web/archives", params={"pn": 1, "ps": 5, "coop": 1, "interactive": 1}, timeout=30)
    items = ((r.json().get("data") or {}).get("arc_audits") or [])
    states = {}
    for it in items:
        a = it.get("Archive") or it
        if a.get("bvid") in ("BV1SJCRzFErr", "BV14KCdzZEAq"):
            states[a["bvid"]] = {"state": a.get("state"), "is_only_self": a.get("is_only_self")}
    r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": 117784277161985, "cid": 44446650221}, timeout=30)
    lans = [x.get("lan") for x in (((r.json().get("data") or {}).get("subtitle") or {}).get("subtitles") or [])]
    rv = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": "BV14KCdzZEAq"}, timeout=30)
    vlans = [x.get("lan") for x in ((((rv.json().get("data") or {}).get("subtitle") or {}).get("list")) or [])]
    e = {"n": i+1, "ts_utc": time.strftime("%H:%M:%S", time.gmtime()), "states": states, "player": lans, "view": vlans}
    rec["steps"].append(e); OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    print(json.dumps(e, ensure_ascii=False), flush=True)
    if states.get("BV1SJCRzFErr", {}).get("state") == -50 or "zh" in lans + vlans:
        break
    if i < 9:
        time.sleep(30)
print("DONE", flush=True)
