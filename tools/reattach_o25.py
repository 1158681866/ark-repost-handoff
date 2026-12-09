#!/usr/bin/env python3
"""Re-attach o25 bilingual SRT after the post-flip track drop (2026-12-09).
Same draft/save shape as finish_o25.py. Verifies with spaced player/v2 reads."""
import json, re, time
from pathlib import Path
import requests
BASE = Path(__file__).resolve().parent
SRT = BASE.parent / "work" / "4SjJvjGvgsw" / "full_bilingual_bili.srt"
AID, BVID, CID = 117753423857118, "BV1dsCYzjE9B", 44285693323
DURATION = 1491.37
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

def parse_srt_bcc(path, clamp_end=None):
    text = Path(path).read_text(encoding="utf-8-sig")
    body = []
    for b in re.split(r"\n\s*\n", text.strip()):
        lines = [l for l in b.strip().splitlines() if l.strip()]
        if len(lines) < 2: continue
        m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", lines[1])
        if not m: continue
        g = [int(x) for x in m.groups()]
        start = g[0]*3600+g[1]*60+g[2]+g[3]/1000
        end = g[4]*3600+g[5]*60+g[6]+g[7]/1000
        content = "\n".join(lines[2:]).strip() or " "
        body.append({"from": round(start,3), "to": round(end,3), "location": 2, "content": content})
    if clamp_end is not None and body and body[-1]["to"] > clamp_end:
        body[-1]["to"] = round(clamp_end, 3)
    return {"font_size": 0.4, "font_color": "#FFFFFF", "background_alpha": 0.5,
            "background_color": "#000000", "Stroke": "none", "body": body}

def save(clamp_end=None):
    payload = parse_srt_bcc(SRT, clamp_end)
    form = {"lan": "zh", "submit": "true", "csrf": CSRF, "sign": "false",
            "bvid": BVID, "type": "1", "oid": str(CID),
            "data": json.dumps(payload, ensure_ascii=False)}
    headers = {"Origin": "https://account.bilibili.com",
               "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={BVID}&cid={CID}"}
    r = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, headers=headers, timeout=90)
    j = r.json()
    print(f"save http={r.status_code} code={j.get('code')} msg={j.get('message')} cues={len(payload['body'])}", flush=True)
    return j.get("code")

def tracks():
    r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": AID, "cid": CID}, timeout=30)
    return [x.get("lan") for x in (((r.json().get("data") or {}).get("subtitle") or {}).get("subtitles") or [])]

code = save()
if code == 79014:
    code = save(clamp_end=DURATION - 0.05)
print("save code:", code, flush=True)
assert code == 0, f"re-attach failed code={code}"
seen = 0
for i in range(8):
    time.sleep(45)
    t = tracks()
    print(f"read {i+1}: {t}", flush=True)
    if any(str(x).startswith("zh") for x in t if x): seen += 1
    if seen >= 2:
        print("REATTACH VERIFIED: zh listed in 2 spaced reads", flush=True)
        break
else:
    print("STUCK: zh still not listed after re-attach", flush=True)
    raise SystemExit(7)
