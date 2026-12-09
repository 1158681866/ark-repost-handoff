#!/usr/bin/env python3
"""Resume other-type #27 after finish_o27.py died at state polling (-30)
~5h after the 15:25 CST private submit (archive settled -50, SRT never
attached, never flipped). Does NOT re-submit and NEVER re-upload:
reads aid/bvid/cid from finish_o27_result.json, verifies season, attaches
bilingual SRT at -50, spaced player/v2 verify, flips public (anon-412
fallback via session view), full public verify, deletes draft + local video
copies, records mods verdict.
Prints FLIP_VERIFIED as soon as the flip verifies (notify immediately)."""
import json, re, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work"
VID = "nBRlNbMxvi8"
SEASON = 9718493
SECTION = 10903665
SRT = WORK / VID / "full_bilingual_bili.srt"
DURATION = 4231
TITLE = "方舟生存飞升 创世纪50个建家点"
YT = f"https://youtu.be/{VID}"
OUT = BASE / "finish_o27_result.json"
DID = 4238806

cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

rec = json.loads(OUT.read_text())
AID = rec["aid"]; BVID = rec["bvid"]; CID = rec["cid"]
assert AID and BVID and CID, f"missing ids in {OUT}"

def log_step(name, **kw):
    e = {"step": name, "ts": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())}
    e.update(kw); rec.setdefault("steps", []).append(e)
    OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    print(json.dumps(e, ensure_ascii=False), flush=True)

def fail(code, msg):
    rec["ok"] = False; rec["error"] = msg
    OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    print(json.dumps({"ok": False, "error": msg}, ensure_ascii=False), flush=True)
    sys.exit(code)

def risk(resp):
    if resp.status_code == 429: return "HTTP 429"
    try: j = resp.json()
    except Exception: return None
    code = j.get("code"); msg = str(j.get("message") or j.get("msg") or "")
    if code in (-412, -509): return f"code {code}: {msg}"
    for kw in ("验证码", "风控", "风险", "频繁"):
        if kw in msg: return f"risk keyword: {msg}"
    return None

def find_archive(aid, tries=4):
    for _ in range(tries):
        r = s.get("https://member.bilibili.com/x/web/archives",
                  params={"pn": 1, "ps": 50, "status": "all"}, timeout=30)
        sig = risk(r)
        if sig: fail(3, f"RISK on archives list: {sig}")
        for entry in (r.json().get("data") or {}).get("arc_audits") or []:
            a = entry.get("Archive") or {}
            if a.get("aid") == aid: return a, entry
        time.sleep(4)
    return None, None

def season_of(aid):
    r = s.get("https://member.bilibili.com/x2/creative/web/season/aid", params={"id": aid}, timeout=30)
    j = r.json(); d = j.get("data") or {}
    return d.get("id") if isinstance(d, dict) else None

def season_add(aid, cid):
    payload = {"sectionId": SECTION,
               "episodes": [{"title": TITLE, "aid": aid, "cid": cid,
                             "charging_pay": 0, "member_first": 0, "limited_free": False}]}
    r = s.post("https://member.bilibili.com/x2/creative/web/season/section/episodes/add",
               params={"csrf": CSRF}, json=payload, timeout=30)
    return r.json()

def tracks(aid, cid):
    try:
        r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": aid, "cid": cid}, timeout=30)
        j = r.json()
    except Exception:
        return []
    return [x.get("lan") for x in (((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or [])]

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

def attach_subtitle(clamp_end=None):
    payload = parse_srt_bcc(SRT, clamp_end)
    form = {"lan": "zh", "submit": "true", "csrf": CSRF, "sign": "false",
            "bvid": BVID, "type": "1", "oid": str(CID),
            "data": json.dumps(payload, ensure_ascii=False)}
    headers = {"Origin": "https://account.bilibili.com",
               "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={BVID}&cid={CID}"}
    r = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, headers=headers, timeout=90)
    sig = risk(r)
    if sig: fail(3, f"RISK on subtitle save: {sig}")
    j = r.json()
    return len(payload["body"]), j.get("code"), r.text[:300]

def archive_view(aid):
    r = s.get("https://member.bilibili.com/x/vupre/web/archive/view", params={"aid": aid}, timeout=30)
    sig = risk(r)
    if sig: fail(3, f"RISK on archive/view: {sig}")
    return r.json().get("data") or {}

log_step("resume_start", note="finish_o27.py died at state polling (-30) ~5h after the 15:25 CST private submit; archive settled -50, SRT never attached, never flipped — resuming, no re-submit, no re-upload")

# ---------- 0. confirm still private ----------
a, _ = find_archive(AID)
if not a: fail(6, "archive not found on resume")
log_step("resume_archive_check", is_only_self=a.get("is_only_self"), state=a.get("state"), state_desc=a.get("state_desc"))
if a.get("state") == -1:
    fail(7, "STUCK: archive state -1 (in review) — STOP, do not touch it")
ALREADY_PUBLIC = (a.get("is_only_self") == 0)
if ALREADY_PUBLIC:
    log_step("resume_already_public", state=a.get("state"),
             note="archive already public — skip flip, verify subtitles then cleanup")

# ---------- 1. season verify (add if missing) ----------
sid = season_of(AID)
log_step("season_check", season=sid)
if sid != SEASON:
    sj = season_add(AID, CID)
    log_step("season_add", code=sj.get("code"), message=sj.get("message"))
    time.sleep(3)
    sid = season_of(AID)
    log_step("season_recheck", season=sid)
    if sid != SEASON: fail(7, f"STUCK: season membership not {SEASON} after add (got {sid})")
rec["season_ok"] = True

# ---------- 2. poll to attachable state ----------
if ALREADY_PUBLIC:
    state = 0
    log_step("state_poll_skipped_already_public", state=0)
else:
    deadline = time.time() + 90 * 60
    state = None
    while time.time() < deadline:
        a, _ = find_archive(AID)
        if not a: fail(6, "archive not found while waiting for attachable state")
        state = a.get("state")
        log_step("state_poll", state=state, is_only_self=a.get("is_only_self"), state_desc=a.get("state_desc"))
        if state == -50 or (state == 0 and a.get("is_only_self") == 1): break
        if state in (-2, -3, -4, -6, -7, -8, -9, -10):
            fail(7, f"STUCK: archive in reject state {state} ({a.get('state_desc')})")
        time.sleep(60)
    else:
        fail(7, f"STUCK: archive never reached -50 (last state {state}) after 90 min")
rec["state_at_attach"] = state

# ---------- 3. attach subtitles ----------
cues, code, body = attach_subtitle()
log_step("subtitle_save", cues=cues, code=code, body=body[:200])
if code == 79014:
    cues, code, body = attach_subtitle(clamp_end=DURATION - 0.05)
    log_step("subtitle_save_clamped", cues=cues, code=code, body=body[:200])
if code == 79022:
    fail(7, f"STUCK: subtitle save 79022 at state {state} (video does not exist)")
if code != 0:
    fail(6, f"subtitle save failed code={code} body={body[:200]}")
rec["subtitle_save_code"] = code
rec["subtitle_cues"] = cues

# ---------- 4. spaced player/v2 verification ----------
listed = False
reads = []
for i in range(10):
    lans = tracks(AID, CID)
    reads.append(lans)
    log_step("subtitle_read", n=i + 1, tracks=lans)
    if any(str(x).startswith("zh") for x in lans if x):
        listed = True; break
    time.sleep(30)
if not listed:
    cues, code, body = attach_subtitle()
    log_step("subtitle_reattach", cues=cues, code=code, body=body[:200])
    if code != 0: fail(7, f"STUCK: subtitle re-attach failed code={code}")
    for i in range(10):
        lans = tracks(AID, CID)
        reads.append(lans)
        log_step("subtitle_read_retry", n=i + 1, tracks=lans)
        if any(str(x).startswith("zh") for x in lans if x):
            listed = True; break
        time.sleep(30)
rec["subtitle_listed_preflip"] = listed
rec["subtitle_reads"] = reads
if not listed:
    fail(7, "STUCK: zh track never listed after attach + re-attach (~10 min spaced reads)")

# ---------- 5. FLIP public (skip if already public) ----------
if ALREADY_PUBLIC:
    log_step("flip_skipped_already_public")
    a, _ = find_archive(AID)
    if not a: fail(6, "archive not found on already-public re-read")
    rec["public_state"] = a.get("state")
    rec["public_is_only_self"] = a.get("is_only_self")
    rec["season_final"] = season_of(AID)
    rec["season_ok_final"] = (rec["season_final"] == SEASON)
    rec["desc_link_count_final"] = (a.get("desc") or "").count(YT)
    anon_r = requests.get(f"https://www.bilibili.com/video/{BVID}",
                          headers={"User-Agent": UA["User-Agent"]}, timeout=30)
    m = re.search(r"<title[^>]*>(.*?)</title>", anon_r.text)
    page_title = m.group(1) if m else ""
    rec["public_visible"] = TITLE in page_title
    rec["anon_page_title"] = page_title[:80]
    rec["anon_page_http"] = anon_r.status_code
    rv = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": BVID}, timeout=30)
    rvj = rv.json(); pd = (rvj.get("data") or {}).get("pubdate")
    rec["pubdate_cst"] = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(pd + 8*3600)) if pd else None
    if not rec["public_visible"] and anon_r.status_code == 412:
        sv = (rvj.get("data") or {})
        rec["public_visible"] = (rvj.get("code") == 0 and sv.get("title") == TITLE and bool(pd))
        rec["public_visible_via"] = "session_view_412_fallback"
else:
    a, _ = find_archive(AID)
    if not a or a.get("is_only_self") != 1:
        fail(6, f"pre-flip check failed: is_only_self={a.get('is_only_self') if a else None}")
    view = archive_view(AID)
    vids = view.get("videos") or []
    if not vids: fail(6, "archive/view returned no videos — cannot build edit payload")
    v0 = vids[0]
    if v0.get("cid") != CID:
        fail(6, f"cid mismatch view={v0.get('cid')} archive={CID}")
    payload = {"aid": AID, "bvid": BVID, "title": a.get("title"), "tid": a.get("tid"),
               "desc": a.get("desc"), "tag": a.get("tag"), "cover": a.get("cover"),
               "copyright": a.get("copyright"), "no_reprint": a.get("no_reprint"),
               "source": a.get("source"), "is_only_self": 0, "season_id": SEASON,
               "subtitle": {"open": 0},
               "videos": [{"title": a.get("title"), "desc": "",
                           "filename": v0.get("filename"), "cid": v0.get("cid")}]}
    edit_code = None
    for attempt in (1, 2):
        r = s.post("https://member.bilibili.com/x/vu/web/edit",
                   params={"t": int(time.time()*1000), "csrf": CSRF}, json=payload, timeout=60)
        sig = risk(r)
        if sig: fail(3, f"RISK on flip edit: {sig}")
        j = r.json()
        edit_code = j.get("code")
        log_step("flip_edit", code=edit_code, message=j.get("message"), body=r.text[:200])
        if edit_code == 21070 and attempt == 1:
            time.sleep(70); continue
        break
    if edit_code != 0:
        fail(6, f"flip edit failed code={edit_code}")
    time.sleep(6)
    a, _ = find_archive(AID)
    if not a: fail(6, "archive not found on post-flip re-read")
    rec["public_state"] = a.get("state")
    rec["public_is_only_self"] = a.get("is_only_self")
    rec["season_final"] = season_of(AID)
    rec["season_ok_final"] = (rec["season_final"] == SEASON)
    rec["desc_link_count_final"] = (a.get("desc") or "").count(YT)
    anon_r = requests.get(f"https://www.bilibili.com/video/{BVID}",
                          headers={"User-Agent": UA["User-Agent"]}, timeout=30)
    m = re.search(r"<title[^>]*>(.*?)</title>", anon_r.text)
    page_title = m.group(1) if m else ""
    rec["public_visible"] = TITLE in page_title
    rec["anon_page_title"] = page_title[:80]
    rec["anon_page_http"] = anon_r.status_code
    rv = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": BVID}, timeout=30)
    rvj = rv.json(); pd = (rvj.get("data") or {}).get("pubdate")
    rec["pubdate_cst"] = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(pd + 8*3600)) if pd else None
    # ANON-412 FALLBACK (skill hard rule 2026-12-09): anon www page 412s from this VM.
    if not rec["public_visible"] and anon_r.status_code == 412:
        sv = (rvj.get("data") or {})
        rec["public_visible"] = (rvj.get("code") == 0 and sv.get("title") == TITLE and bool(pd))
        rec["public_visible_via"] = "session_view_412_fallback"
# FLIP VERIFY FIRST: notification goes out immediately, never gated on subtitle rechecks.
if a.get("is_only_self") != 0 or not rec["public_visible"]:
    fail(6, f"FLIP VERIFY FAIL: is_only_self={a.get('is_only_self')} visible={rec['public_visible']}")
if not rec["season_ok_final"]:
    fail(7, f"STUCK: season after flip = {rec['season_final']} != {SEASON}")
if rec["desc_link_count_final"] != 1:
    fail(7, f"STUCK: desc link count after flip = {rec['desc_link_count_final']}")
rec["flipped_public"] = True
log_step("flip_verified_notify_now", bvid=BVID, title=TITLE,
         pubdate_cst=rec.get("pubdate_cst"), season=rec.get("season_final"))
print("FLIP_VERIFIED " + json.dumps({"bvid": BVID, "title": TITLE,
      "pubdate_cst": rec.get("pubdate_cst")}, ensure_ascii=False), flush=True)
# spaced subtitle re-read post-flip (separate follow-up)
post_reads = []
listed_post = False
for i in range(6):
    lans = tracks(AID, CID)
    post_reads.append(lans)
    log_step("subtitle_read_public", n=i + 1, tracks=lans)
    if any(str(x).startswith("zh") for x in lans if x):
        listed_post = True; break
    time.sleep(30)
rec["subtitle_reads_public"] = post_reads
rec["subtitle_listed_public"] = listed_post
if not listed_post:
    fail(7, "STUCK: zh track not listed post-flip (was listed pre-flip)")

# ---------- 6. mod/skin pinned comment ----------
rec["mods_check"] = ("no mod/skin list — prep verdict work/nBRlNbMxvi8/mods_note.txt: "
                  "source desc has membership/Nitrado links + chapters only; no Etholdir pinned "
                  "comment and no mod list in fetched comments — no comment posted")
log_step("mods_check", result=rec["mods_check"])

# ---------- 7. delete draft ----------
r = s.post("https://member.bilibili.com/x/vupre/web/draft/delete",
           data={"id": DID, "csrf": CSRF}, timeout=30)
rec["draft_delete_code"] = r.json().get("code")
time.sleep(2)
rr = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
ids = {x["id"] for x in (rr.json().get("data") or [])}
rec["draft_gone"] = DID not in ids
rec["box_count"] = len(ids)

# ---------- 8. delete local video copies (keep SRT/cover/config/logs) ----------
import os
deleted = []
for name in ("video_only.mp4", "video_bilibili.mp4", "f401.mp4",
             "audio140.m4a", "audio251.opus", "audio140_ARABIC_dub.m4a.bak"):
    fp = WORK / VID / name
    if fp.exists():
        fp.unlink(); deleted.append(name)
for i in range(1, 9):
    for ext in ("bin", "part", "tmp"):
        fp = WORK / VID / f"seg_{i}.{ext}"
        if fp.exists():
            fp.unlink(); deleted.append(fp.name)
    for j in range(1, 5):
        fp = WORK / VID / f"seg_{i}_fix_{j}.tmp"
        if fp.exists():
            fp.unlink(); deleted.append(fp.name)
rec["local_video_deleted"] = deleted

rec["ok"] = bool(rec.get("flipped_public") and rec.get("season_ok_final")
                 and rec.get("subtitle_listed_public") and rec.get("draft_gone")
                 and rec.get("desc_link_count_final") == 1)
OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
print(json.dumps({"ok": rec["ok"], "bvid": BVID, "aid": AID,
                  "flipped_public": True}, ensure_ascii=False), flush=True)
sys.exit(0 if rec["ok"] else 6)
