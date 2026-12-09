#!/usr/bin/env python3
"""Finish the 2026-12-05 in-window publish sequence (parent-assigned):
Step 1: Cave Bunker Part 2 (BV1cwk8zkEyy) - season add, subtitle attach,
        verify both, flip public, verify.
Step 2: Log Cabin (BV1uPkbzHE7e) - re-verify subtitle, flip public, verify.
Strictly sequential: Step 2 runs only if Step 1 fully verifies.
Log: window_finish_20261205_log.json
"""
import json, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work"
LOG_PATH = BASE / "window_finish_20261205_log.json"
sys.path.insert(0, str(BASE))

from subtitle_reattach_20261204 import parse_srt_bcc, subtitle_lans, risk_of
from subtitle_reattach_followup_20261204 import post_save, duration_of
import fix_season
import flip_public as fp

SEASON_ID = 5279352
LOG = {"steps": []}


def save_log():
    LOG_PATH.write_text(json.dumps(LOG, ensure_ascii=False, indent=1))


def note(step, data):
    rec = {"step": step, "ts": time.strftime("%Y-%m-%d %H:%M:%S"), **data}
    LOG["steps"].append(rec)
    save_log()
    print(json.dumps(rec, ensure_ascii=False), flush=True)


def find_archive(bvid):
    arch = fp.fetch_archives()
    for aid, (a, entry) in arch.items():
        if a.get("bvid") == bvid:
            return aid, a, entry
    return None, None, None


def season_of(aid):
    code, sid = fp.season_of(aid)
    return sid


def do_season_add(aid, cid, title, tag):
    before = season_of(aid)
    note(tag + "/season_before", {"season_id": before})
    if before == SEASON_ID:
        return True
    http, resp = fix_season.add_episode(aid, cid, title)
    note(tag + "/season_add", {"http": http, "resp": str(resp)[:300]})
    time.sleep(3)
    after = season_of(aid)
    note(tag + "/season_after", {"season_id": after})
    return after == SEASON_ID


def do_subtitle_attach(bvid, aid, cid, srt_path, tag):
    payload = parse_srt_bcc(srt_path)
    dur = duration_of(bvid)
    kept, clamped, dropped = [], 0, 0
    for cue in payload["body"]:
        if dur and cue["from"] >= dur:
            dropped += 1
            continue
        if dur and cue["to"] > dur:
            cue["to"] = round(dur - 0.05, 3)
            clamped += 1
        kept.append(cue)
    payload["body"] = kept
    note(tag + "/subtitle_prep", {"duration": dur, "cues": len(kept),
                                  "clamped": clamped, "dropped": dropped})
    code, text = post_save(bvid, cid, payload)
    note(tag + "/subtitle_save", {"code": code, "body": text[:200]})
    if code == 79022:
        # in-review trap is state -1; these archives are -50. Wait and retry once.
        print("79022 received; waiting 60s and retrying once", flush=True)
        time.sleep(60)
        code, text = post_save(bvid, cid, payload)
        note(tag + "/subtitle_save_retry", {"code": code, "body": text[:200]})
    if code != 0:
        return False
    return poll_subtitle(aid, cid, tag, timeout_s=300)


def poll_subtitle(aid, cid, tag, timeout_s=300):
    t0 = time.time()
    reads = 0
    while time.time() - t0 < timeout_s:
        reads += 1
        lans = subtitle_lans(aid, cid)
        has = any((x.get("lan") or "").startswith("zh") for x in lans)
        print(f"  {tag} subtitle read {reads}: {lans} has_zh={has}", flush=True)
        if has:
            note(tag + "/subtitle_verified", {"reads": reads, "lans": lans})
            return True
        time.sleep(30)
    note(tag + "/subtitle_not_listed", {"reads": reads})
    return False


def do_flip(aid, bvid, tag):
    arch_map = fp.fetch_archives()
    if aid not in arch_map:
        note(tag + "/flip_fail", {"error": "archive not found"})
        return False
    fake_log = {}
    rec = fp.do_flip(0, aid, bvid, arch_map, fake_log)
    note(tag + "/flip_edit", {"edit_code": rec.get("edit_code"),
                              "edit_message": rec.get("edit_message"),
                              "ok_flag": rec.get("ok"), "error": rec.get("error")})
    if rec.get("edit_code") != 0:
        return False
    time.sleep(5)
    aid2, a2, _ = find_archive(bvid)
    state = {"is_only_self": a2.get("is_only_self") if a2 else None,
             "state": a2.get("state") if a2 else None,
             "title": a2.get("title") if a2 else None}
    # pubdate via logged-in view API
    r = fp.s.get("https://api.bilibili.com/x/web-interface/view",
                 params={"bvid": bvid}, timeout=30)
    try:
        d = r.json().get("data") or {}
        pd = d.get("pubdate")
        state["pubdate_epoch"] = pd
        if pd:
            import datetime
            cst = datetime.timezone(datetime.timedelta(hours=8))
            state["pubdate_cst"] = datetime.datetime.fromtimestamp(pd, cst).strftime("%Y-%m-%d %H:%M:%S")
    except Exception as e:
        state["pubdate_error"] = str(e)
    ok = state["is_only_self"] == 0 and state["state"] == 0
    note(tag + "/flip_verify", {**state, "verified": ok})
    return ok


def main():
    # ---------- STEP 1: Part 2 ----------
    bvid2 = "BV1cwk8zkEyy"
    aid2, a2, _ = find_archive(bvid2)
    if not aid2:
        note("step1/abort", {"error": "Part 2 archive not found"})
        print("STUCK: Part 2 archive not found"); return 2
    view2 = fp.archive_view(aid2)
    vids2 = view2.get("videos") or []
    cid2 = vids2[0].get("cid") if vids2 else None
    note("step1/found", {"aid": aid2, "cid": cid2, "title": a2.get("title"),
                         "state": a2.get("state"), "is_only_self": a2.get("is_only_self")})
    if not do_season_add(aid2, cid2, a2.get("title"), "step1"):
        print("STUCK: season add failed for Part 2"); return 2
    ok_sub = do_subtitle_attach(bvid2, aid2, cid2,
                                WORK / "zO9phrcqzqE" / "full_bilingual_bili.srt", "step1")
    if not ok_sub:
        # one re-save attempt per the standing rule
        print("subtitle not listed after first save window; re-saving once", flush=True)
        ok_sub = do_subtitle_attach(bvid2, aid2, cid2,
                                    WORK / "zO9phrcqzqE" / "full_bilingual_bili.srt", "step1/resave")
    if not ok_sub:
        print("STUCK: subtitle attach/verify failed for Part 2"); return 2
    if not do_flip(aid2, bvid2, "step1"):
        print("STUCK: flip failed for Part 2"); return 2

    # ---------- STEP 2: Log Cabin ----------
    bvid1 = "BV1uPkbzHE7e"
    aid1, a1, _ = find_archive(bvid1)
    if not aid1:
        note("step2/abort", {"error": "Log Cabin archive not found"})
        print("STUCK: Log Cabin archive not found"); return 2
    view1 = fp.archive_view(aid1)
    vids1 = view1.get("videos") or []
    cid1 = vids1[0].get("cid") if vids1 else None
    note("step2/found", {"aid": aid1, "cid": cid1, "title": a1.get("title"),
                         "state": a1.get("state"), "is_only_self": a1.get("is_only_self")})
    s1 = season_of(aid1)
    note("step2/season_check", {"season_id": s1})
    if s1 != SEASON_ID:
        if not do_season_add(aid1, cid1, a1.get("title"), "step2"):
            print("STUCK: season add failed for Log Cabin"); return 2
    # re-verify subtitle lists (spaced reads)
    listed = False
    for i in range(3):
        lans = subtitle_lans(aid1, cid1)
        print(f"  step2 subtitle pre-check {i+1}: {lans}", flush=True)
        if any((x.get("lan") or "").startswith("zh") for x in lans):
            listed = True
            break
        time.sleep(30)
    note("step2/subtitle_precheck", {"listed": listed})
    if not listed:
        ok_sub = do_subtitle_attach(bvid1, aid1, cid1,
                                    WORK / "Zu2E9kQDFDg" / "full_bilingual_bili.srt", "step2")
        if not ok_sub:
            print("STUCK: Log Cabin subtitle re-attach failed"); return 2
    if not do_flip(aid1, bvid1, "step2"):
        print("STUCK: flip failed for Log Cabin"); return 2

    print("ALL DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
