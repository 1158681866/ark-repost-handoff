#!/usr/bin/env python3
"""STEP 0 live state check for 2026-12-11 08:05 advance run.
Draft box (both target drafts), archive entries for q57/o31 targets + q56/o30,
latest submit age. No writes, no submits."""
import json, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

print("== DRAFT BOX ==")
r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
d = r.json().get("data") or []
print("box_count:", len(d))
for it in d:
    print(" draft", it.get("id"), "| validate:", it.get("validate"), "| title:", (it.get("title") or "")[:45],
          "| cid:", (it.get("videos") or [{}])[0].get("cid") if it.get("videos") else None)

print("== ARCHIVES (targets) ==")
TARGETS = {"BV1iqCjzPECL": "q56 中世纪住宅与马厩",
           "BV131CjzfECZ": "o30 星耀15个新洞穴"}
newest = 0
seen = set()
for pn in (1, 2):
    r = s.get("https://member.bilibili.com/x/web/archives",
              params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
    for entry in (r.json().get("data") or {}).get("arc_audits") or []:
        a = entry.get("Archive") or {}
        aid, bvid = a.get("aid"), a.get("bvid")
        if bvid in seen:
            continue
        seen.add(bvid)
        ct = a.get("ctime") or 0
        if ct > newest:
            newest = ct
        if bvid in TARGETS or (a.get("title") or "").startswith("方舟生存飞升"):
            print(f" {bvid} aid={aid} state={a.get('state')} self={a.get('is_only_self')} "
                  f"ctime_cst={time.strftime('%m-%d %H:%M', time.localtime(ct))} "
                  f"pubdate_cst={time.strftime('%m-%d %H:%M', time.localtime(a.get('pubdate') or 0))} "
                  f"title={(a.get('title') or '')[:35]}")
print("latest_submit_age_s:", round(time.time() - newest, 1) if newest else None)
print("== DRAFT-BY-CID CHECK (q57/o31 must have NO archive) ==")
for cid in (44339430988, 44339235234):
    found = False
    for pn in (1, 2):
        r = s.get("https://member.bilibili.com/x/web/archives",
                  params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
        for entry in (r.json().get("data") or {}).get("arc_audits") or []:
            if cid in (entry.get("cid_list") or []):
                print(f" cid {cid} -> FOUND archive {(entry.get('Archive') or {}).get('bvid')}")
                found = True
    if not found:
        print(f" cid {cid} -> no archive (clean)")
