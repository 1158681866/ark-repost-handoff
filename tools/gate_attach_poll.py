#!/usr/bin/env python3
"""Gate poller: retry subtitle attach for one private archive until the save
returns code 0 AND a zh track lists in player/v2. Writes gate_<vid>_result.json.
Usage: gate_attach_poll.py <video_id> <aid> <bvid> <cid> <srt_path>
"""
import json, re, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
VID, AID, BVID, CID, SRT = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), sys.argv[5]
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0", "Referer": "https://member.bilibili.com/"})


def parse_srt_bcc(path):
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
        body.append({"from": round(g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000, 3),
                     "to": round(g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000, 3),
                     "location": 2, "content": "\n".join(lines[2:]).strip() or " "})
    return {"font_size": 0.4, "font_color": "#FFFFFF", "background_alpha": 0.5,
            "background_color": "#000000", "Stroke": "none", "body": body}


def tracks():
    try:
        rr = s.get("https://api.bilibili.com/x/player/v2", params={"aid": AID, "cid": CID}, timeout=30).json()
        return [x.get("lan") for x in (((rr.get("data") or {}).get("subtitle") or {}).get("subtitles") or [])]
    except Exception:
        return []


def state():
    try:
        for pn in (1, 2, 3, 4, 5):
            d = s.get("https://member.bilibili.com/x/web/archives",
                      params={"pn": pn, "ps": 50, "status": "all"}, timeout=30).json()["data"]
            for e in d.get("arc_audits") or []:
                if e["Archive"]["aid"] == AID:
                    return e["Archive"]["state"]
    except Exception:
        return None
    return None


payload = parse_srt_bcc(SRT)
result = {"video_id": VID, "aid": AID, "bvid": BVID, "cid": CID, "cues": len(payload["body"]), "attempts": []}
deadline = time.time() + 6 * 3600
attached = False
while time.time() < deadline:
    st = state()
    entry = {"t": int(time.time()), "state": st}
    if not attached:
        form = {"lan": "zh", "submit": "true", "csrf": CSRF, "sign": "false", "bvid": BVID,
                "type": "1", "oid": str(CID), "data": json.dumps(payload, ensure_ascii=False)}
        try:
            r = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form,
                       headers={"Origin": "https://account.bilibili.com",
                                "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={BVID}&cid={CID}"},
                       timeout=90)
            entry["attach_code"] = r.json().get("code")
        except Exception as e:
            entry["attach_code"] = f"err {type(e).__name__}"
        attached = entry["attach_code"] == 0
    lans = tracks()
    entry["tracks"] = lans
    result["attempts"].append(entry)
    (BASE / f"gate_{VID}_result.json").write_text(json.dumps(result, ensure_ascii=False, indent=1))
    if attached and any(str(x).startswith("zh") for x in lans if x):
        result["listed"] = True
        break
    time.sleep(1200)
else:
    result["listed"] = False
(BASE / f"gate_{VID}_result.json").write_text(json.dumps(result, ensure_ascii=False, indent=1))
print(json.dumps({"video_id": VID, "listed": result.get("listed", False), "attempts": len(result["attempts"])}))
