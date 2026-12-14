#!/usr/bin/env python3
"""Finish o32 Etholdir 星耀120个PVE建家点大全 — TAIL from already-submitted
private archive: re-verify state -50 -> attach bilingual SRT -> spaced
player/v2 zh verification -> flip public -> full public verify.
NO submit in this script (archive already exists: BV1pcC4zzE5j).
Adapted 2026-12-11 from finish_o31_run.py (same line/structure).
Phase 1 ends right after flip verification (prints FLIP_VERIFIED) so the
per-publish notification goes out BEFORE any subtitle recheck.
Phase 2 is finish_o32_tail.py (subtitle recheck, draft delete, cleanup).
Exit 7 = stuck gate (report at once), exit 3 = risk signal.
Logs incrementally to finish_o32_run.json."""
import json, re, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work"
VID = "i3_AMJhy1UA"
DID = int((WORK / VID / "draft_id.txt").read_text().strip())
SEASON = 9718493
SECTION = 10903665
SRT = WORK / VID / "full_bilingual_bili.srt"
DURATION = 6268
AID = 117765872615887
BVID = "BV1pcC4zzE5j"
CID = 44353848823
OUT = BASE / "finish_o32_run.json"
TITLE = "方舟生存飞升 星耀120个PVE建家点大全"
YT = f"https://youtu.be/{VID}"
HAS_SRT = True

cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

rec = {"label": "o32 星耀120个PVE建家点大全 (TAIL: attach+flip from -50)", "draft_id": DID,
       "video_id": VID, "season_id": SEASON, "aid": AID, "bvid": BVID, "cid": CID,
       "steps": []}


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


def season_of(aid):
    r = s.get("https://member.bilibili.com/x2/creative/web/season/aid",
              params={"id": aid}, timeout=30)
    j = r.json()
    d = j.get("data") or {}
    return d.get("id") if isinstance(d, dict) else None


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


# ---------- 1. re-verify live archive state (must be -50 attachable) ----------
a, _ = find_archive(AID)
if not a:
    fail(6, f"archive {AID} not found in upload-manager list")
log_step("state_check", state=a.get("state"), is_only_self=a.get("is_only_self"),
         title=a.get("title"), desc_link_count=(a.get("desc") or "").count(YT))
if a.get("title") != TITLE:
    fail(7, f"STUCK: archive title mismatch: {a.get('title')!r}")
if a.get("is_only_self") != 1:
    fail(6, f"archive not private (is_only_self={a.get('is_only_self')}) — already flipped? check live state")
if (a.get("desc") or "").count(YT) != 1:
    fail(7, f"STUCK: stored desc link count {(a.get('desc') or '').count(YT)} != 1")
state = a.get("state")
if state == -1:
    fail(7, "STUCK: archive at state -1 (in review) — 79022 trap, do not attach")
if state in (-2, -3, -4, -6, -7, -8, -9, -10):
    fail(7, f"STUCK: archive in reject state {state} ({a.get('state_desc')})")
deadline = time.time() + 30 * 60
while state in (-30, -60):
    log_step("state_wait", state=state, note="waiting to settle to -50")
    time.sleep(120)
    a, _ = find_archive(AID)
    if not a:
        fail(6, "archive vanished while waiting for attachable state")
    state = a.get("state")
    if time.time() > deadline:
        fail(7, f"STUCK: archive never settled to -50 (last state {state}) after 30 min")
if state not in (-50, 0):
    fail(7, f"STUCK: unexpected archive state {state}")
rec["state_at_attach"] = state
log_step("state_ok_attachable", state=state)

# ---------- 2. season verify ----------
sid = season_of(AID)
log_step("season_check", season=sid)
if sid != SEASON:
    fail(7, f"STUCK: season membership {sid} != {SEASON}")
rec["season_ok"] = True

# ---------- 3. SUBTITLES ----------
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

# ---------- 4. FLIP public + full public verify ----------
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
rec["season_ok_final"] = (rec["season_final"] == SEASON)
rec["desc_link_count_final"] = (a.get("desc") or "").count(YT)
anon_r = requests.get(f"https://www.bilibili.com/video/{BVID}",
                      headers={"User-Agent": UA["User-Agent"]}, timeout=30)
m = re.search(r"<title[^>]*>(.*?)</title>", anon_r.text)
page_title = m.group(1) if m else ""
rec["public_visible"] = TITLE in page_title
rec["anon_page_title"] = page_title[:80]
rec["anon_status"] = anon_r.status_code
rv = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": BVID}, timeout=30)
pd = (rv.json().get("data") or {}).get("pubdate")
rec["pubdate_cst"] = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(pd + 8 * 3600)) if pd else None
# ANON-412 FALLBACK (skill hard rule 2026-12-09)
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
rec["flipped_ts"] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
log_step("flip_verified_notify_now", bvid=BVID, title=TITLE,
         pubdate_cst=rec.get("pubdate_cst"), season=rec.get("season_final"))
print("FLIP_VERIFIED " + json.dumps({"bvid": BVID, "title": TITLE,
      "pubdate_cst": rec.get("pubdate_cst")}, ensure_ascii=False), flush=True)
OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
print(json.dumps({"ok": True, "phase": "flip", "bvid": BVID, "aid": AID,
                  "flipped_public": True}, ensure_ascii=False), flush=True)
sys.exit(0)
