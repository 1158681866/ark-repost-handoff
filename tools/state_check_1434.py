#!/usr/bin/env python3
"""STEP 0 live state check for 2026-12-11 14:34 advance run. Read-only."""
import json, time
from pathlib import Path
import requests
BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)
print("== DRAFT BOX ==")
r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
d = r.json().get("data") or []
print("box_count:", len(d))
for it in d:
    print(" draft", it.get("id"), "| validate:", it.get("validate"), "| title:", (it.get("title") or "")[:50],
          "| cid:", (it.get("videos") or [{}])[0].get("cid") if it.get("videos") else None)
print("== ARCHIVES (recent / targets) ==")
TARGETS = {"BV1qaCxzbEbn": "q59 简易树屋", "BV1eBCxzsEV2": "o33 星耀15个新鼠洞",
           "BV14KCWzBEMD": "CANCELLED Dragontopia Launch Trailer"}
for pn in (1, 2):
    r = s.get("https://member.bilibili.com/x/web/archives",
              params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
    for entry in (r.json().get("data") or {}).get("arc_audits") or []:
        a = entry.get("Archive") or {}
        bvid = a.get("bvid")
        if bvid in TARGETS or (a.get("title") or "").startswith("方舟生存飞升"):
            print(f" {bvid} aid={a.get('aid')} state={a.get('state')} self={a.get('is_only_self')} "
                  f"ctime={time.strftime('%m-%d %H:%M', time.localtime(a.get('ctime') or 0))} "
                  f"pubdate={time.strftime('%m-%d %H:%M', time.localtime(a.get('pubdate') or 0))} "
                  f"title={(a.get('title') or '')[:40]}")
print("== WORK DIRS modified <3h ==")
now = time.time()
for p in sorted(Path("../work").iterdir()):
    try:
        m = max((f.stat().st_mtime for f in p.rglob("*") if f.is_file()), default=p.stat().st_mtime)
    except Exception:
        continue
    age_h = (now - m) / 3600
    if age_h < 3:
        print(f" {p.name} age={age_h:.2f}h")
