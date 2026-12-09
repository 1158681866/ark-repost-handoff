#!/usr/bin/env python3
"""Delete the FOREIGN zh-CN + en-US subtitle tracks on #44 (BV1JHkSz8EPJ).
Their content is a Jane Goodall children's story — not this video's captions.
Poll player/v2 until the tracks appear (heavy flicker), take their `id` fields,
POST x/v2/dm/subtitle/del {subtitle_id, oid, csrf}, then verify with spaced reads.
State in del_q44_log.json."""
import json, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
LOG = BASE / "del_q44_log.json"
AID, BVID, CID = 117744179617380, "BV1JHkSz8EPJ", 44249974244
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
                  "Referer": "https://www.bilibili.com"})

def lans():
    r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": AID, "cid": CID}, timeout=30)
    return ((r.json().get("data") or {}).get("subtitle") or {}).get("subtitles") or []

log = json.loads(LOG.read_text()) if LOG.exists() else {}
def save(): LOG.write_text(json.dumps(log, ensure_ascii=False, indent=1))

targets = {}
for i in range(20):
    subs = lans()
    print(f"read {i+1}: {[x.get('lan') for x in subs]}", flush=True)
    for x in subs:
        if x.get("lan") in ("zh-CN", "en-US"):
            targets[x["lan"]] = x
    if len(targets) == 2:
        break
    time.sleep(30)
print("captured:", {k: {"id": v.get("id"), "url": (v.get("subtitle_url") or "")[:70]} for k, v in targets.items()}, flush=True)
log["captured"] = {k: v for k, v in targets.items()}
save()
if len(targets) < 2:
    print("WARN: only captured", list(targets), "- proceeding with what we have", flush=True)

log["delete_calls"] = []
for lan, x in targets.items():
    sid = str(x.get("id"))
    r = s.post("https://api.bilibili.com/x/v2/dm/subtitle/del",
               data={"subtitle_id": sid, "oid": str(CID), "csrf": CSRF}, timeout=60)
    try:
        jj = r.json(); entry = {"lan": lan, "subtitle_id": sid, "http": r.status_code, "code": jj.get("code"), "message": jj.get("message")}
    except Exception:
        entry = {"lan": lan, "subtitle_id": sid, "http": r.status_code, "body_head": r.text[:120]}
    log["delete_calls"].append(entry)
    print("del:", json.dumps(entry, ensure_ascii=False), flush=True)
    save()
    time.sleep(3)

print("verifying with spaced reads...", flush=True)
reads = []
for i in range(6):
    time.sleep(45)
    subs = lans()
    reads.append([x.get("lan") for x in subs])
    print(f"verify read {i+1}: {reads[-1]}", flush=True)
log["verify_reads"] = reads
foreign_seen = any(l in ("zh-CN", "en-US") for r in reads for l in r)
log["foreign_still_listed"] = foreign_seen
save()
print("FOREIGN STILL LISTED" if foreign_seen else "FOREIGN GONE", flush=True)
