#!/usr/bin/env python3
"""Re-attach zh SRT to BV14KCdzZEAq (Frodo Element Veins, public state 0).
Post-flip spaced reads 0/14 zh hits (pre-flip 2/6) -> dropped track, re-attach
via dm/subtitle/draft/save (proven post-approval route), clamp last cue."""
import json, re, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
SRT = BASE.parent / "work" / "7lErUzYpbGk" / "full_bilingual_bili.srt"
AID, BVID, CID, DURATION = 117784277161985, "BV14KCdzZEAq", 44446650221, 540
OUT = BASE / "reattach_sub_7lErUzYpbGk_20261215_0428.json"
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
                  "Referer": "https://member.bilibili.com/", "Origin": "https://member.bilibili.com"})
rec = {"bvid": BVID, "aid": AID, "cid": CID, "ts_utc": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())}

def parse_srt_bcc(path, clamp_end=None):
    text = Path(path).read_text(encoding="utf-8-sig")
    body = []
    for b in re.split(r"\n\s*\n", text.strip()):
        lines = [l for l in b.strip().splitlines() if l.strip()]
        if len(lines) < 2:
            continue
        m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", lines[1])
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        start = g[0]*3600 + g[1]*60 + g[2] + g[3]/1000
        end = g[4]*3600 + g[5]*60 + g[6] + g[7]/1000
        content = "\n".join(lines[2:]).strip() or " "
        body.append({"from": round(start, 3), "to": round(end, 3), "location": 2, "content": content})
    if clamp_end is not None and body and body[-1]["to"] > clamp_end:
        body[-1]["to"] = round(clamp_end, 3)
    return {"font_size": 0.4, "font_color": "#FFFFFF", "background_alpha": 0.5,
            "background_color": "#000000", "Stroke": "none", "body": body}

# verify public state first
r = s.get("https://member.bilibili.com/x/web/archives", params={"pn": 1, "ps": 50, "status": "all"}, timeout=30)
a = next(((e.get("Archive") or {}) for e in ((r.json().get("data") or {}).get("arc_audits") or [])
          if (e.get("Archive") or {}).get("aid") == AID), None)
rec["archive"] = {k: (a or {}).get(k) for k in ("bvid", "state", "is_only_self", "title")}
print(rec["archive"], flush=True)
assert a and a.get("state") == 0 and a.get("is_only_self") == 0, "not public state 0, abort"

payload = parse_srt_bcc(SRT, clamp_end=DURATION - 0.05)
form = {"lan": "zh", "submit": "true", "csrf": CSRF, "sign": "false",
        "bvid": BVID, "type": "1", "oid": str(CID),
        "data": json.dumps(payload, ensure_ascii=False)}
headers = {"Origin": "https://account.bilibili.com",
           "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={BVID}&cid={CID}"}
r = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, headers=headers, timeout=90)
rec["save"] = {"cues": len(payload["body"]), "code": r.json().get("code"), "body": r.text[:300]}
print(rec["save"], flush=True)

reads, zh = [], 0
for n in range(1, 17):
    time.sleep(15)
    rp = s.get("https://api.bilibili.com/x/player/v2", params={"aid": AID, "cid": CID}, timeout=30)
    lans = [x.get("lan") for x in (((rp.json().get("data") or {}).get("subtitle") or {}).get("subtitles") or [])]
    rv = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": BVID}, timeout=30)
    vlans = [x.get("lan") for x in ((((rv.json().get("data") or {}).get("subtitle") or {}).get("list")) or [])]
    hit = any(l and l.startswith("zh") for l in lans + vlans)
    zh += 1 if hit else 0
    reads.append({"n": n, "player": lans, "view": vlans})
    print(reads[-1], "zh_hits", zh, flush=True)
    if zh >= 2:
        break
rec["reads"] = reads; rec["zh_hits"] = zh; rec["listed"] = zh >= 2
OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
print(json.dumps({"listed": rec["listed"], "zh_hits": zh, "save_code": rec["save"]["code"]}), flush=True)
