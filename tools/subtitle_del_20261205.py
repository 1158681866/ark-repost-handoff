#!/usr/bin/env python3
"""Delete BV1g6kbzoE9v's manual zh subtitle track via the real route:
POST https://api.bilibili.com/x/v2/dm/subtitle/del {subtitle_id, oid, csrf}.
subtitle_id taken from x/web-interface/view subtitle list (type 0 = manual).
Verifies with repeated player/v2 reads, then a delayed confirm set."""
import json, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
AID, BVID, CID = 117729516390081, "BV1g6kbzoE9v", 44173365076
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
                  "Referer": "https://www.bilibili.com"})

log = {"video_id": "eQs2EzWtRWA", "bvid": BVID, "aid": AID, "cid": CID}

j = s.get("https://api.bilibili.com/x/web-interface/view", params={"aid": AID}, timeout=30).json()
sub_list = ((j.get("data") or {}).get("subtitle") or {}).get("list") or []
log["view_subtitle_list"] = [{"id": x.get("id"), "lan": x.get("lan"), "type": x.get("type")} for x in sub_list]
print("view subtitle list:", json.dumps(log["view_subtitle_list"], ensure_ascii=False))

targets = [x for x in sub_list if x.get("type") == 0 and str(x.get("lan", "")).startswith("zh")]
if not targets:
    # fall back to player/v2 ids
    j2 = s.get("https://api.bilibili.com/x/player/v2", params={"aid": AID, "cid": CID}, timeout=30).json()
    subs = ((j2.get("data") or {}).get("subtitle") or {}).get("subtitles") or []
    targets = [x for x in subs if str(x.get("lan", "")).startswith("zh") and not str(x.get("lan", "")).startswith("ai")]
    log["fallback_player_list"] = [{"id": x.get("id"), "lan": x.get("lan")} for x in subs]
    print("fallback player list:", json.dumps(log["fallback_player_list"], ensure_ascii=False))

log["delete_calls"] = []
for t in targets:
    sid = str(t.get("id"))
    r = s.post("https://api.bilibili.com/x/v2/dm/subtitle/del",
               data={"subtitle_id": sid, "oid": str(CID), "csrf": CSRF}, timeout=60)
    try:
        jj = r.json(); entry = {"subtitle_id": sid, "http": r.status_code, "code": jj.get("code"), "message": jj.get("message")}
    except Exception:
        entry = {"subtitle_id": sid, "http": r.status_code, "body_head": r.text[:120]}
    log["delete_calls"].append(entry)
    print("del:", json.dumps(entry, ensure_ascii=False))
    time.sleep(3)


def lans():
    try:
        jj = s.get("https://api.bilibili.com/x/player/v2", params={"aid": AID, "cid": CID}, timeout=30).json()
        subs = ((jj.get("data") or {}).get("subtitle") or {}).get("subtitles") or []
        return [x.get("lan") for x in subs]
    except Exception:
        return ["ERR"]


def manual(read_list):
    return any(any(str(x).startswith("zh") and not str(x).startswith("ai") for x in rr) for rr in read_list)


time.sleep(10)
reads1 = []
for _ in range(5):
    reads1.append(lans()); time.sleep(12)
log["reads_after"] = reads1
log["manual_present_after"] = manual(reads1)
print("reads_after:", reads1, "manual_present:", log["manual_present_after"])

if not log["manual_present_after"]:
    time.sleep(60)
    reads2 = []
    for _ in range(3):
        reads2.append(lans()); time.sleep(12)
    log["confirm_reads"] = reads2
    log["manual_present_confirmed"] = manual(reads2)
    print("confirm_reads:", reads2, "manual_present:", log["manual_present_confirmed"])

(BASE / "subtitle_del_20261205_log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1))
print("DONE")
