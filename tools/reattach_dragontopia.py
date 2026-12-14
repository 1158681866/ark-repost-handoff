#!/usr/bin/env python3
"""Re-attach Dragontopia bilingual SRT after post-flip drop.
aid 117759547541969, BV16xCjzrEtY, cid 44318066173.
Save code 0 pre-flip (197 cues, zh listed read 4); post-flip 6 spaced reads
showed ai-zh only. Re-save the same SRT and verify with spaced reads.
No submit, no flip, no draft touched."""
import json, re, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work"
VID = "nU-zwwVq_a0"
AID, BVID, CID = 117759547541969, "BV16xCjzrEtY", 44318066173
SRT = WORK / VID / "full_bilingual_bili.srt"
DURATION = 496
OUT = BASE / "reattach_dragontopia.json"

cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)
rec = {"label": "dragontopia subtitle re-attach post-flip", "aid": AID, "bvid": BVID, "steps": []}


def log_step(name, **kw):
    e = {"step": name, "ts": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())}
    e.update(kw)
    rec["steps"].append(e)
    OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    print(json.dumps(e, ensure_ascii=False), flush=True)


def tracks(aid, cid):
    try:
        r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": aid, "cid": cid}, timeout=30)
        j = r.json()
    except Exception as e:
        return [f"ERR:{type(e).__name__}"]
    return [x.get("lan") for x in (((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or [])]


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
        start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        content = "\n".join(lines[2:]).strip() or " "
        body.append({"from": round(start, 3), "to": round(end, 3), "location": 2, "content": content})
    if clamp_end is not None and body and body[-1]["to"] > clamp_end:
        body[-1]["to"] = round(clamp_end, 3)
    return {"font_size": 0.4, "font_color": "#FFFFFF", "background_alpha": 0.5,
            "background_color": "#000000", "Stroke": "none", "body": body}


def attach(clamp_end=None):
    payload = parse_srt_bcc(SRT, clamp_end)
    form = {"lan": "zh", "submit": "true", "csrf": CSRF, "sign": "false",
            "bvid": BVID, "type": "1", "oid": str(CID),
            "data": json.dumps(payload, ensure_ascii=False)}
    headers = {"Origin": "https://account.bilibili.com",
               "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={BVID}&cid={CID}"}
    r = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, headers=headers, timeout=90)
    j = r.json()
    return len(payload["body"]), j.get("code"), r.text[:300]


# current state first (spaced pre-reads: is it just flicker?)
pre = []
for i in range(3):
    lans = tracks(AID, CID)
    pre.append(lans)
    log_step("pre_read", n=i + 1, tracks=lans)
    if any(str(x).startswith("zh") for x in lans if x):
        rec["ok"] = True
        rec["note"] = "zh already listed on pre-reads — flicker only, no re-attach needed"
        OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
        print(json.dumps({"ok": True, "note": rec["note"]}, ensure_ascii=False), flush=True)
        sys.exit(0)
    time.sleep(30)
rec["pre_reads"] = pre

cues, code, body = attach()
log_step("subtitle_save", cues=cues, code=code, body=body[:200])
if code == 79014:
    cues, code, body = attach(clamp_end=DURATION - 0.05)
    log_step("subtitle_save_clamped", cues=cues, code=code, body=body[:200])
if code != 0:
    rec["ok"] = False
    rec["error"] = f"re-attach save failed code={code}"
    OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    print(json.dumps({"ok": False, "error": rec["error"]}, ensure_ascii=False), flush=True)
    sys.exit(6)

listed = False
reads = []
for i in range(10):
    lans = tracks(AID, CID)
    reads.append(lans)
    log_step("subtitle_read", n=i + 1, tracks=lans)
    if any(str(x).startswith("zh") for x in lans if x):
        listed = True
        break
    time.sleep(30)
rec["subtitle_reads"] = reads
rec["subtitle_listed"] = listed
rec["ok"] = listed
OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
print(json.dumps({"ok": listed, "bvid": BVID}, ensure_ascii=False), flush=True)
sys.exit(0 if listed else 6)
