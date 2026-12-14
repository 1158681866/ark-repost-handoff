#!/usr/bin/env python3
"""Finish o32 TAIL (runs AFTER the per-publish notification is sent):
post-flip subtitle re-read (separate follow-up, flicker-aware) ->
delete draft 4248276 (only after public verify) -> delete local video
copies if any remain (prep already deleted both + segments; verify none
remain; keep SRTs, cover, config, logs).
NO mods step: mods_note.txt verified — source lists no mods/skins.
Reads finish_o32_run.json written by finish_o32_run.py; requires
flipped_public == True before doing anything.
Exit 7 = stuck gate, exit 3 = risk signal."""
import json, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work"
VID = "i3_AMJhy1UA"
DID = 4248276
SEASON = 9718493
AID = 117765872615887
BVID = "BV1pcC4zzE5j"
CID = 44353848823
OUT = BASE / "finish_o32_run.json"
TITLE = "方舟生存飞升 星耀120个PVE建家点大全"

cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

rec = json.loads(OUT.read_text())
if not rec.get("flipped_public"):
    print(json.dumps({"ok": False, "error": "tail refuses to run: flipped_public not set in finish_o32_run.json"}, ensure_ascii=False), flush=True)
    sys.exit(7)


def log_step(name, **kw):
    e = {"step": name, "ts": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())}
    e.update(kw)
    rec["steps"].append(e)
    OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    print(json.dumps(e, ensure_ascii=False), flush=True)


def fail(code, msg):
    rec["ok"] = False
    rec["error"] = msg
    OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    print(json.dumps({"ok": False, "error": msg}, ensure_ascii=False), flush=True)
    sys.exit(code)


def risk(resp):
    if resp.status_code == 429:
        return "HTTP 429"
    try:
        j = resp.json()
    except Exception:
        return None
    code = j.get("code")
    msg = str(j.get("message") or j.get("msg") or "")
    if code in (-412, -509):
        return f"code {code}: {msg}"
    for kw in ("验证码", "风控", "风险", "频繁"):
        if kw in msg:
            return f"risk keyword: {msg}"
    return None


def draft_list():
    r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
    sig = risk(r)
    if sig:
        fail(3, f"RISK on draft/list: {sig}")
    return r.json().get("data") or []


def tracks(aid, cid):
    try:
        r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": aid, "cid": cid}, timeout=30)
        j = r.json()
    except Exception:
        return []
    return [x.get("lan") for x in (((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or [])]


# ---------- post-flip subtitle re-read (SEPARATE follow-up) ----------
post_reads = []
listed_post = False
for i in range(6):
    lans = tracks(AID, CID)
    post_reads.append(lans)
    log_step("subtitle_read_public", n=i + 1, tracks=lans)
    if any(str(x).startswith("zh") for x in lans if x):
        listed_post = True
        break
    time.sleep(30)
rec["subtitle_reads_public"] = post_reads
rec["subtitle_listed_public"] = listed_post
if not listed_post:
    log_step("subtitle_stuck_postflip",
             note="zh track not listed post-flip (was listed pre-flip) — recheck/re-attach in midday sweep")
    print("SUBTITLE_STUCK_POSTFLIP " + json.dumps({"bvid": BVID}, ensure_ascii=False), flush=True)

# ---------- delete draft ----------
r = s.post("https://member.bilibili.com/x/vupre/web/draft/delete",
           data={"id": DID, "csrf": CSRF}, timeout=30)
rec["draft_delete_code"] = r.json().get("code")
time.sleep(2)
ids = {x["id"] for x in draft_list()}
rec["draft_gone"] = DID not in ids
rec["box_count"] = len(ids)
log_step("draft_delete", code=rec["draft_delete_code"], gone=rec["draft_gone"], box_count=rec["box_count"])

# ---------- delete local video copies if any remain ----------
deleted = []
for name in ("video_src.mp4", "video_bilibili.mp4"):
    fp = WORK / VID / name
    if fp.exists():
        fp.unlink(); deleted.append(name)
for fp in sorted((WORK / VID).glob("chunk_*.bin")):
    fp.unlink(); deleted.append(fp.name)
for fp in sorted((WORK / VID).glob("chunk_*.part")):
    fp.unlink(); deleted.append(fp.name)
rec["local_video_deleted"] = deleted
log_step("local_cleanup", deleted=deleted)

rec["ok"] = bool(rec.get("flipped_public") and rec.get("season_ok_final")
                 and rec.get("draft_gone")
                 and rec.get("desc_link_count_final") == 1
                 and rec.get("subtitle_listed_public"))
OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
print(json.dumps({"ok": rec["ok"], "bvid": BVID, "aid": AID,
                  "flipped_public": True, "subtitle_listed_public": listed_post,
                  "draft_gone": rec.get("draft_gone")}, ensure_ascii=False), flush=True)
sys.exit(0 if rec["ok"] else 6)
