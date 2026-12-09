#!/usr/bin/env python3
"""Resume #21 after runtime restart killed finish_o21.py mid subtitle-verify.
Submit + season + subtitle save ALREADY done (aid 117743743538457, BV1xakDzkEaF,
state -50 at 15:36:54, subtitle save code 0, 1412 cues). This script does NOT
re-submit: spaced zh verification -> staged-private verify -> delete draft
-> delete local video copies. Merges into finish_o21_result.json."""
import json, re, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work"
VID = "2byYn7NdBTE"
DID = 4229110
SEASON = 9718492
SECTION = 10903664
SRT = WORK / VID / "full_bilingual_bili.srt"
DURATION = 4827
OUT = BASE / "finish_o21_result.json"
TITLE = "方舟生存飞升 Etholdir组织了建造挑战赛"
YT = f"https://youtu.be/{VID}"
AID = 117743743538457
BVID = "BV1xakDzkEaF"
CID = 44245648735

cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

rec = json.loads(OUT.read_text()) if OUT.exists() else {}
rec["resumed"] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())

def log_step(name, **kw):
    e = {"step": name, "ts": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())}
    e.update(kw)
    rec.setdefault("steps", []).append(e)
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

def draft_list():
    r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
    sig = risk(r)
    if sig:
        fail(3, f"RISK on draft/list: {sig}")
    return r.json().get("data") or []

# ---------- 1. archive state + season ----------
a, entry = find_archive(AID)
if not a:
    fail(6, f"archive {AID} not found on resume")
log_step("resume_archive", is_only_self=a.get("is_only_self"), state=a.get("state"),
         state_desc=a.get("state_desc"), tid=a.get("tid"),
         desc_link_count=(a.get("desc") or "").count(YT))
if a.get("is_only_self") != 1:
    fail(6, f"PRIVACY GATE FAIL on resume: is_only_self={a.get('is_only_self')}")
sid = season_of(AID)
log_step("resume_season_check", season=sid)
if sid != SEASON:
    sj = season_add(AID, CID)
    log_step("resume_season_add", code=sj.get("code"), message=sj.get("message"))
    time.sleep(3)
    sid = season_of(AID)
    log_step("resume_season_recheck", season=sid)
    if sid != SEASON:
        fail(7, f"STUCK: season membership not {SEASON} after add (got {sid})")
rec["season_ok"] = True

# ---------- 2. spaced subtitle verification (post-save lag aware) ----------
listed = False
reads = []
for i in range(10):
    lans = tracks(AID, CID)
    reads.append(lans)
    log_step("subtitle_read_resume", n=i + 1, tracks=lans)
    if any(str(x).startswith("zh") for x in lans if x):
        listed = True
        break
    time.sleep(30)
if not listed:
    cues, code, body = attach_subtitle(BVID, CID)
    log_step("subtitle_reattach_resume", cues=cues, code=code, body=body[:200])
    if code == 79014:
        cues, code, body = attach_subtitle(BVID, CID, clamp_end=DURATION - 0.05)
        log_step("subtitle_reattach_clamped", cues=cues, code=code, body=body[:200])
    if code != 0:
        fail(7, f"STUCK: subtitle re-attach failed code={code}")
    for i in range(10):
        lans = tracks(AID, CID)
        reads.append(lans)
        log_step("subtitle_read_retry_resume", n=i + 1, tracks=lans)
        if any(str(x).startswith("zh") for x in lans if x):
            listed = True
            break
        time.sleep(30)
rec["subtitle_listed_preflip"] = listed
rec["subtitle_reads_resume"] = reads
if not listed:
    fail(7, "STUCK: zh track never listed after attach + re-attach (~10 min spaced reads)")

# ---------- 3. staged-private verify ----------
a, _ = find_archive(AID)
if not a or a.get("is_only_self") != 1:
    fail(6, f"staged-private check failed: {a}")
rec["staged_private"] = True
rec["private_state"] = a.get("state")
rec["private_state_desc"] = a.get("state_desc")
rec["season_final"] = season_of(AID)
rec["season_ok_final"] = (rec["season_final"] == SEASON)
rec["desc_link_count_final"] = (a.get("desc") or "").count(YT)
post_reads = []
listed_post = False
for i in range(6):
    lans = tracks(AID, CID)
    post_reads.append(lans)
    log_step("subtitle_read_staged", n=i + 1, tracks=lans)
    if any(str(x).startswith("zh") for x in lans if x):
        listed_post = True
        break
    time.sleep(30)
rec["subtitle_reads_staged"] = post_reads
rec["subtitle_listed_staged"] = listed_post
if not listed_post:
    cues, code, body = attach_subtitle(BVID, CID)
    log_step("subtitle_reattach_staged", cues=cues, code=code, body=body[:200])
    if code == 0:
        time.sleep(60)
        for i in range(6):
            lans = tracks(AID, CID)
            post_reads.append(lans)
            log_step("subtitle_read_staged_retry", n=i + 1, tracks=lans)
            if any(str(x).startswith("zh") for x in lans if x):
                listed_post = True
                break
            time.sleep(30)
        rec["subtitle_reads_staged"] = post_reads
        rec["subtitle_listed_staged"] = listed_post
if not listed_post:
    fail(7, "STUCK: zh track not listed at staged-private after re-attach")
rec["submitted_ts"] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())

# ---------- 4. delete draft ----------
r = s.post("https://member.bilibili.com/x/vupre/web/draft/delete",
           data={"id": DID, "csrf": CSRF}, timeout=30)
rec["draft_delete_code"] = r.json().get("code")
time.sleep(2)
ids = {x["id"] for x in draft_list()}
rec["draft_gone"] = DID not in ids
rec["box_count"] = len(ids)

# ---------- 5. delete local video copies ----------
deleted = []
for name in ("video_only.mp4", "video_bilibili.mp4"):
    fp = WORK / VID / name
    if fp.exists():
        fp.unlink(); deleted.append(name)
for i in range(1, 9):
    for ext in ("bin", "part", "tmp"):
        fp = WORK / VID / f"seg_{i}.{ext}"
        if fp.exists():
            fp.unlink(); deleted.append(fp.name)
rec["local_video_deleted"] = deleted

rec["ok"] = bool(rec.get("staged_private") and rec.get("season_ok_final")
                 and rec.get("subtitle_listed_staged") and rec.get("draft_gone")
                 and rec.get("desc_link_count_final") == 1)
OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
print(json.dumps({"ok": rec["ok"], "bvid": BVID, "aid": AID,
                  "staged_private": True}, ensure_ascii=False), flush=True)
sys.exit(0 if rec["ok"] else 6)
