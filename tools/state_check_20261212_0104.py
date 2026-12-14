#!/usr/bin/env python3
import json, time
from pathlib import Path
import requests
BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)
r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
d = r.json().get("data") or []
print("draft_box_count:", len(d))
for it in d:
    print(" draft", it.get("id"), "| validate:", it.get("validate"), "| title:", (it.get("title") or "")[:50])
seen=set(); rows=[]
for pn in (1,2):
    r = s.get("https://member.bilibili.com/x/web/archives", params={"pn":pn,"ps":50,"status":"all"}, timeout=30)
    for entry in (r.json().get("data") or {}).get("arc_audits") or []:
        a = entry.get("Archive") or {}
        if a.get("bvid") in seen: continue
        seen.add(a.get("bvid")); rows.append(a)
rows.sort(key=lambda a: a.get("ctime") or 0, reverse=True)
print("== newest 8 archives (ctime UTC) ==")
for a in rows[:8]:
    print(a.get("bvid"), "state", a.get("state"), "self", a.get("is_only_self"),
          time.strftime("%m-%d %H:%M", time.gmtime(a.get("ctime") or 0)),
          (a.get("title") or "")[:40])
priv=[a for a in rows if a.get("is_only_self")==1]
print("private_archives_in_first100:", [(a.get("bvid"),a.get("state"),(a.get("title") or "")[:30]) for a in priv])
