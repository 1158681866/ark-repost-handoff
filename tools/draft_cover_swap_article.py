#!/usr/bin/env python3
"""Swap a draft's cover via article-bucket upload + draft/update.
Usage: draft_cover_swap_article.py <draft_id> <cover_path>
Verifies stored cover URL, fetched md5 == local md5, title/tid/season unchanged.
"""
import hashlib, json, subprocess, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)
draft_id = int(sys.argv[1]); cover_path = Path(sys.argv[2])
local_md5 = hashlib.md5(cover_path.read_bytes()).hexdigest()
print("local cover md5:", local_md5, flush=True)

v = s.get("https://member.bilibili.com/x/vupre/web/draft/view", params={"id": draft_id}, timeout=30).json()
d = v.get("data") or {}
assert d, f"draft/view empty: {v}"
print("old cover:", d.get("cover"), "| title:", d.get("title"), "| tid:", d.get("tid"),
      "| season_id:", d.get("season_id"), flush=True)

r = s.post("https://api.bilibili.com/x/upload/web/image",
           files={"file": (cover_path.name, cover_path.read_bytes(), "image/jpeg")},
           data={"bucket": "article", "csrf": CSRF}, timeout=60)
j = r.json()
assert j.get("code") == 0, f"article upload failed: {j}"
url = (j.get("data") or {}).get("location") or (j.get("data") or {}).get("url")
assert url and "bfs/article" in url, f"unexpected cover url: {url}"
print("new cover url:", url, flush=True)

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
assert r.json().get("code") == 0, "draft/update failed"

time.sleep(3)
v2 = s.get("https://member.bilibili.com/x/vupre/web/draft/view", params={"id": draft_id}, timeout=30).json()
d2 = v2.get("data") or {}
print("VERIFY cover:", d2.get("cover"), "| title:", d2.get("title"), "| tid:", d2.get("tid"),
      "| season_id:", d2.get("season_id"), flush=True)
assert d2.get("cover") == url, "stored cover != uploaded url"
assert d2.get("title") == d.get("title") and d2.get("tid") == d.get("tid") \
    and d2.get("season_id") == d.get("season_id"), "fields changed"

out = subprocess.run(["curl", "-s", "-A", UA["User-Agent"], url],
                     capture_output=True, timeout=60)
fetched_md5 = hashlib.md5(out.stdout).hexdigest()
print("VERIFY fetched bytes:", len(out.stdout), "md5:", fetched_md5, flush=True)
assert fetched_md5 == local_md5, "fetched cover md5 mismatch"
print("OK draft", draft_id, "cover swapped", flush=True)
