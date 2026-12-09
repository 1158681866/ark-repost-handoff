#!/usr/bin/env python3
"""Swap a draft's cover to a redrawn local image.
Usage: bili_cover_swap.py <draft_id> <cover_path> [existing_hdslb_url]
Uploads the image via the dynamic draw endpoint (plain cookies work),
then draft/update with the draft's own current fields, cover replaced.
"""
import json, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

draft_id = int(sys.argv[1]); cover_path = Path(sys.argv[2])
url = sys.argv[3] if len(sys.argv) > 3 else None

if not url:
    r = s.post("https://api.bilibili.com/x/dynamic/feed/draw/upload_bfs",
               files={"file_up": (cover_path.name, cover_path.read_bytes(), "image/jpeg")},
               data={"biz": "draw", "category": "daily", "csrf": CSRF}, timeout=60)
    j = r.json(); assert j.get("code") == 0, f"draw upload failed: {j}"
    url = j["data"]["image_url"]
print("cover url:", url, flush=True)

v = s.get("https://member.bilibili.com/x/vupre/web/draft/view", params={"id": draft_id}, timeout=30).json()
d = v.get("data") or {}
assert d, f"draft/view empty: {v}"
print("view keys:", sorted(d.keys()), flush=True)
print("old cover:", d.get("cover"), flush=True)

FIELDS = ["title", "copyright", "source", "tid", "tag", "desc", "dynamic", "recreate",
          "videos", "act_reserve_create", "act_reserve_create_title", "no_disturbance",
          "is_only_self", "space_hidden", "watermark", "subtitle", "no_reprint",
          "ai_cover", "is_ab_cover", "ab_cover_info", "topic_name", "topic_from", "season_id"]
payload = {k: d[k] for k in FIELDS if k in d}
payload["id"] = draft_id
payload["cover"] = url
payload["cover43"] = url
r = s.post("https://member.bilibili.com/x/vupre/web/draft/update",
           params={"t": int(time.time() * 1000), "csrf": CSRF}, json=payload, timeout=60)
print("draft/update ->", r.status_code, r.text[:300], flush=True)

v2 = s.get("https://member.bilibili.com/x/vupre/web/draft/view", params={"id": draft_id}, timeout=30).json()
d2 = v2.get("data") or {}
print("VERIFY draft", draft_id, "| cover:", d2.get("cover"), "| tid:", d2.get("tid"),
      "| season_id:", d2.get("season_id"), "| title:", d2.get("title"), flush=True)
