#!/usr/bin/env python3
"""Finish o33 星耀15个新鼠洞: archive already privately submitted
(state -50 verified 2026-12-11 14:34). Attach bilingual SRT at -50 -> spaced
player/v2 zh verification -> flip public -> full public verify -> delete draft
+ delete local video copies. NEVER re-submits or duplicate-submits.
Adapted 2026-12-11 from finish_q58_run.py (params only; same flow).
Exit 7 = stuck gate (report at once), exit 3 = risk signal.
Logs incrementally to finish log json."""
import json, re, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work"
VID = "WTixuEha9Lc"
DID = int((WORK / VID / "draft_id.txt").read_text().strip())
SEASON = 9800098
SRT = WORK / VID / "full_bilingual_bili.srt"
DURATION = 630
OUT = BASE / "attach_o48_run.json"
TITLE = "方舟生存飞升 创世纪Pt1最佳建筑作品巡览"
YT = f"https://youtu.be/{VID}"
AID = 117781743797289
BVID = "BV18yCUzUEfG"
CID = 44431835499
HAS_SRT = True
MODS_FILE = WORK / VID / "mod_comment.txt"

cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
MY_MID = 3037486
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

rec = {"label": "o48 创世纪Pt1最佳建筑作品巡览 (ATTACH ONLY, UNPROVEN private, NO FLIP)", "draft_id": DID, "video_id": VID,
       "season_id": SEASON, "aid": AID, "bvid": BVID, "cid": CID, "steps": []}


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


# ---------- 1. re-verify live archive state ----------
a, entry = find_archive(AID)
if not a:
    fail(6, f"archive {AID} not found in upload-manager list")
log_step("archive_state", state=a.get("state"), state_desc=a.get("state_desc"),
         is_only_self=a.get("is_only_self"), bvid=a.get("bvid"), title=a.get("title"),
         cid_list=entry.get("cid_list"), desc_link_count=(a.get("desc") or "").count(YT),
         season=season_of(AID))
if a.get("bvid") != BVID or a.get("title") != TITLE:
    fail(7, f"STUCK: archive identity mismatch bvid={a.get('bvid')} title={a.get('title')}")
if a.get("is_only_self") != 1:
    fail(6, f"PRIVACY GATE FAIL: is_only_self={a.get('is_only_self')} (already public?)")
if (a.get("desc") or "").count(YT) != 1:
    fail(7, f"STUCK: stored desc link count {(a.get('desc') or '').count(YT)} != 1")
# poll to attachable state if regressed to -30/-60; -1 is the trap
state = a.get("state")
deadline = time.time() + 480
while state not in (-50, 0):
    if state == -1:
        fail(7, "STUCK: archive at state -1 (in review) — subtitle save would 79022; wait, do not attach")
    if state in (-2, -3, -4, -6, -7, -8, -9, -10):
        fail(7, f"STUCK: archive in reject state {state} ({a.get('state_desc')})")
    log_step("state_poll_wait", state=state, state_desc=a.get("state_desc"))
    time.sleep(60)
    if time.time() > deadline:
        fail(7, f"STUCK: archive never reached -50 (last state {state}) after 8min checkpoint")
    a, _ = find_archive(AID)
    if not a:
        fail(6, "archive not found while waiting for attachable state")
    state = a.get("state")
rec["state_at_attach"] = state
log_step("state_attachable", state=state)

# ---------- 2-3. SUBTITLES ----------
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
def view_zh_present():
    try:
        r = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": BVID}, timeout=30)
        subs = (((r.json().get("data") or {}).get("subtitle") or {}).get("list")) or []
        return any(x.get("lan") == "zh" and x.get("type") == 0 for x in subs)
    except Exception:
        return False
listed = False
reads = []
for i in range(6):
    lans = tracks(AID, CID)
    reads.append(lans)
    log_step("subtitle_read", n=i + 1, tracks=lans)
    if any(str(x).startswith("zh") for x in lans if x) or view_zh_present():
        listed = True
        log_step("subtitle_verified_via_view_or_player", n=i + 1)
        break
    time.sleep(30)
if not listed:
    cues, code, body = attach_subtitle(BVID, CID, clamp_end=DURATION - 0.05)
    log_step("subtitle_reattach", cues=cues, code=code, body=body[:200])
    if code != 0:
        fail(7, f"STUCK: subtitle re-attach failed code={code}")
    for i in range(6):
        lans = tracks(AID, CID)
        reads.append(lans)
        log_step("subtitle_read_retry", n=i + 1, tracks=lans)
        if any(str(x).startswith("zh") for x in lans if x) or view_zh_present():
            listed = True
            log_step("subtitle_verified_via_view_or_player_retry", n=i + 1)
            break
        time.sleep(30)
rec["subtitle_listed_preflip"] = listed
rec["subtitle_reads"] = reads
if not listed:
    fail(7, "STUCK: zh track never listed after attach + re-attach (~10 min spaced reads)")


# ---------- private-only final verify (UNPROVEN 灵感参考: NO flip) ----------
a, _ = find_archive(AID)
rec["private_state"] = a.get("state") if a else None
rec["private_is_only_self"] = a.get("is_only_self") if a else None
rec["season_final"] = season_of(AID)
rec["season_ok_final"] = (rec["season_final"] == SEASON)
rec["desc_link_count_final"] = (a.get("desc") or "").count(YT) if a else None
rec["flipped_public"] = False
rec["ok"] = bool(rec.get("subtitle_listed_preflip") and rec["private_is_only_self"] == 1
                 and rec["season_ok_final"] and rec["desc_link_count_final"] == 1)
log_step("private_verify_no_flip", state=rec["private_state"], is_only_self=rec["private_is_only_self"],
         season=rec["season_final"], desc_link_count=rec["desc_link_count_final"], ok=rec["ok"])
OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
print(json.dumps({"ok": rec["ok"], "bvid": BVID, "private": True, "flipped": False}, ensure_ascii=False), flush=True)
sys.exit(0 if rec["ok"] else 6)
