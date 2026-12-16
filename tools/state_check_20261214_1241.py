#!/usr/bin/env python3
import json, time
from pathlib import Path
import requests
BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent":"Mozilla/5.0","Referer":"https://member.bilibili.com/"})
r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
print("draft_list code", r.json().get("code"))
for d in r.json().get("data") or []:
    print("DRAFT", d.get("id"), d.get("validate"), d.get("cid"), d.get("title"))
r = s.get("https://member.bilibili.com/x/web/archives", params={"pn":1,"ps":20,"status":"all"}, timeout=30)
print("archives code", r.json().get("code"))
for e in (r.json().get("data") or {}).get("arc_audits") or []:
    a = e.get("Archive") or {}
    print("ARC", a.get("bvid"), "state", a.get("state"), "only_self", a.get("is_only_self"),
          "ctime", time.strftime("%m-%d %H:%M", time.localtime(a.get("ctime") or 0)), a.get("title"))
