#!/usr/bin/env python3
"""Closing subtitle-durability recheck (2026-12-06, after other-type #14 publish).
Spaced player/v2 reads (5 rounds x 30s) for the four items published in the
last ~24h. A track counts as present if zh appears in ANY round (flicker-aware).
Writes subtitle_recheck_20261206.json. Exit 0 if all four show zh at least once.
"""
import json, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
ITEMS = [
    ("q38", "BV1dekhzBEQX", 117732502674732, 44188043404, "3bWz-eSyTKE"),
    ("m11", "BV1fVkezSEP7", 117732636952310, 44189943222, "rr4fVJXpVts"),
    ("m12", "BV1CPkezdErF", 117733073098835, 44193154210, "q8Zh2jU_WVg"),
    ("m13", "BV1t5kYzcEiK", 117733626813907, 44196561819, "U--IacaxFhU"),
]
OUT = BASE / "subtitle_recheck_20261206.json"
cookies = json.loads((BASE / "bili_cookies.json").read_text())
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0"})

res = {"ts": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()), "items": {}}
for label, bvid, aid, cid, vid in ITEMS:
    res["items"][label] = {"bvid": bvid, "aid": aid, "cid": cid, "video_id": vid, "reads": []}

for rnd in range(5):
    for label, bvid, aid, cid, vid in ITEMS:
        try:
            r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": aid, "cid": cid}, timeout=30)
            j = r.json()
            lans = [x.get("lan") for x in (((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or [])]
        except Exception as e:
            lans = [f"ERR:{type(e).__name__}"]
        res["items"][label]["reads"].append(lans)
        print(f"round {rnd+1} {label} {bvid}: {lans}", flush=True)
    if rnd < 4:
        time.sleep(30)

ok = True
for label, item in res["items"].items():
    seen = any(any(str(x).startswith("zh") for x in rd if x) for rd in item["reads"])
    item["zh_seen"] = seen
    item["zh_reads"] = sum(1 for rd in item["reads"] if any(str(x).startswith("zh") for x in rd if x))
    item["srt"] = str(BASE.parent / "work" / item["video_id"] / "full_bilingual_bili.srt")
    if not seen:
        ok = False
res["ok"] = ok
OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1))
print(json.dumps({"ok": ok, **{k: (v["zh_reads"], v["reads"]) for k, v in res["items"].items()}}, ensure_ascii=False))
raise SystemExit(0 if ok else 7)
