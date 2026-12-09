#!/usr/bin/env python3
"""Try subtitle-delete route variants for BV1g6kbzoE9v (aid 117729516390081,
cid 44173365076), verifying with repeated player/v2 reads after each."""
import json, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
AID, BVID, CID = 117729516390081, "BV1g6kbzoE9v", 44173365076
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"})


def lans():
    try:
        j = s.get("https://api.bilibili.com/x/player/v2", params={"aid": AID, "cid": CID}, timeout=30).json()
        subs = ((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or []
        return [x.get("lan") for x in subs]
    except Exception:
        return ["ERR"]


def reads(n=4, gap=12):
    out = []
    for _ in range(n):
        out.append(lans())
        time.sleep(gap)
    return out


def has_manual(read_list):
    return any(any(str(x).startswith("zh") and not str(x).startswith("ai") for x in r) for r in read_list)


HDR = {"Origin": "https://account.bilibili.com",
       "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={BVID}&cid={CID}"}
variants = [
    ("A POST draft/delete oid+pid+lan=zh+type", "POST",
     "https://api.bilibili.com/x/v2/dm/subtitle/draft/delete",
     {"type": "1", "oid": str(CID), "pid": str(AID), "lan": "zh", "csrf": CSRF}),
    ("B POST draft/delete oid+lan=zh+type (no pid)", "POST",
     "https://api.bilibili.com/x/v2/dm/subtitle/draft/delete",
     {"type": "1", "oid": str(CID), "lan": "zh", "csrf": CSRF}),
    ("C GET draft/delete oid+pid+lan=zh+type", "GET",
     "https://api.bilibili.com/x/v2/dm/subtitle/draft/delete",
     {"type": "1", "oid": str(CID), "pid": str(AID), "lan": "zh"}),
    ("D POST subtitle/delete oid+pid+lan=zh", "POST",
     "https://api.bilibili.com/x/v2/dm/subtitle/delete",
     {"oid": str(CID), "pid": str(AID), "lan": "zh", "csrf": CSRF}),
    ("E POST member draft/delete oid+pid+lan=zh+type", "POST",
     "https://member.bilibili.com/x/v2/dm/subtitle/draft/delete",
     {"type": "1", "oid": str(CID), "pid": str(AID), "lan": "zh", "csrf": CSRF}),
]

results = []
print("baseline:", reads(2, 8))
for name, method, url, data in variants:
    try:
        if method == "POST":
            r = s.post(url, data=data, headers=HDR, timeout=60)
        else:
            r = s.get(url, params=data, headers=HDR, timeout=60)
        try:
            j = r.json(); info = {"http": r.status_code, "code": j.get("code"), "message": j.get("message")}
        except Exception:
            info = {"http": r.status_code, "body_head": r.text[:80].replace("\n", " ")}
    except Exception as e:
        info = {"error": type(e).__name__}
    time.sleep(5)
    rr = reads(4, 12)
    gone = not has_manual(rr)
    results.append({"variant": name, "response": info, "reads_after": rr, "manual_gone_in_reads": gone})
    print(json.dumps(results[-1], ensure_ascii=False))
    if gone:
        print("candidate success — confirming after 60s")
        time.sleep(60)
        rr2 = reads(3, 12)
        results.append({"confirm_reads": rr2, "manual_gone_confirmed": not has_manual(rr2)})
        print(json.dumps(results[-1], ensure_ascii=False))
        break

(BASE / "subtitle_delete_try_20261205_log.json").write_text(json.dumps(results, ensure_ascii=False, indent=1))
print("DONE")
