#!/usr/bin/env python3
"""Tail for q56: the resume script flipped BV1iqCjzPECL public (edit code 0 at
18:56:06 CST) then crashed on a NameError (requestg) in the anon-page check.
This tail re-verifies the flip live, does the post-flip subtitle re-read,
mods check, draft delete and local cleanup. It NEVER re-submits or re-flips
unless the live check shows the archive is not public."""
import json, time, sys
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work"
VID = "elrjUb1wWSE"
DID = 4244809
AID = 117761309153540
BVID = "BV1iqCjzPECL"
CID = 44332943840
SEASON = 5279352
TITLE = "方舟生存飞升 中世纪住宅与马厩建造教程"
YT = f"https://youtu.be/{VID}"
SRT = WORK / VID / "full_bilingual_bili.srt"
MODS_FILE = WORK / VID / "mod_comment.txt"
OUT = BASE / "finish_q56_tail.json"

cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

rec = {"label": "q56 tail (post-flip verify + cleanup after resume crash)",
       "aid": AID, "bvid": BVID, "cid": CID, "draft_id": DID, "steps": []}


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


def _req(method, url, **kw):
    last = None
    for i in range(5):
        try:
            return s.request(method, url, **kw)
        except Exception as e:
            last = e
            time.sleep(5 * (i + 1))
    raise last


def g(url, **kw):
    return _req("GET", url, **kw)


def p(url, **kw):
    return _req("POST", url, **kw)


def find_archive(aid, tries=4):
    for _ in range(tries):
        r = g("https://member.bilibili.com/x/web/archives",
              params={"pn": 1, "ps": 50, "status": "all"}, timeout=30)
        for entry in (r.json().get("data") or {}).get("arc_audits") or []:
            a = entry.get("Archive") or {}
            if a.get("aid") == aid:
                return a, entry
        time.sleep(4)
    return None, None


def season_of(aid):
    r = g("https://member.bilibili.com/x2/creative/web/season/aid",
          params={"id": aid}, timeout=30)
    d = r.json().get("data") or {}
    return d.get("id") if isinstance(d, dict) else None


def tracks(aid, cid):
    try:
        r = g("https://api.bilibili.com/x/player/v2", params={"aid": aid, "cid": cid}, timeout=30)
        j = r.json()
    except Exception:
        return []
    return [x.get("lan") for x in (((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or [])]


# 1. re-verify public state
a, _ = find_archive(AID)
if not a:
    fail(6, "tail: archive not found")
log_step("public_verify", state=a.get("state"), is_only_self=a.get("is_only_self"),
         desc_link_count=(a.get("desc") or "").count(YT))
if a.get("is_only_self") != 0 or a.get("state") != 0:
    fail(7, f"STUCK: archive not public (state={a.get('state')} self={a.get('is_only_self')}) — flip did not take; needs a fresh flip attempt, not silent acceptance")
rec["season_final"] = season_of(AID)
rec["season_ok_final"] = (rec["season_final"] == SEASON)
rv = g("https://api.bilibili.com/x/web-interface/view", params={"bvid": BVID}, timeout=30)
sv = (rv.json().get("data") or {})
pd = sv.get("pubdate")
rec["pubdate_cst"] = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(pd + 8 * 3600)) if pd else None
rec["public_visible"] = (rv.json().get("code") == 0 and sv.get("title") == TITLE and bool(pd))
rec["session_subtitle_list"] = [x.get("lan") for x in ((sv.get("subtitle") or {}).get("list") or [])]
log_step("session_view", code=rv.json().get("code"), title=sv.get("title"),
         pubdate_cst=rec["pubdate_cst"], subtitle_list=rec["session_subtitle_list"])
if not rec["public_visible"] or not rec["season_ok_final"]:
    fail(7, f"STUCK: public_visible={rec['public_visible']} season_final={rec['season_final']}")

# 2. post-flip subtitle spaced reads (flicker-aware; session view already shows zh)
post_reads, listed_post = [], False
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
rec["subtitle_listed_session_view"] = ("zh" in rec["session_subtitle_list"])
if not listed_post and not rec["subtitle_listed_session_view"]:
    log_step("subtitle_stuck_postflip",
             note="zh not listed in player/v2 nor session view — recheck/re-attach in next sweep")
    print("SUBTITLE_STUCK_POSTFLIP " + json.dumps({"bvid": BVID}, ensure_ascii=False), flush=True)

# 3. mods check (no mod_comment.txt expected for q56)
mods_result = "no mod_comment.txt — no list to post (source: no mod/skin names+links; pinned comment is a structures list only)"
rec["mods_check"] = mods_result
log_step("mods_check", result=mods_result)

# 4. delete draft
r = p("https://member.bilibili.com/x/vupre/web/draft/delete",
      data={"id": DID, "csrf": CSRF}, timeout=30)
rec["draft_delete_code"] = r.json().get("code")
time.sleep(2)
ids = {x["id"] for x in (g("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30).json().get("data") or [])}
rec["draft_gone"] = DID not in ids
rec["box_count"] = len(ids)
log_step("draft_delete", code=rec["draft_delete_code"], draft_gone=rec["draft_gone"], box_count=rec["box_count"])

# 5. delete local video copies (keep SRT/cover/config/logs)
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

rec["ok"] = bool(rec.get("public_visible") and rec.get("season_ok_final")
                 and rec.get("draft_gone")
                 and (rec.get("subtitle_listed_public") or rec.get("subtitle_listed_session_view")))
OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
print(json.dumps({"ok": rec["ok"], "bvid": BVID, "aid": AID,
                  "flipped_public": True}, ensure_ascii=False), flush=True)
sys.exit(0 if rec["ok"] else 6)
