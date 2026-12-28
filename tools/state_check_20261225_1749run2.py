#!/usr/bin/env python3
import json, time
from pathlib import Path
import requests
BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0", "Referer": "https://member.bilibili.com/"})
out = {"ts_cst": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time()+8*3600))}
r = s.get("https://member.bilibili.com/x/web/archives", params={"pn": 1, "ps": 50, "coop": 1, "interactive": 1}, timeout=30)
j = r.json(); out["archives_code"] = j.get("code")
items = ((j.get("data") or {}).get("arc_audits") or [])
out["recent"] = []
for it in items[:25]:
    a = it.get("Archive") or it.get("archive") or it
    out["recent"].append({k: a.get(k) for k in ("bvid","aid","state","is_only_self","title","ptime","cover")})
r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
j = r.json(); out["draft_code"] = j.get("code")
data = j.get("data")
drafts = data if isinstance(data, list) else ((data or {}).get("drafts") or (data or {}).get("list") or [])
out["drafts"] = [{k: d.get(k) for k in ("id","title","validate")} for d in drafts] if isinstance(drafts, list) else str(type(drafts))
print(json.dumps(out, ensure_ascii=False, indent=1))
(BASE / "state_check_20261225_1749run2.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
