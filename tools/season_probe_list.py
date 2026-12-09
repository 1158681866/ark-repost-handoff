#!/usr/bin/env python3
"""Read-only: list all seasons (id, title, sections) on the account."""
import json
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/platform/upload-manager/ep", "Origin": "https://member.bilibili.com"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

for pn in range(1, 6):
    r = s.get("https://member.bilibili.com/x2/creative/web/seasons",
              params={"pn": pn, "ps": 30, "order": "", "sort": "", "draft": 1, "source": 0}, timeout=30)
    j = r.json()
    data = j.get("data") or {}
    items = data.get("seasons") or []
    print(f"page {pn}: code={j.get('code')} total={data.get('total')} n={len(items)}")
    for item in items:
        season = item.get("season") or {}
        secs = (item.get("sections") or {}).get("sections") or []
        sec_desc = ", ".join(f"section {sec.get('id')} '{sec.get('title')}' epCount={sec.get('epCount')}" for sec in secs)
        print(f"  season {season.get('id')} | title={season.get('title')} | state={season.get('state')} | {sec_desc}")
    if not items:
        break
