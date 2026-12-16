#!/usr/bin/env python3
"""19:19 CST supervisor run: BV14KCdzZEAq subtitle gate recheck.
6 spaced reads already done this run (19:20-19:22 CST, zh absent).
Re-attach once (clamped, per checkpoint) + 10 spaced player/v2+view reads.
No flip here; flip only via finish script if zh lists."""
import json, re, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work"
VID = "7lErUzYpbGk"; AID = 117784277161985; BVID = "BV14KCdzZEAq"; CID = 44446650221
SRT = WORK / VID / "full_bilingual_bili.srt"; DURATION = 540
OUT = BASE / "recheck_fast_7lErUzYpbGk_1919.json"
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0", "Referer": "https://member.bilibili.com/"})
rec = {"bvid": BVID, "pre_reads_cst": "19:20-19:22 6 reads zh absent (ai-zh/empty, view empty)", "steps": []}

def log(name, **kw):
    e = {"step": name, "ts_utc": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())}
    e.update(kw); rec["steps"].append(e)
    OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    print(json.dumps(e, ensure_ascii=False), flush=True)

def parse_srt(path, clamp_end):
    text = Path(path).read_text(encoding="utf-8-sig"); body = []
    for b in re.split(r"\n\s*\n", text.strip()):
        lines = [l for l in b.strip().splitlines() if l.strip()]
        if len(lines) < 2: continue
        m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", lines[1])
        if not m: continue
        g = [int(x) for x in m.groups()]
        body.append({"from": round(g[0]*3600+g[1]*60+g[2]+g[3]/1000, 3),
                     "to": round(g[4]*3600+g[5]*60+g[6]+g[7]/1000, 3),
                     "location": 2, "content": "\n".join(lines[2:]).strip() or " "})
    if body and body[-1]["to"] > clamp_end: body[-1]["to"] = round(clamp_end, 3)
    return {"font_size": 0.4, "font_color": "#FFFFFF", "background_alpha": 0.5,
            "background_color": "#000000", "Stroke": "none", "body": body}

payload = parse_srt(SRT, DURATION - 0.05)
form = {"lan": "zh", "submit": "true", "csrf": CSRF, "sign": "false", "bvid": BVID,
        "type": "1", "oid": str(CID), "data": json.dumps(payload, ensure_ascii=False)}
r = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form,
           headers={"Origin": "https://account.bilibili.com",
                    "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={BVID}&cid={CID}"},
           timeout=90)
log("subtitle_reattach", cues=len(payload["body"]), code=r.json().get("code"), body=r.text[:200])

listed = False
for i in range(10):
    time.sleep(30)
    r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": AID, "cid": CID}, timeout=30)
    lans = [x.get("lan") for x in (((r.json().get("data") or {}).get("subtitle") or {}).get("subtitles") or [])]
    rv = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": BVID}, timeout=30)
    vlans = [x.get("lan") for x in ((((rv.json().get("data") or {}).get("subtitle") or {}).get("list")) or [])]
    log("subtitle_read", n=i+1, player=lans, view=vlans)
    if any(x == "zh" for x in lans + vlans if x):
        listed = True; break
rec["zh_listed"] = listed
OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
print("ZH_LISTED" if listed else "ZH_STILL_ABSENT", flush=True)
