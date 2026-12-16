#!/usr/bin/env python3
"""Set a published archive to is_only_self=1 (take down) via mirrored edit payload.
Usage: set_private_archive.py <bvid>
LO ordered takedown of BV1V4C9ziEnb 2026-12-14 (stale pre-release title).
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
BVID = sys.argv[1]

def find_archive(bvid):
    for pn in range(1, 6):
        r = s.get("https://member.bilibili.com/x/web/archives",
                  params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
        j = r.json()
        if j.get("code") in (-412, -509) or r.status_code == 429:
            sys.exit(f"RISK archives list: {r.status_code} {j.get('code')}")
        audits = (j.get("data") or {}).get("arc_audits") or []
        for entry in audits:
            a = entry.get("Archive") or {}
            if a.get("bvid") == bvid:
                return a
        if len(audits) < 50:
            break
        time.sleep(2)
    return None

a = find_archive(BVID)
assert a, f"archive {BVID} not found"
AID = a["aid"]
print("found:", BVID, "aid", AID, "| title:", a.get("title"), "| state:", a.get("state"),
      "| is_only_self:", a.get("is_only_self"), flush=True)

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

payload = {"aid": AID, "bvid": BVID, "title": a.get("title"), "tid": a.get("tid"),
           "desc": a.get("desc"), "tag": a.get("tag"), "cover": a.get("cover"),
           "copyright": a.get("copyright"), "no_reprint": a.get("no_reprint"),
           "source": a.get("source"), "is_only_self": 1,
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
print("VERIFY is_only_self:", a2.get("is_only_self"), "| state:", a2.get("state"), flush=True)
assert a2.get("is_only_self") == 1, "did not go private"

anon = requests.Session(); anon.headers.update({"User-Agent": UA["User-Agent"]})
j = anon.get("https://api.bilibili.com/x/web-interface/view",
             params={"bvid": BVID}, timeout=30).json()
print("VERIFY anon view code:", j.get("code"), j.get("message"), flush=True)
print("OK", BVID, "private", flush=True)
