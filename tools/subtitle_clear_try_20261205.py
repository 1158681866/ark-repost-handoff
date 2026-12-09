#!/usr/bin/env python3
"""Try clearing BV1g6kbzoE9v's manual zh track by overwriting it via
draft/save with an empty body (submit=true), then verify with repeated reads."""
import json, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
AID, BVID, CID = 117729516390081, "BV1g6kbzoE9v", 44173365076
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"})
HDR = {"Origin": "https://account.bilibili.com",
       "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={BVID}&cid={CID}"}


def lans():
    try:
        j = s.get("https://api.bilibili.com/x/player/v2", params={"aid": AID, "cid": CID}, timeout=30).json()
        subs = ((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or []
        return [x.get("lan") for x in subs]
    except Exception:
        return ["ERR"]


empty_payload = {"font_size": 0.4, "font_color": "#FFFFFF", "background_alpha": 0.5,
                 "background_color": "#000000", "Stroke": "none", "body": []}
form = {"lan": "zh", "submit": "true", "csrf": CSRF, "sign": "false",
        "bvid": BVID, "type": "1", "oid": str(CID),
        "data": json.dumps(empty_payload, ensure_ascii=False)}
r = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, headers=HDR, timeout=90)
try:
    j = r.json(); print("save-empty:", r.status_code, j.get("code"), j.get("message"))
except Exception:
    print("save-empty:", r.status_code, r.text[:150])
time.sleep(10)
reads = []
for _ in range(5):
    reads.append(lans()); time.sleep(12)
print("reads:", reads)
print("manual_present:", any(any(str(x).startswith("zh") and not str(x).startswith("ai") for x in rr) for rr in reads))
