#!/usr/bin/env python3
"""Re-attach dropped bilingual subtitle track to BV17jycz4EMF (nuWuI4trJAE).
Save via dm/subtitle/draft/save (bvid in form, BCC location:2, lan zh),
final cue end clamped to min(end, duration-0.05).
Verify with spaced player/v2 + view reads; retry save up to 3 times."""
import json, re, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
SRT = BASE.parent / "work" / "nuWuI4trJAE" / "full_bilingual_bili.srt"
AID, BVID, CID, DURATION = 117772231184767, "BV17jycz4EMF", 44386485833, 2901
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"})

def parse_srt_bcc(path):
    text = Path(path).read_text(encoding="utf-8-sig")
    blocks = re.split(r"\n\s*\n", text.strip())
    body = []
    for b in blocks:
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
    if body:
        body[-1]["to"] = round(min(body[-1]["to"], DURATION - 0.05), 3)
    return {"font_size": 0.4, "font_color": "#FFFFFF", "background_alpha": 0.5,
            "background_color": "#000000", "Stroke": "none", "body": body}

def read_tracks(tag):
    out = {}
    try:
        r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": AID, "cid": CID}, timeout=30).json()
        subs = ((r.get("data") or {}).get("subtitle") or {}).get("subtitles") or []
        out["player"] = [(x.get("lan"), x.get("type")) for x in subs]
    except Exception as e:
        out["player"] = f"ERR {e}"
    try:
        r = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": BVID}, timeout=30).json()
        sub = ((r.get("data") or {}).get("subtitle") or {}).get("list") or []
        out["view"] = [(x.get("lan"), x.get("type")) for x in sub]
    except Exception as e:
        out["view"] = f"ERR {e}"
    print(time.strftime("%H:%M:%S"), tag, out, flush=True)
    manual = False
    for k in ("player", "view"):
        v = out[k]
        if isinstance(v, list):
            if any(str(lan).startswith("zh") and t == 0 for lan, t in v):
                manual = True
    return manual

def save():
    payload = parse_srt_bcc(SRT)
    print("cues:", len(payload["body"]), "last cue:", payload["body"][-1], flush=True)
    form = {"lan": "zh", "submit": "true", "csrf": CSRF, "sign": "false",
            "bvid": BVID, "type": "1", "oid": str(CID),
            "data": json.dumps(payload, ensure_ascii=False)}
    headers = {"Origin": "https://account.bilibili.com",
               "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={BVID}&cid={CID}"}
    r = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, headers=headers, timeout=90)
    print(time.strftime("%H:%M:%S"), "save http", r.status_code, r.text[:400], flush=True)
    return r

def main():
    if read_tracks("before"):
        print("ALREADY PRESENT - no save needed"); return
    for attempt in range(1, 4):
        print(f"=== save attempt {attempt} ===", flush=True)
        save()
        for wait in (15, 30, 45, 60):
            time.sleep(wait)
            if read_tracks(f"attempt{attempt} +{wait}s"):
                print("SUCCESS manual zh track listed"); return
        print(f"attempt {attempt}: still not listed", flush=True)
    print("FAILED after 3 saves - track still not listed on player or view")

if __name__ == "__main__":
    main()
