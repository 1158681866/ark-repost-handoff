#!/usr/bin/env python3
"""Late-morning prep state check 2026-12-11 10:56. Read-only: draft box + archive list."""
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
    print(" draft", it.get("id"), "| validate:", it.get("validate"), "| title:", (it.get("title") or "")[:50])
print("== ARCHIVES (recent 方舟生存飞升) ==")
seen=set()
for pn in (1,2):
    r = s.get("https://member.bilibili.com/x/web/archives", params={"pn":pn,"ps":50,"status":"all"}, timeout=30)
    for entry in (r.json().get("data") or {}).get("arc_audits") or []:
        a = entry.get("Archive") or {}
        bvid=a.get("bvid")
        if bvid in seen: continue
        seen.add(bvid)
        if (a.get("title") or "").startswith("方舟生存飞升"):
            print(f" {bvid} state={a.get('state')} self={a.get('is_only_self')} ctime={time.strftime('%m-%d %H:%M', time.localtime(a.get('ctime') or 0))} pubdate={time.strftime('%m-%d %H:%M', time.localtime(a.get('pubdate') or 0))} title={(a.get('title') or '')[:40]}")
