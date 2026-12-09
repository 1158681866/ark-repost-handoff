#!/usr/bin/env python3
"""Subtitle attach attempts for #9 (aid 117693411891619, BV1ax1TzBEJp, cid 43752751523).

Attempt 1 (mode a1): dm/subtitle/draft/save in the difyz9/bilibili-go-sdk
  SaveSubtitleDraft shape — differences vs our old bili_subtitle_save.py:
  adds form field `bvid`, BCC items carry `location: 2` (no `sid`),
  lan normalized to "zh", Origin/Referer of account.bilibili.com subtitle editor.
Attempt 2 (mode a2): two-step SDK flow — POST x/upload/web/image
  (bucket=subtitle, content_type=application/x-subrip, file subtitle.srt)
  -> data.location; then POST x/v2/dm/subtitle/draft/preSave multipart
  {oid, type=1, files=[{url, lan, subtitle_id:0}], aid, csrf}.

Verify after each: player/v2 subtitle list (non-ai track present?).
Results appended to fix_20261129_log.json under "subtitle".
"""
import json, re, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
SRT = BASE.parent / "work" / "ENOrcDZWzuw" / "full_bilingual_bili.srt"
AID, BVID, CID = 117693411891619, "BV1ax1TzBEJp", 43752751523
LOG_PATH = BASE / "fix_20261129_log.json"
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"}

s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)


def load_log():
    return json.loads(LOG_PATH.read_text()) if LOG_PATH.exists() else {"season": {}, "subtitle": {}, "notes": []}


def save_log(log):
    LOG_PATH.write_text(json.dumps(log, ensure_ascii=False, indent=1))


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
        start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        content = "\n".join(lines[2:]).strip() or " "
        body.append({"from": round(start, 3), "to": round(end, 3), "location": 2, "content": content})
    return {"font_size": 0.4, "font_color": "#FFFFFF", "background_alpha": 0.5,
            "background_color": "#000000", "Stroke": "none", "body": body}


def player_subtitles():
    r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": AID, "cid": CID}, timeout=30)
    j = r.json()
    subs = ((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or []
    return [{"lan": x.get("lan"), "lan_doc": x.get("lan_doc"), "id": x.get("id")} for x in subs]


def attempt1():
    payload = parse_srt_bcc(SRT)
    print("cues:", len(payload["body"]), flush=True)
    form = {"lan": "zh", "submit": "true", "csrf": CSRF, "sign": "false",
            "bvid": BVID, "type": "1", "oid": str(CID),
            "data": json.dumps(payload, ensure_ascii=False)}
    headers = {"Origin": "https://account.bilibili.com",
               "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={BVID}&cid={CID}"}
    r = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, headers=headers, timeout=90)
    return r.status_code, r.text[:600]


def attempt2():
    ts = int(time.time() * 1000)
    with open(SRT, "rb") as f:
        files = {"file": ("subtitle.srt", f, "application/x-subrip")}
        data = {"bucket": "subtitle", "csrf": CSRF, "content_type": "application/x-subrip"}
        r = s.post(f"https://api.bilibili.com/x/upload/web/image?t={ts}&csrf={CSRF}",
                   data=data, files=files, timeout=90)
    up = {"http": r.status_code, "body": r.text[:400]}
    print("upload:", up, flush=True)
    try:
        location = (r.json().get("data") or {}).get("location")
    except Exception:
        location = None
    if not location:
        return {"upload": up, "presave": None}
    time.sleep(2)
    files_json = json.dumps([{"url": location, "lan": "zh", "subtitle_id": 0}], ensure_ascii=False)
    form = {"oid": str(CID), "type": "1", "files": files_json, "aid": str(AID), "csrf": CSRF}
    ts = int(time.time() * 1000)
    r2 = s.post(f"https://api.bilibili.com/x/v2/dm/subtitle/draft/preSave?t={ts}&csrf={CSRF}",
                data=form, timeout=90)
    return {"upload": up, "location": location,
            "presave": {"http": r2.status_code, "body": r2.text[:600]}}


def main():
    mode = sys.argv[1]
    log = load_log()
    log.setdefault("subtitle", {})
    before = player_subtitles()
    print("player/v2 before:", before, flush=True)
    if mode == "a1":
        http, body = attempt1()
        rec = {"attempt": 1, "flow": "draft/save SDK shape (bvid + location:2 BCC, lan=zh)",
               "http": http, "body": body, "player_before": before}
        print("save resp:", http, body, flush=True)
    elif mode == "a2":
        rec = {"attempt": 2, "flow": "two-step: upload bucket=subtitle -> draft/preSave files[]",
               "player_before": before}
        rec.update(attempt2())
        print("result:", json.dumps(rec, ensure_ascii=False)[:800], flush=True)
    else:
        print("unknown mode"); return
    time.sleep(4)
    after = player_subtitles()
    rec["player_after"] = after
    non_ai = [x for x in after if not str(x.get("lan", "")).startswith("ai-")]
    rec["non_ai_tracks_after"] = non_ai
    rec["success"] = len(non_ai) > 0
    log["subtitle"]["attempt_" + mode] = rec
    save_log(log)
    print("player/v2 after:", after, flush=True)
    print("SUCCESS" if rec["success"] else "NOT ATTACHED", flush=True)


if __name__ == "__main__":
    main()
