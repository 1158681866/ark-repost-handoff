#!/usr/bin/env python3
import json, time
from pathlib import Path
import requests
BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

# draft box
r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
drafts = r.json().get("data") or []
print("DRAFTS", len(drafts))
for d in drafts:
    print(" draft", d.get("id"), d.get("title"), "validate=", d.get("validate"))

# archives page1
r = s.get("https://member.bilibili.com/x/web/archives", params={"pn":1,"ps":50,"status":"all"}, timeout=30)
j = r.json()
print("ARCHIVES code", j.get("code"))
for entry in (j.get("data") or {}).get("arc_audits") or []:
    a = entry.get("Archive") or {}
    # only recent / non-public or first 12
    print(" arc", a.get("bvid"), "aid", a.get("aid"), "state", a.get("state"), a.get("state_desc"),
          "only_self", a.get("is_only_self"), "ctime", a.get("ctime"), a.get("title"))
