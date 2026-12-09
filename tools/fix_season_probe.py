#!/usr/bin/env python3
"""Read-only season baseline: locate season 5279352 + sectionId + epCount,
and check #9's current season membership via season/aid."""
import json
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/platform/upload-manager/ep", "Origin": "https://member.bilibili.com"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

SEASON_ID = 5279352
AID9 = 117693411891619

found = None
for pn in range(1, 6):
    r = s.get("https://member.bilibili.com/x2/creative/web/seasons",
              params={"pn": pn, "ps": 30, "order": "", "sort": "", "draft": 1, "source": 0}, timeout=30)
    j = r.json()
    data = j.get("data") or {}
    print(f"seasons page {pn}: code={j.get('code')} total={data.get('total')} n={len(data.get('seasons') or [])}")
    for item in data.get("seasons") or []:
        season = item.get("season") or {}
        if season.get("id") == SEASON_ID:
            found = item
            break
    if found or not (data.get("seasons") or []):
        break

if not found:
    print("SEASON 5279352 NOT FOUND in list")
else:
    season = found["season"]
    sections = (found.get("sections") or {}).get("sections") or []
    print("season title:", season.get("title"), "| ep_num:", season.get("ep_num"), "| state:", season.get("state"))
    for sec in sections:
        print("section:", sec.get("id"), "title:", sec.get("title"), "epCount:", sec.get("epCount"))
    pe = found.get("part_episodes") or []
    print("part_episodes returned:", len(pe))

r = s.get("https://member.bilibili.com/x2/creative/web/season/aid", params={"id": AID9}, timeout=30)
print("season/aid #9:", r.status_code, r.text[:500])
