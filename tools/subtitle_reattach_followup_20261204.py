#!/usr/bin/env python3
"""Follow-up for the 4 items not verified in subtitle_reattach_20261204.py:
- -gC_DY1FAFs / IODQGmArnGQ: save returned 79014 (a trailing cue's time point
  exceeds the video length). Fix: drop cues starting at/after the video
  duration and clamp the last cue's end to the duration, then re-save.
- nfyUOZX3eGw / IByUIw6NKyM: save returned 0 but the manual zh track did not
  appear in either verify read. Re-read several times; if still absent,
  re-attach once and verify again.
Appends attempt-2 records to subtitle_reattach_20261204_log.json.
Exit 0 if all four end verified, 2 otherwise, 3 on risk.
"""
import json, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work"
LOG_PATH = BASE / "subtitle_reattach_20261204_log.json"
sys.path.insert(0, str(BASE))
from subtitle_reattach_20261204 import parse_srt_bcc, subtitle_lans, risk_of, s, CSRF


def load_log():
    return json.loads(LOG_PATH.read_text()) if LOG_PATH.exists() else {"items": []}


def save_log(log):
    LOG_PATH.write_text(json.dumps(log, ensure_ascii=False, indent=1))


def duration_of(bvid):
    r = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": bvid}, timeout=30)
    sig = risk_of(r)
    if sig:
        raise RuntimeError(f"RISK view {bvid}: {sig}")
    return (r.json().get("data") or {}).get("duration")


def post_save(bvid, cid, payload):
    form = {"lan": "zh", "submit": "true", "csrf": CSRF, "sign": "false",
            "bvid": bvid, "type": "1", "oid": str(cid),
            "data": json.dumps(payload, ensure_ascii=False)}
    headers = {"Origin": "https://account.bilibili.com",
               "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={bvid}&cid={cid}"}
    r = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, headers=headers, timeout=90)
    sig = risk_of(r)
    if sig:
        raise RuntimeError(f"RISK save {bvid}: {sig}")
    try:
        return r.json().get("code"), r.text[:300]
    except Exception:
        return None, r.text[:300]


def verify_multi(aid, cid, reads=4, gap=15):
    out = []
    for i in range(reads):
        if i:
            time.sleep(gap)
        lans = subtitle_lans(aid, cid)
        out.append(lans)
        if any((x.get("lan") or "").startswith("zh") for x in lans):
            return out, True
    return out, False


CLAMP_ITEMS = [("-gC_DY1FAFs", "BV1cukpzRE6B", 117727016721964, 44149506485),
               ("IODQGmArnGQ", "BV1f3kpzHED4", 117726999742187, 44150489477)]
RECHECK_ITEMS = [("nfyUOZX3eGw", "BV1F3kpzpEY7", 117726999748522, 44148460727),
                 ("IByUIw6NKyM", "BV1nukpz9EU5", 117727016589551, 44156125831)]


def main():
    log = load_log()
    ok = True
    for vid, bvid, aid, cid in CLAMP_ITEMS:
        rec = {"video_id": vid, "bvid": bvid, "aid": aid, "cid": cid,
               "attempt": 2, "mode": "clamp_trailing_cues",
               "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
        try:
            dur = duration_of(bvid)
            rec["video_duration"] = dur
            payload = parse_srt_bcc(WORK / vid / "full_bilingual_bili.srt")
            body = payload["body"]
            kept = []
            dropped = clamped = 0
            for cue in body:
                if dur and cue["from"] >= dur:
                    dropped += 1
                    continue
                if dur and cue["to"] > dur:
                    cue = dict(cue, to=round(dur - 0.05, 3))
                    clamped += 1
                kept.append(cue)
            payload["body"] = kept
            rec["cues"] = len(kept)
            rec["cues_dropped"] = dropped
            rec["cues_clamped"] = clamped
            code, body_txt = post_save(bvid, cid, payload)
            rec["save_code"] = code
            rec["save_body"] = body_txt
            reads, verified = verify_multi(aid, cid, reads=3, gap=12)
            rec["verify_reads"] = reads
            rec["verified"] = verified
            if code != 0 or not verified:
                ok = False
        except RuntimeError as e:
            rec["error"] = str(e)
            log["items"].append(rec); save_log(log)
            print(json.dumps(rec, ensure_ascii=False), flush=True)
            if "RISK" in str(e):
                sys.exit(3)
            ok = False
            continue
        log["items"].append(rec); save_log(log)
        print(json.dumps(rec, ensure_ascii=False), flush=True)
        time.sleep(6)

    for vid, bvid, aid, cid in RECHECK_ITEMS:
        rec = {"video_id": vid, "bvid": bvid, "aid": aid, "cid": cid,
               "attempt": 2, "mode": "recheck_then_reattach_if_absent",
               "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
        try:
            reads, verified = verify_multi(aid, cid, reads=4, gap=15)
            rec["recheck_reads"] = reads
            rec["verified_on_recheck"] = verified
            if not verified:
                payload = parse_srt_bcc(WORK / vid / "full_bilingual_bili.srt")
                rec["cues"] = len(payload["body"])
                code, body_txt = post_save(bvid, cid, payload)
                rec["save_code"] = code
                rec["save_body"] = body_txt
                reads2, verified = verify_multi(aid, cid, reads=4, gap=15)
                rec["verify_reads"] = reads2
                if code != 0:
                    verified = False
            rec["verified"] = verified
            if not rec["verified"]:
                ok = False
        except RuntimeError as e:
            rec["error"] = str(e)
            log["items"].append(rec); save_log(log)
            print(json.dumps(rec, ensure_ascii=False), flush=True)
            if "RISK" in str(e):
                sys.exit(3)
            ok = False
            continue
        log["items"].append(rec); save_log(log)
        print(json.dumps(rec, ensure_ascii=False), flush=True)
        time.sleep(6)
    sys.exit(0 if ok else 2)


if __name__ == "__main__":
    main()
