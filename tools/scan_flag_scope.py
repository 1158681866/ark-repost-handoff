#!/usr/bin/env python3
import json, time, datetime
from pathlib import Path
import requests
BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)
entries = []
for pn in range(1, 15):
    r = s.get("https://member.bilibili.com/x/web/archives", params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
    j = r.json(); assert j.get("code") == 0, j
    audits = (j.get("data") or {}).get("arc_audits") or []
    entries += audits
    if len(audits) < 50: break
    time.sleep(1.5)
print("total archives:", len(entries))
flagged = []
for e in entries:
    a = e.get("Archive") or {}
    pd = e.get("problem_detail")
    if a.get("limit_state") or (a.get("state_desc") and "流量" in str(a.get("state_desc"))) or pd:
        flagged.append({
            "bvid": a.get("bvid"), "title": a.get("title"), "state": a.get("state"),
            "state_desc": a.get("state_desc"), "limit_state": a.get("limit_state"),
            "reject_reason": a.get("reject_reason"), "ptime": a.get("ptime"),
            "ptime_str": datetime.datetime.fromtimestamp(a["ptime"]).strftime("%Y-%m-%d %H:%M:%S") if a.get("ptime") else None,
            "problem": [{"reject_reason": p.get("reject_reason"), "violation_position": p.get("violation_position"),
                         "reject_reason_id": p.get("reject_reason_id")} for p in (pd or [])],
            "desc": a.get("desc")})
print("FLAGGED count:", len(flagged))
for f in flagged:
    print(json.dumps(f, ensure_ascii=False))
# template stats
qq = sum(1 for e in entries if "427329537" in ((e.get("Archive") or {}).get("desc") or ""))
youtu = sum(1 for e in entries if "youtu" in ((e.get("Archive") or {}).get("desc") or ""))
print(f"desc QQ群号: {qq}/{len(entries)}  desc youtu link: {youtu}/{len(entries)}")
# -50 private one
for e in entries:
    a = e.get("Archive") or {}
    if a.get("state") == -50:
        print("private -50:", a.get("bvid"), a.get("title"))
json.dump({"total": len(entries), "flagged": flagged, "qq": qq, "youtu": youtu},
          open(BASE / "scan_flag_scope.json", "w"), ensure_ascii=False, indent=1)
