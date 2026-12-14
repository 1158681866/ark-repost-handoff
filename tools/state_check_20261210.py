#!/usr/bin/env python3
"""STEP 0 live state check for 2026-12-10 08:05 advance run.
Prints: draft box (id/title/validate/cid), archive entries for targets,
q51 BV1ZxCvzWEpB live state via archive list + logged-in view + season,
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
    print(" draft", it.get("id"), "| validate:", it.get("validate"), "| title:", (it.get("title") or "")[:40],
          "| cid:", (it.get("videos") or [{}])[0].get("cid") if it.get("videos") else None,
          "| cover:", str(it.get("cover") or "")[:60])

print("== ARCHIVES (pn1-2, targets + q51) ==")
TARGETS = {"BV1ZxCvzWEpB": "q51 精灵塔",
           "BV152CazVEo1": "q50 精灵传送信标凉亭",
           "BV1JFCezWEHW": "q52 现代基地",
           "BV1LRCizWEWH": "o27 创世纪50个建家点",
           "BV1LUCezSE4M": "o26 Bjarnheim 25个基地点位"}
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
                  f"title={(a.get('title') or '')[:30]}")
print("latest_submit_age_s:", round(time.time() - newest, 1) if newest else None)

print("== q51 LOGGED-IN VIEW ==")
r = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": "BV1ZxCvzWEpB"}, timeout=30)
j = r.json()
print("code:", j.get("code"), "msg:", j.get("message"))
dd = j.get("data") or {}
print("title:", dd.get("title"), "| pubdate_cst:",
      time.strftime("%Y-%m-%d %H:%M", time.localtime(dd.get("pubdate") or 0)) if dd.get("pubdate") else None,
      "| owner_mid:", (dd.get("owner") or {}).get("mid"))
print("subtitle list:", [(x.get("lan"), x.get("lan_doc")) for x in (dd.get("subtitle") or {}).get("list") or []])
r = s.get("https://member.bilibili.com/x2/creative/web/season/aid", params={"id": 117754178832178}, timeout=30)
print("q51 season:", (r.json().get("data") or {}).get("id"))

print("== q51 PLAYER/V2 (session) ==")
r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": 117754178832178, "cid": 44295982458}, timeout=30)
j = r.json()
print("tracks:", [x.get("lan") for x in (((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or [])])
