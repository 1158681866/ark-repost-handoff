#!/usr/bin/env python3
"""Finish follow-up Dragontopia Launch Trailer 【4K】: re-verify draft -> private submit (x/vu/web/add) -> season verify
-> poll to attachable state (-50/0) -> NO subtitles (LO: publish directly, no SRT) -> flip public -> full public verify -> delete draft
+ delete local video copies. NEVER re-uploads or duplicate-submits.
Generated from finish_cliffans_run.py (no-subtitle, no-collection follow-up template).
Exit 7 = stuck gate (report at once), exit 3 = risk signal.
Logs incrementally to finish_dragontopia_launch_run.json."""
import json, re, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work"
VID = "OSDfokjc-DA"
DID = int((WORK / VID / "draft_id.txt").read_text().strip())
SEASON = 0
SECTION = None
SRT = WORK / VID / "full_bilingual_bili.srt"
DURATION = 217.1
OUT = BASE / "finish_dragontopia_launch_run.json"
TITLE = "方舟生存飞升 龙托邦发售预告【4K】"
YT = f"https://youtu.be/{VID}"
CID_DRAFT = 44353785776
HAS_SRT = False
MODS_FILE = WORK / VID / "mod_comment.txt"

cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
MY_MID = 3037486
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

rec = {"label": "follow-up Dragontopia Launch Trailer 【4K】 (FULL FLOW incl. flip)", "draft_id": DID, "video_id": VID,
       "season_id": SEASON, "steps": []}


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


def draft_view(did):
    r = s.get("https://member.bilibili.com/x/vupre/web/draft/view", params={"id": did}, timeout=30)
    d = r.json().get("data") or {}
    if not d:
        fail(6, f"draft/view empty for {did}: {r.text[:200]}")
    return d


def find_archive(aid, tries=4):
    for _ in range(tries):
        r = s.get("https://member.bilibili.com/x/web/archives",
                  params={"pn": 1, "ps": 50, "status": "all"}, timeout=30)
        sig = risk(r)
        if sig:
            fail(3, f"RISK on archives list: {sig}")
        for entry in (r.json().get("data") or {}).get("arc_audits") or []:
            a = entry.get("Archive") or {}
            if a.get("aid") == aid:
                return a, entry
        time.sleep(4)
    return None, None


def find_archive_by_cid(cid):
    for pn in (1, 2, 3, 4):
        r = s.get("https://member.bilibili.com/x/web/archives",
                  params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
        sig = risk(r)
        if sig:
            fail(3, f"RISK on archives list: {sig}")
        for entry in (r.json().get("data") or {}).get("arc_audits") or []:
            a = entry.get("Archive") or {}
            if cid in (entry.get("cid_list") or []) or a.get("title") == TITLE:
                return a, entry
    return None, None


def latest_submit_age():
    newest = 0
    r = s.get("https://member.bilibili.com/x/web/archives",
              params={"pn": 1, "ps": 50, "status": "all"}, timeout=30)
    for entry in (r.json().get("data") or {}).get("arc_audits") or []:
        a = entry.get("Archive") or {}
        ct = a.get("ctime") or 0
        if ct > newest:
            newest = ct
    return (time.time() - newest) if newest else 9999


def season_of(aid):
    r = s.get("https://member.bilibili.com/x2/creative/web/season/aid",
              params={"id": aid}, timeout=30)
    j = r.json()
    d = j.get("data") or {}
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
    if clamp_end is not None and body and body[-1]["to"] > clamp_end:
        body[-1]["to"] = round(clamp_end, 3)
    return {"font_size": 0.4, "font_color": "#FFFFFF", "background_alpha": 0.5,
            "background_color": "#000000", "Stroke": "none", "body": body}


def attach_subtitle(bvid, cid, clamp_end=None):
    payload = parse_srt_bcc(SRT, clamp_end)
    form = {"lan": "zh", "submit": "true", "csrf": CSRF, "sign": "false",
            "bvid": bvid, "type": "1", "oid": str(cid),
            "data": json.dumps(payload, ensure_ascii=False)}
    headers = {"Origin": "https://account.bilibili.com",
               "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={bvid}&cid={cid}"}
    r = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, headers=headers, timeout=90)
    sig = risk(r)
    if sig:
        fail(3, f"RISK on subtitle save: {sig}")
    j = r.json()
    return len(payload["body"]), j.get("code"), r.text[:300]


# ---------- 1. re-verify draft (expiry check) ----------
drafts = draft_list()
mine = [d for d in drafts if d["id"] == DID]
log_step("draft_list", box_count=len(drafts), found=bool(mine),
         validate=mine[0].get("validate") if mine else None)
if not mine:
    fail(7, "STUCK: draft not in draft list (deleted or expired shell?)")
if not mine[0].get("validate"):
    fail(7, "STUCK: draft validate=False — video behind draft EXPIRED. "
            "Needs re-download + re-upload; do not submit.")
d = draft_view(DID)
log_step("draft_view", tid=d.get("tid"), season_id=d.get("season_id"),
         cover=d.get("cover"), title=d.get("title"),
         desc_link_count=(d.get("desc") or "").count(YT),
         source=d.get("source"))
if d.get("tid") != 65:
    fail(7, f"STUCK: draft tid wrong: {d.get('tid')}")
if SEASON:
    if d.get("season_id") != SEASON:
        fail(7, f"STUCK: draft season_id {d.get('season_id')} != {SEASON}")
else:
    if d.get("season_id") not in (0, None):
        fail(7, f"STUCK: follow-up draft season_id should be 0, got {d.get('season_id')}")
if (d.get("desc") or "").count(YT) != 1:
    fail(7, f"STUCK: draft desc link count {(d.get('desc') or '').count(YT)} != 1")
rec["draft_cover"] = d.get("cover")

# ---------- duplicate-submit guard ----------
a_dup, _ = find_archive_by_cid(CID_DRAFT) if CID_DRAFT else (None, None)
if a_dup:
    fail(7, f"STUCK: archive already exists for this cid/title: aid={a_dup.get('aid')} "
            f"bvid={a_dup.get('bvid')} state={a_dup.get('state')}. NOT duplicate-submitting.")

# ---------- 2. cross-line spacing: >=65s since latest submit ----------
age = latest_submit_age()
log_step("spacing_check", seconds_since_latest_submit=round(age, 1))
if age < 75:
    wait = 75 - age
    log_step("spacing_wait", seconds=round(wait, 1))
    time.sleep(wait)

# ---------- 3. private submit ----------
source = d.get("source") or YT
payload = {k: v for k, v in d.items() if k != "mid"}
payload["id"] = DID
payload["is_only_self"] = 1
if not SEASON:
    payload.pop("season_id", None)
desc = d.get("desc") or ""
if desc.startswith(source + "\n"):
    payload["desc"] = desc[len(source) + 1:]
submit_code = None
for attempt in (1, 2):
    r = s.post("https://member.bilibili.com/x/vu/web/add",
               params={"t": int(time.time() * 1000), "csrf": CSRF}, json=payload, timeout=120)
    sig = risk(r)
    if sig:
        fail(3, f"RISK on submit: {sig}")
    j = r.json()
    submit_code = j.get("code")
    if submit_code == 21070 and attempt == 1:
        log_step("submit_21070_retry")
        time.sleep(65)
        continue
    break
log_step("submit", code=submit_code, message=j.get("message"), body=r.text[:300])
if submit_code != 0:
    fail(6, f"submit failed code={submit_code} msg={j.get('message')} body={r.text[:400]}")
data = j.get("data") or {}
AID = data.get("aid"); BVID = data.get("bvid")
rec["aid"] = AID; rec["bvid"] = BVID
if not AID or not BVID:
    fail(6, f"submit code 0 but no aid/bvid in data: {r.text[:300]}")
time.sleep(4)
a, entry = find_archive(AID)
if not a:
    fail(6, f"archive {AID} not found in upload-manager list after submit")
cid_list = entry.get("cid_list") or []
CID = cid_list[0] if cid_list else None
rec["cid"] = CID
log_step("archive_verify", is_only_self=a.get("is_only_self"), state=a.get("state"),
         state_desc=a.get("state_desc"), tid=a.get("tid"),
         desc_link_count=(a.get("desc") or "").count(YT), cid=CID)
if a.get("is_only_self") != 1:
    fail(6, f"PRIVACY GATE FAIL: is_only_self={a.get('is_only_self')} aid={AID} bvid={BVID}")
anon = requests.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": BVID},
                    headers={"User-Agent": UA["User-Agent"]}, timeout=30)
try:
    anon_j = anon.json()
    rec["anon_code_private"] = anon_j.get("code")
except Exception:
    rec["anon_code_private"] = None
    rec["anon_private_raw"] = anon.text[:120]
if rec["anon_code_private"] == 0:
    fail(6, f"PRIVACY GATE FAIL: anonymous view returned code 0 for {BVID}")
if (a.get("desc") or "").count(YT) != 1:
    fail(7, f"STUCK: stored desc link count {(a.get('desc') or '').count(YT)} != 1")
rec["private_confirmed"] = True

# ---------- 4. season verify (add if omitted) ----------
if SEASON:
    sid = season_of(AID)
    log_step("season_check", season=sid)
    if sid != SEASON:
        sj = season_add(AID, CID)
        log_step("season_add", code=sj.get("code"), message=sj.get("message"), body=json.dumps(sj, ensure_ascii=False)[:300])
        time.sleep(3)
        sid = season_of(AID)
        log_step("season_recheck", season=sid)
        if sid != SEASON:
            fail(7, f"STUCK: season membership not {SEASON} after add (got {sid})")
    rec["season_ok"] = True
else:
    sid = season_of(AID)
    log_step("season_check_no_collection", season=sid)
    rec["season_ok"] = True

# ---------- 5. poll to attachable state ----------
deadline = time.time() + 2 * 3600
state = None
while time.time() < deadline:
    a, _ = find_archive(AID)
    if not a:
        fail(6, "archive not found while waiting for attachable state")
    state = a.get("state")
    log_step("state_poll", state=state, is_only_self=a.get("is_only_self"),
             state_desc=a.get("state_desc"))
    if state == -50 or (state == 0 and a.get("is_only_self") == 1):
        break
    if state in (-2, -3, -4, -6, -7, -8, -9, -10):
        fail(7, f"STUCK: archive in reject state {state} ({a.get('state_desc')})")
    time.sleep(60)
else:
    fail(7, f"STUCK: archive never reached -50 (last state {state}) after 2h")
rec["state_at_attach"] = state

# ---------- 6-7. SUBTITLES ----------
if HAS_SRT:
    cues, code, body = attach_subtitle(BVID, CID)
    log_step("subtitle_save", cues=cues, code=code, body=body[:200])
    if code == 79014:
        cues, code, body = attach_subtitle(BVID, CID, clamp_end=DURATION - 0.05)
        log_step("subtitle_save_clamped", cues=cues, code=code, body=body[:200])
    if code == 79022:
        fail(7, f"STUCK: subtitle save 79022 at state {state} (video does not exist)")
    if code != 0:
        fail(6, f"subtitle save failed code={code} body={body[:200]}")
    rec["subtitle_save_code"] = code
    rec["subtitle_cues"] = cues
    listed = False
    reads = []
    for i in range(10):
        lans = tracks(AID, CID)
        reads.append(lans)
        log_step("subtitle_read", n=i + 1, tracks=lans)
        if any(str(x).startswith("zh") for x in lans if x):
            listed = True
            break
        time.sleep(30)
    if not listed:
        cues, code, body = attach_subtitle(BVID, CID)
        log_step("subtitle_reattach", cues=cues, code=code, body=body[:200])
        if code != 0:
            fail(7, f"STUCK: subtitle re-attach failed code={code}")
        for i in range(10):
            lans = tracks(AID, CID)
            reads.append(lans)
            log_step("subtitle_read_retry", n=i + 1, tracks=lans)
            if any(str(x).startswith("zh") for x in lans if x):
                listed = True
                break
            time.sleep(30)
    rec["subtitle_listed_preflip"] = listed
    rec["subtitle_reads"] = reads
    if not listed:
        fail(7, "STUCK: zh track never listed after attach + re-attach (~10 min spaced reads)")
else:
    rec["music_only"] = True
    rec["subtitle_listed_preflip"] = None
    log_step("subtitles_music_only", cues=0, note="no speech; no manual track")

# ---------- 8. FLIP public + full public verify ----------
def archive_view(aid):
    r = s.get("https://member.bilibili.com/x/vupre/web/archive/view",
              params={"aid": aid}, timeout=30)
    sig = risk(r)
    if sig:
        fail(3, f"RISK on archive/view: {sig}")
    return r.json().get("data") or {}

a, _ = find_archive(AID)
if not a or a.get("is_only_self") != 1:
    fail(6, f"pre-flip check failed: is_only_self={a.get('is_only_self') if a else None}")
view = archive_view(AID)
vids = view.get("videos") or []
if not vids:
    fail(6, "archive/view returned no videos — cannot build edit payload")
v0 = vids[0]
if v0.get("cid") != CID:
    fail(6, f"cid mismatch view={v0.get('cid')} archive={CID}")
flip_season = SEASON if SEASON else (a.get("season_id") or 0)
payload = {"aid": AID, "bvid": BVID, "title": a.get("title"), "tid": a.get("tid"),
           "desc": a.get("desc"), "tag": a.get("tag"), "cover": a.get("cover"),
           "copyright": a.get("copyright"), "no_reprint": a.get("no_reprint"),
           "source": a.get("source"), "is_only_self": 0, "season_id": flip_season,
           "subtitle": {"open": 0},
           "videos": [{"title": a.get("title"), "desc": "",
                       "filename": v0.get("filename"), "cid": v0.get("cid")}]}
edit_code = None
for attempt in (1, 2):
    r = s.post("https://member.bilibili.com/x/vu/web/edit",
               params={"t": int(time.time() * 1000), "csrf": CSRF},
               json=payload, timeout=60)
    sig = risk(r)
    if sig:
        fail(3, f"RISK on flip edit: {sig}")
    j = r.json()
    edit_code = j.get("code")
    log_step("flip_edit", code=edit_code, message=j.get("message"), body=r.text[:200])
    if edit_code == 21070 and attempt == 1:
        time.sleep(70)
        continue
    break
if edit_code != 0:
    fail(6, f"flip edit failed code={edit_code}")
time.sleep(6)
a, _ = find_archive(AID)
if not a:
    fail(6, "archive not found on post-flip re-read")
rec["public_state"] = a.get("state")
rec["public_is_only_self"] = a.get("is_only_self")
rec["season_final"] = season_of(AID)
if SEASON:
    rec["season_ok_final"] = (rec["season_final"] == SEASON)
else:
    rec["season_ok_final"] = rec["season_final"] in (None, 0)
rec["desc_link_count_final"] = (a.get("desc") or "").count(YT)
anon_r = requests.get(f"https://www.bilibili.com/video/{BVID}",
                      headers={"User-Agent": UA["User-Agent"]}, timeout=30)
m = re.search(r"<title[^>]*>(.*?)</title>", anon_r.text)
page_title = m.group(1) if m else ""
rec["public_visible"] = TITLE in page_title
rec["anon_page_title"] = page_title[:80]
rv = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": BVID}, timeout=30)
pd = (rv.json().get("data") or {}).get("pubdate")
rec["pubdate_cst"] = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(pd + 8 * 3600)) if pd else None
# ANON-412 FALLBACK (skill hard rule 2026-12-09): the anon www page returns 412
# from this VM, so a False public_visible from it proves nothing. Fall back to
# the logged-in session view: code 0 + title match + pubdate.
if not rec["public_visible"] and anon_r.status_code == 412:
    sv = (rv.json().get("data") or {})
    rec["public_visible"] = (rv.json().get("code") == 0 and sv.get("title") == TITLE and bool(pd))
    rec["public_visible_via"] = "session_view_412_fallback"
# FLIP VERIFY FIRST: notification goes out immediately after flip verification,
# never gated on subtitle rechecks (hard rule 2026-12-08).
if a.get("is_only_self") != 0 or not rec["public_visible"]:
    fail(6, f"FLIP VERIFY FAIL: is_only_self={a.get('is_only_self')} visible={rec['public_visible']}")
if not rec["season_ok_final"]:
    fail(7, f"STUCK: season after flip = {rec['season_final']} != {SEASON}")
if rec["desc_link_count_final"] != 1:
    fail(7, f"STUCK: desc link count after flip = {rec['desc_link_count_final']}")
rec["flipped_public"] = True
rec["submitted_ts"] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
log_step("flip_verified_notify_now", bvid=BVID, title=TITLE,
         pubdate_cst=rec.get("pubdate_cst"), season=rec.get("season_final"))
print("FLIP_VERIFIED " + json.dumps({"bvid": BVID, "title": TITLE,
      "pubdate_cst": rec.get("pubdate_cst")}, ensure_ascii=False), flush=True)
# Post-flip subtitle re-read (SEPARATE follow-up, flicker-aware). A miss here
# is recorded and reported separately — it never swallows the notification
# above and never aborts the cleanup below.
if HAS_SRT:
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
else:
    rec["subtitle_reads_public"] = []
    rec["subtitle_listed_public"] = None
    log_step("subtitle_read_public_skipped", reason="music-only: no manual track expected")

# ---------- 8b. mod/skin pinned comment (LO 2026-12-08; in finish script) ----------
mods_result = "no mod_comment.txt — no list to post"
if MODS_FILE.exists():
    comment_text = MODS_FILE.read_text(encoding="utf-8").strip()
    if comment_text:
        try:
            rj = s.get("https://api.bilibili.com/x/v2/reply/main",
                       params={"oid": AID, "type": 1, "mode": 3, "ps": 20, "pn": 1}, timeout=30).json()
            dd = rj.get("data") or {}
            top_upper = ((dd.get("top") or {}).get("upper")) or None
            if top_upper:
                mods_result = f"skip: pinned comment already present rpid={top_upper.get('rpid')}"
            else:
                rr = s.post("https://api.bilibili.com/x/v2/reply/add",
                            data={"oid": AID, "type": 1, "message": comment_text, "plat": 1, "csrf": CSRF},
                            timeout=30)
                jj = rr.json()
                if jj.get("code") in (-412, -509, -503, 12015) or "频繁" in (jj.get("message") or ""):
                    mods_result = f"RISK STOP on post: {jj}"
                elif jj.get("code") != 0:
                    mods_result = f"post failed code={jj.get('code')} msg={jj.get('message')}"
                else:
                    rpid = (jj.get("data") or {}).get("rpid")
                    time.sleep(3)
                    pr = s.post("https://api.bilibili.com/x/v2/reply/top",
                                data={"oid": AID, "type": 1, "rpid": rpid, "action": 1, "csrf": CSRF}, timeout=30)
                    pj = pr.json()
                    time.sleep(3)
                    vj = s.get("https://api.bilibili.com/x/v2/reply/main",
                               params={"oid": AID, "type": 1, "mode": 3, "ps": 20, "pn": 1}, timeout=30).json()
                    tu = (((vj.get("data") or {}).get("top") or {}).get("upper")) or {}
                    if tu.get("rpid") == rpid:
                        mods_result = f"posted+pinned+verified rpid={rpid}"
                    else:
                        mods_result = f"posted rpid={rpid} pin_code={pj.get('code')} NOT VERIFIED in top"
        except Exception as e:
            mods_result = f"mods step exception: {e}"
rec["mods_check"] = mods_result
log_step("mods_check", result=mods_result)

# ---------- 9. delete draft ----------
r = s.post("https://member.bilibili.com/x/vupre/web/draft/delete",
           data={"id": DID, "csrf": CSRF}, timeout=30)
rec["draft_delete_code"] = r.json().get("code")
time.sleep(2)
ids = {x["id"] for x in draft_list()}
rec["draft_gone"] = DID not in ids
rec["box_count"] = len(ids)

# ---------- 10. delete local video copies (keep SRT/cover/config/logs) ----------
deleted = []
for name in ("f401.mp4", "video_bilibili.mp4"):
    fp = WORK / VID / name
    if fp.exists():
        fp.unlink(); deleted.append(name)
for fp in sorted((WORK / VID).glob("chunk_*.bin")):
    fp.unlink(); deleted.append(fp.name)
for fp in sorted((WORK / VID).glob("chunk_*.part")):
    fp.unlink(); deleted.append(fp.name)
rec["local_video_deleted"] = deleted

rec["ok"] = bool(rec.get("flipped_public") and rec.get("season_ok_final")
                 and rec.get("draft_gone")
                 and rec.get("desc_link_count_final") == 1
                 and (not HAS_SRT or rec.get("subtitle_listed_public")))
OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
print(json.dumps({"ok": rec["ok"], "bvid": BVID, "aid": AID,
                  "flipped_public": True}, ensure_ascii=False), flush=True)
sys.exit(0 if rec["ok"] else 6)
