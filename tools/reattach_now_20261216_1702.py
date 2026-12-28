#!/usr/bin/env python3
"""LO 2026-12-16 17:02: re-attach subtitles NOW for BV17jycz4EMF + BV14KCdzZEAq, verify spaced."""
import json, re, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
                  "Referer": "https://member.bilibili.com/"})

ITEMS = [
    {"bvid": "BV17jycz4EMF", "yt_id": "nuWuI4trJAE"},
    {"bvid": "BV14KCdzZEAq", "yt_id": "7lErUzYpbGk"},
]

def view(rec):
    r = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": rec["bvid"]}, timeout=30)
    j = r.json(); d = j.get("data") or {}
    subs = ((d.get("subtitle") or {}).get("list")) or []
    rec["aid"] = d.get("aid"); rec["duration"] = d.get("duration"); rec["title"] = d.get("title")
    pages = d.get("pages") or []
    rec["cid"] = pages[0].get("cid") if pages else d.get("cid")
    return [[x.get("lan"), x.get("lan_doc"), x.get("type")] for x in subs]

def player_read(rec):
    r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": rec["aid"], "cid": rec["cid"]}, timeout=30)
    j = r.json()
    subs = ((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or []
    return [x.get("lan") for x in subs]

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
        if clamp_end:
            end = min(end, clamp_end)
            start = min(start, max(0, clamp_end - 0.1))
        content = "\n".join(lines[2:]).strip() or " "
        body.append({"from": round(start, 3), "to": round(end, 3), "location": 2, "content": content})
    return {"font_size": 0.4, "font_color": "#FFFFFF", "background_alpha": 0.5,
            "background_color": "#000000", "Stroke": "none", "body": body}

for rec in ITEMS:
    rec["baseline_view_subs"] = view(rec)
    rec["baseline_reads"] = [player_read(rec)]
    print("BASELINE", rec["bvid"], rec["title"], "aid", rec["aid"], "cid", rec["cid"],
          "dur", rec["duration"], "player", rec["baseline_reads"], "view", rec["baseline_view_subs"], flush=True)

time.sleep(20)
for rec in ITEMS:
    rec["baseline_reads"].append(player_read(rec))
    print("BASELINE2", rec["bvid"], rec["baseline_reads"][-1], flush=True)

for rec in ITEMS:
    srt = ROOT / "work" / rec["yt_id"] / "full_bilingual_bili.srt"
    dur = rec.get("duration") or 0
    payload = parse_srt_bcc(srt, clamp_end=(dur - 0.05) if dur else None)
    form = {"lan": "zh", "submit": "true", "csrf": CSRF, "sign": "false",
            "bvid": rec["bvid"], "type": "1", "oid": str(rec["cid"]),
            "data": json.dumps(payload, ensure_ascii=False)}
    headers = {"Origin": "https://account.bilibili.com",
               "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={rec['bvid']}&cid={rec['cid']}"}
    resp = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, headers=headers, timeout=90)
    try:
        rj = resp.json()
    except Exception:
        rj = {"raw": resp.text[:300]}
    rec["attach"] = {"http": resp.status_code, "code": rj.get("code"),
                     "message": rj.get("message"), "cues": len(payload["body"]),
                     "srt": str(srt)}
    print("ATTACH", rec["bvid"], rec["attach"], flush=True)
    time.sleep(3)

# Spaced verify: 8 rounds, 35s apart (~4.5 min), player + view each round
for rec in ITEMS:
    rec["verify_reads"] = []
    rec["verify_view"] = []
for i in range(8):
    time.sleep(35)
    for rec in ITEMS:
        rd = player_read(rec)
        vs = view(rec)
        rec["verify_reads"].append(rd)
        rec["verify_view"].append(vs)
        print(f"VERIFY {i+1}/8 {rec['bvid']} player={rd} view={vs}", flush=True)

for rec in ITEMS:
    hits = sum(1 for rd in rec["verify_reads"] if any(l in ("zh", "zh-Hans") for l in rd))
    vhits = sum(1 for vs in rec["verify_view"] if any(x[0] in ("zh", "zh-Hans") and x[2] == 0 for x in vs))
    rec["player_zh_hits"] = f"{hits}/{len(rec['verify_reads'])}"
    rec["view_zh_hits"] = f"{vhits}/{len(rec['verify_view'])}"
    print("RESULT", rec["bvid"], "attach_code", rec["attach"]["code"],
          "player_zh", rec["player_zh_hits"], "view_zh", rec["view_zh_hits"], flush=True)

out = BASE / "reattach_now_20261216_1702.json"
out.write_text(json.dumps(ITEMS, ensure_ascii=False, indent=1))
print("WROTE", out, flush=True)
