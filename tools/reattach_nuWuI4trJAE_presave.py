#!/usr/bin/env python3
"""Backup route: upload SRT (bucket=subtitle) -> dm/subtitle/draft/preSave
for BV17jycz4EMF, then spaced player/view verification."""
import json, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
SRT = BASE.parent / "work" / "nuWuI4trJAE" / "full_bilingual_bili.srt"
AID, BVID, CID = 117772231184767, "BV17jycz4EMF", 44386485833
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"})

def read_tracks(tag):
    out = {}
    r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": AID, "cid": CID}, timeout=30).json()
    subs = ((r.get("data") or {}).get("subtitle") or {}).get("subtitles") or []
    out["player"] = [(x.get("lan"), x.get("type")) for x in subs]
    r = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": BVID}, timeout=30).json()
    sub = ((r.get("data") or {}).get("subtitle") or {}).get("list") or []
    out["view"] = [(x.get("lan"), x.get("type")) for x in sub]
    print(time.strftime("%H:%M:%S"), tag, out, flush=True)
    return any(str(l).startswith("zh") and t == 0 for v in out.values() for l, t in v)

def main():
    if read_tracks("before"):
        print("ALREADY PRESENT"); return
    for attempt in range(1, 3):
        ts = int(time.time() * 1000)
        with open(SRT, "rb") as f:
            files = {"file": ("subtitle.srt", f, "application/x-subrip")}
            data = {"bucket": "subtitle", "csrf": CSRF, "content_type": "application/x-subrip"}
            r = s.post(f"https://api.bilibili.com/x/upload/web/image?t={ts}&csrf={CSRF}",
                       data=data, files=files, timeout=90)
        print("upload http", r.status_code, r.text[:300], flush=True)
        location = (r.json().get("data") or {}).get("location")
        if not location:
            print("no location, abort"); return
        time.sleep(2)
        files_json = json.dumps([{"url": location, "lan": "zh", "subtitle_id": 0}], ensure_ascii=False)
        form = {"oid": str(CID), "type": "1", "files": files_json, "aid": str(AID), "csrf": CSRF}
        ts = int(time.time() * 1000)
        r2 = s.post(f"https://api.bilibili.com/x/v2/dm/subtitle/draft/preSave?t={ts}&csrf={CSRF}",
                    data=form, timeout=90)
        print(time.strftime("%H:%M:%S"), f"preSave attempt{attempt} http", r2.status_code, r2.text[:400], flush=True)
        for wait in (15, 30, 45, 60, 90):
            time.sleep(wait)
            if read_tracks(f"presave{attempt} +{wait}s"):
                print("SUCCESS manual zh track listed"); return
    print("FAILED presave route - still not listed")

if __name__ == "__main__":
    main()
