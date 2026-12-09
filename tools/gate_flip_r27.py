#!/usr/bin/env python3
"""Timed gate flip for #27 Zu2E9kQDFDg (LO decision 2026-12-05): flip BV1uPkbzHE7e
public at 10:00 CST as-is, ONLY if subtitle attached+listed and season verified.
Writes gate_r27_flip_result.json either way; on any failed gate it does NOT flip.
"""
import json, time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import requests

BASE = Path(__file__).resolve().parent
AID, BVID, CID, DID, SEASON = 117729650548316, "BV1uPkbzHE7e", 44175917173, 4218109, 5279352
OUT = BASE / "gate_r27_flip_result.json"
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0", "Referer": "https://member.bilibili.com/york/videoup?new",
                  "Origin": "https://member.bilibili.com"})
res = {"video_id": "Zu2E9kQDFDg", "aid": AID, "bvid": BVID}

target = datetime(2026, 12, 5, 10, 0, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
while datetime.now(ZoneInfo("Asia/Shanghai")) < target:
    time.sleep(120)


def find(aid):
    for pn in (1, 2, 3, 4, 5):
        d = s.get("https://member.bilibili.com/x/web/archives",
                  params={"pn": pn, "ps": 50, "status": "all"}, timeout=30).json()["data"]
        for e in d.get("arc_audits") or []:
            if e["Archive"]["aid"] == aid:
                return e["Archive"]
    return None


def tracks():
    try:
        rr = s.get("https://api.bilibili.com/x/player/v2", params={"aid": AID, "cid": CID}, timeout=30).json()
        return [x.get("lan") for x in (((rr.get("data") or {}).get("subtitle") or {}).get("subtitles") or [])]
    except Exception:
        return []


# gate 1: subtitle attached + listed (poller result + fresh reads)
poller = {}
pf = BASE / "gate_Zu2E9kQDFDg_result.json"
if pf.exists():
    poller = json.loads(pf.read_text())
listed = bool(poller.get("listed"))
for _ in range(3):
    if any(str(x).startswith("zh") for x in tracks() if x):
        listed = True
        break
    time.sleep(10)
res["subtitle_listed"] = listed
# gate 2: collection membership
season = s.get("https://member.bilibili.com/x2/creative/web/season/aid", params={"id": AID}, timeout=30).json()
res["season"] = (season.get("data") or {}).get("id")
a = find(AID)
res["pre_flip"] = None if not a else {"is_only_self": a["is_only_self"], "state": a["state"]}
if not (listed and res["season"] == SEASON and a and a["is_only_self"] == 1):
    res["flipped"] = False
    res["gate"] = "STUCK: pre-flip gate failed; NOT flipped"
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False))
    raise SystemExit(7)

view = s.get("https://member.bilibili.com/x/vupre/web/archive/view", params={"aid": AID}, timeout=30).json()["data"]
v0 = view["videos"][0]
edit = {"aid": AID, "bvid": BVID, "title": a["title"], "tid": a["tid"], "desc": a["desc"], "tag": a["tag"],
        "cover": a["cover"], "copyright": a["copyright"], "no_reprint": a["no_reprint"], "source": a["source"],
        "is_only_self": 0, "season_id": SEASON, "subtitle": {"open": 0},
        "videos": [{"title": a["title"], "desc": "", "filename": v0["filename"], "cid": v0["cid"]}]}
r = s.post("https://member.bilibili.com/x/vu/web/edit",
           params={"t": int(time.time() * 1000), "csrf": CSRF}, json=edit, timeout=60)
res["flip_code"] = r.json().get("code")
time.sleep(5)
a2 = find(AID)
res["after"] = None if not a2 else {"is_only_self": a2["is_only_self"], "state": a2["state"],
                                    "state_desc": a2.get("state_desc")}
res["season_after"] = s.get("https://member.bilibili.com/x2/creative/web/season/aid",
                             params={"id": AID}, timeout=30).json()["data"]["id"]
res["tracks_post_flip"] = tracks()
res["desc_link_count"] = (a2.get("desc") or "").count("https://youtu.be/Zu2E9kQDFDg") if a2 else None
res["flipped"] = bool(a2 and a2["is_only_self"] == 0)
if res["flipped"]:
    r = s.post("https://member.bilibili.com/x/vupre/web/draft/delete", data={"id": DID, "csrf": CSRF}, timeout=30)
    res["draft_delete_code"] = r.json().get("code")
    d = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30).json()["data"]
    res["draft_gone"] = all(x["id"] != DID for x in d)
    res["box"] = [(x["id"], x.get("title")) for x in d]
OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1))
print(json.dumps(res, ensure_ascii=False))
