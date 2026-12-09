#!/usr/bin/env python3
"""Poll #15 (BV1HDCMzpEDt) until its state leaves -30/-60, then attach the
bilingual SRT and verify the zh track lists on spaced player/v2 reads.
Deadline ~90 min from launch. Writes poll_m15_result.json and logs progress.
"""
import json, re, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
AID, BVID, CID = 117738492141554, "BV1HDCMzpEDt", 44220221503
SRT = BASE.parent / "work" / "mGRkr-FBOXg" / "full_bilingual_bili.srt"
RESULT = BASE / "poll_m15_result.json"
DURATION = 1299  # from x/web/archives

cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0", "Referer": "https://member.bilibili.com/"})


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def state():
    try:
        for pn in (1, 2, 3):
            d = s.get("https://member.bilibili.com/x/web/archives",
                      params={"pn": pn, "ps": 50, "status": "all"}, timeout=30).json().get("data") or {}
            for e in d.get("arc_audits") or []:
                a = e.get("Archive") or {}
                if a.get("aid") == AID:
                    return a.get("state")
    except Exception as e:
        log(f"state err {e}")
    return None


def pubdate():
    try:
        d = s.get("https://api.bilibili.com/x/web-interface/view",
                  params={"bvid": BVID}, timeout=30).json().get("data") or {}
        pd = d.get("pubdate")
        return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(pd)) if pd else None
    except Exception:
        return None


def tracks():
    try:
        rr = s.get("https://api.bilibili.com/x/player/v2", params={"aid": AID, "cid": CID}, timeout=30).json()
        return [x.get("lan") for x in (((rr.get("data") or {}).get("subtitle") or {}).get("subtitles") or [])]
    except Exception:
        return []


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


def attach(clamp=False):
    payload = parse_srt_bcc(SRT)
    if clamp and payload["body"]:
        last = payload["body"][-1]
        if last["to"] > DURATION - 0.05:
            last["to"] = round(DURATION - 0.05, 3)
    form = {"lan": "zh", "submit": "true", "csrf": CSRF, "sign": "false", "bvid": BVID,
            "type": "1", "oid": str(CID), "data": json.dumps(payload, ensure_ascii=False)}
    r = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form,
               headers={"Origin": "https://account.bilibili.com",
                        "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={BVID}&cid={CID}"},
               timeout=90)
    return r.json().get("code"), len(payload["body"])


result = {"bvid": BVID, "aid": AID, "cid": CID, "polls": []}
deadline = time.time() + 90 * 60
attached = False
while time.time() < deadline:
    st = state()
    pd = pubdate()
    entry = {"t": time.strftime("%H:%M:%S"), "state": st, "pubdate": pd}
    log(f"state={st} pubdate={pd}")
    if st in (-50, 0) and not attached:
        code, n = attach()
        entry["attach_code"] = code
        log(f"attach code={code} cues={n}")
        if code == 79014:
            code, n = attach(clamp=True)
            entry["attach_code_clamped"] = code
            log(f"attach clamped code={code}")
        attached = code == 0
    if attached:
        for k in range(8):
            time.sleep(30)
            L = tracks()
            entry.setdefault("reads", []).append(L)
            log(f"verify read {k+1}: {L}")
            if any(x and str(x).startswith("zh") for x in L):
                result["polls"].append(entry)
                result.update({"attached": True, "listed": True, "pubdate": pd or pubdate(),
                               "done_at": time.strftime("%Y-%m-%d %H:%M:%S")})
                RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=1))
                log("SUBTITLE_LISTED_OK")
                sys.exit(0)
    result["polls"].append(entry)
    RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=1))
    time.sleep(240)

result.update({"attached": attached, "listed": False, "last_state": state(),
               "done_at": time.strftime("%Y-%m-%d %H:%M:%S")})
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=1))
log("DEADLINE_NO_SETTLE")
sys.exit(7)
