#!/usr/bin/env python3
"""Swap a PUBLISHED archive's cover to a local image.
Usage: cover_swap_archive.py <bvid> <cover_path>
Uploads via article bucket (proven durable route), then x/vu/web/edit with
fully mirrored payload (only cover changed), then verifies cover + fields.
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

BVID, COVER = sys.argv[1], Path(sys.argv[2])


def risk(resp):
    if resp.status_code == 429:
        return "HTTP 429"
    try:
        j = resp.json()
    except Exception:
        return None
    if j.get("code") in (-412, -509):
        return f"code {j.get('code')}: {j.get('message')}"
    return None


def find_archive(bvid):
    for pn in range(1, 6):
        r = s.get("https://member.bilibili.com/x/web/archives",
                  params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
        sig = risk(r)
        if sig:
            sys.exit(f"RISK archives list: {sig}")
        audits = (r.json().get("data") or {}).get("arc_audits") or []
        for entry in audits:
            a = entry.get("Archive") or {}
            if a.get("bvid") == bvid:
                return a
        if len(audits) < 50:
            break
        time.sleep(2)
    return None


a = find_archive(BVID)
assert a, f"archive {BVID} not found in member list"
AID = a["aid"]
print("found:", BVID, "aid", AID, "| title:", a.get("title"), "| state:", a.get("state"),
      "| is_only_self:", a.get("is_only_self"), flush=True)
print("old cover:", a.get("cover"), flush=True)

view = s.get("https://member.bilibili.com/x/vupre/web/archive/view",
             params={"aid": AID}, timeout=30).json().get("data") or {}
vids = view.get("videos") or []
assert vids, "archive/view no videos"
v0 = vids[0]

season_id = None
j = s.get("https://member.bilibili.com/x2/creative/web/season/aid",
          params={"id": AID}, timeout=30).json()
d = j.get("data") or {}
if isinstance(d, dict):
    season_id = d.get("id")
print("season_id:", season_id, flush=True)

r = s.post("https://api.bilibili.com/x/upload/web/image",
           files={"file": (COVER.name, COVER.read_bytes(), "image/jpeg")},
           data={"bucket": "article", "csrf": CSRF}, timeout=60)
j = r.json()
assert j.get("code") == 0, f"article upload failed: {j}"
url = (j.get("data") or {}).get("location") or (j.get("data") or {}).get("url")
assert url and "bfs/article" in url, f"unexpected cover url: {url}"
print("new cover url:", url, flush=True)

payload = {"aid": AID, "bvid": BVID, "title": a.get("title"), "tid": a.get("tid"),
           "desc": a.get("desc"), "tag": a.get("tag"), "cover": url,
           "copyright": a.get("copyright"), "no_reprint": a.get("no_reprint"),
           "source": a.get("source"), "is_only_self": a.get("is_only_self") or 0,
           "season_id": season_id or 0,
           "subtitle": {"open": 0},
           "videos": [{"title": a.get("title"), "desc": "",
                       "filename": v0.get("filename"), "cid": v0.get("cid")}]}
r = s.post("https://member.bilibili.com/x/vu/web/edit",
           params={"csrf": CSRF}, json=payload, timeout=60)
print("edit ->", r.status_code, r.text[:300], flush=True)
assert r.json().get("code") == 0, "edit failed"

time.sleep(5)
a2 = find_archive(BVID)
print("VERIFY cover:", a2.get("cover"), flush=True)
print("VERIFY title/tid/is_only_self:", a2.get("title"), a2.get("tid"), a2.get("is_only_self"), flush=True)
assert url.rsplit("/", 1)[-1] in (a2.get("cover") or ""), "cover did not stick"
assert a2.get("title") == a.get("title") and a2.get("tid") == a.get("tid")
j = s.get("https://member.bilibili.com/x2/creative/web/season/aid",
          params={"id": AID}, timeout=30).json()
d2 = j.get("data") or {}
print("VERIFY season_id:", d2.get("id") if isinstance(d2, dict) else None, flush=True)
print("OK", BVID, "cover swapped", flush=True)
