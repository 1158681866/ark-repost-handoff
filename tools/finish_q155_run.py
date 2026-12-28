#!/usr/bin/env python3
"""Finish q77 掘洞兔隐藏洞穴基地建造教程: archive privately submitted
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
VID = "gMFNEVtLQBA"
DID = int((WORK / VID / "draft_id.txt").read_text().strip())
SEASON = 5279352
SRT = WORK / VID / "full_bilingual_bili.srt"
DURATION = 1937
OUT = BASE / "finish_q155_run.json"
TITLE = "方舟生存飞升 中心岛柳溪小屋建造教程"
YT = f"https://youtu.be/{VID}"
AID = 117835179230967
BVID = "BV1EVUDzjEhr"
CID = 44703416383
HAS_SRT = False
MODS_FILE = WORK / VID / "mod_comment.txt"
EXPECTED_COVER_HASH = "b942c67893b61155474f37b7444478f2a54bad49"

cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
MY_MID = 3037486
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

rec = {"label": "q155 中心岛柳溪小屋建造教程 (FINISH incl. flip, season 5279352, MUSIC-ONLY no subtitle track, skin pin 1 skin ckf-skins, source pinned absent in top10 comments)", "draft_id": DID, "video_id": VID,
       "season_id": SEASON, "aid": AID, "bvid": BVID, "cid": CID, "steps": []}


def log_step(name, **kw):
    e = {"step": name, "ts": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(time.time()+8*3600))}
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
    if clamp_end is not None:
        for cue in body:
            if cue["to"] > clamp_end:
                cue["to"] = round(clamp_end, 3)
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
rec["cover_before_flip"] = a.get("cover")
rec["cover_ok"] = EXPECTED_COVER_HASH in (a.get("cover") or "")
log_step("cover_check", cover=a.get("cover"), cover_ok=rec["cover_ok"])
if not rec["cover_ok"]:
    fail(7, f"STUCK: owed/wrong cover before flip: {a.get('cover')}")
# poll to attachable state if regressed to -30/-60; -1 is the trap
state = a.get("state")
deadline = time.time() + 480
while state not in (-50, 0):
    if state == -1 and HAS_SRT:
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
if not HAS_SRT:
    rec["subtitle_save_code"] = None
    rec["subtitle_cues"] = 0
    rec["subtitle_listed_preflip"] = True
    rec["subtitle_reads"] = []
    log_step("subtitle_skipped_music_only", note="no real speech per subtitle_note.txt; ships with no track")
    reads=[]
    for i in range(3):
        lans=tracks(AID,CID); reads.append(lans)
        log_step("subtitle_read_music_only", n=i+1, tracks=lans)
        if i<2: time.sleep(15)
    rec["subtitle_reads"]=reads
else:
  # RESUME 17:41: subtitle already saved code 0 at 17:36:49 and zh listed
  # 17:40:58 (player+view) before runtime restart killed the first finish;
  # do NOT re-attach identical SRT.
  cues, code, body = 1431, 0, "resumed-no-reattach"
  log_step("subtitle_save_resumed", cues=cues, code=code, note="attach 17:36:49 code0, zh listed 17:40:58")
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
  for i in range(10):
      lans = tracks(AID, CID)
      reads.append(lans)
      log_step("subtitle_read", n=i + 1, tracks=lans)
      if any(str(x).startswith("zh") for x in lans if x):
          listed = True
          log_step("subtitle_verified_via_player", n=i + 1)
          break
      time.sleep(30)
  if not listed:
      # 2026-12-17 content-rejection rule: never re-attach identical SRT;
      # 0 zh hits on 10 spaced reads = presumed content-rejected, bisect next.
      log_step("subtitle_not_listed_no_reattach", view_zh=view_zh_present())
  rec["subtitle_listed_preflip"] = listed
  rec["subtitle_reads"] = reads
  if not listed:
      fail(7, "STUCK: zh track never listed after attach + re-attach (~10 min spaced reads)")


# ---------- 3.5 STREAM-DURATION GATE (hard rule 2026-12-20, q121) ----------
import struct as _struct
def _sidx_seconds(stream):
    base = stream.get("base_url") or stream.get("baseUrl")
    seg = stream.get("segment_base") or stream.get("SegmentBase") or {}
    idx_range = seg.get("index_range") or seg.get("indexRange") or "0-65535"
    end = int(str(idx_range).split("-")[-1])
    r = s.get(base, headers={"Range": f"bytes=0-{end}"}, timeout=60)
    if r.status_code not in (200, 206):
        raise RuntimeError(f"range fetch HTTP {r.status_code}")
    data = r.content
    i = data.find(b"sidx")
    if i < 4:
        raise RuntimeError("no sidx box in index range")
    box = i - 4
    version = data[box + 8]
    timescale = _struct.unpack(">I", data[box + 16:box + 20])[0]
    pos = box + (36 if version == 1 else 28)
    count = _struct.unpack(">H", data[pos + 2:pos + 4])[0]
    total = 0
    p = pos + 4
    for _ in range(count):
        if p + 12 > len(data):
            raise RuntimeError("sidx refs truncated")
        total += _struct.unpack(">I", data[p + 4:p + 8])[0]
        p += 12
    return total / timescale

_gate_ok = False
for _try in range(6):
    try:
        _r = s.get("https://api.bilibili.com/x/player/playurl",
                   params={"avid": AID, "cid": CID, "qn": 64, "fnval": 4048, "fourk": 1}, timeout=30)
        _j = _r.json()
        _dash = (_j.get("data") or {}).get("dash") or {}
        _vids, _auds = _dash.get("video") or [], _dash.get("audio") or []
        if _j.get("code") == 0 and _vids and _auds:
            _vs = _sidx_seconds(_vids[0]); _as = _sidx_seconds(_auds[0])
            log_step("stream_duration_gate", try_n=_try+1, video_sidx_s=round(_vs,1),
                     audio_sidx_s=round(_as,1), source_duration_s=DURATION)
            rec["stream_video_sidx_s"] = round(_vs,1); rec["stream_audio_sidx_s"] = round(_as,1)
            if abs(_vs - DURATION) <= 5 and abs(_as - DURATION) <= 5:
                _gate_ok = True
                break
            fail(7, f"STUCK stream-duration gate: video sidx {_vs:.1f}s audio {_as:.1f}s vs source {DURATION}s — do not flip")
        log_step("stream_duration_wait", try_n=_try+1, playurl_code=_j.get("code"))
    except SystemExit:
        raise
    except Exception as _e:
        log_step("stream_duration_wait", try_n=_try+1, error=str(_e)[:200])
    time.sleep(45)
if not _gate_ok:
    fail(7, "STUCK: stream-duration gate could not verify playurl/sidx at -50 after retries — do not flip blind")
rec["stream_gate_ok"] = True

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
rec["season_ok_final"] = (rec["season_final"] in (None,0)) if SEASON==0 else (rec["season_final"] == SEASON)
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
rec["submitted_ts"] = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(time.time()+8*3600))
log_step("flip_verified_notify_now", bvid=BVID, title=TITLE,
         pubdate_cst=rec.get("pubdate_cst"), season=rec.get("season_final"))
print("FLIP_VERIFIED " + json.dumps({"bvid": BVID, "title": TITLE,
      "pubdate_cst": rec.get("pubdate_cst")}, ensure_ascii=False), flush=True)
# Post-flip subtitle re-read (SEPARATE follow-up, flicker-aware). A miss here
# is recorded and reported separately — it never swallows the notification
# above and never aborts the cleanup below.
post_reads = []
listed_post = not HAS_SRT
for i in range(6 if HAS_SRT else 0):
    lans = tracks(AID, CID)
    post_reads.append(lans)
    log_step("subtitle_read_public", n=i + 1, tracks=lans)
    if any(str(x).startswith("zh") for x in lans if x) or view_zh_present():
        listed_post = True
        break
    time.sleep(15)
rec["subtitle_reads_public"] = post_reads
rec["subtitle_listed_public"] = listed_post
if not listed_post:
    log_step("subtitle_stuck_postflip",
             note="zh track not listed post-flip (was listed pre-flip) — recheck/re-attach in midday sweep")
    print("SUBTITLE_STUCK_POSTFLIP " + json.dumps({"bvid": BVID}, ensure_ascii=False), flush=True)

# ---------- 5. mod/skin pinned comment (LO 2026-12-08; in finish script) ----------
# q79: no mod_comment.txt by design in mod_comment.txt; script posts+pin if present.
mods_result = "no mod_comment.txt — no comment posted"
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

# ---------- 6. delete draft ----------
r = s.post("https://member.bilibili.com/x/vupre/web/draft/delete",
           data={"id": DID, "csrf": CSRF}, timeout=30)
rec["draft_delete_code"] = r.json().get("code")
time.sleep(2)
ids = {x["id"] for x in draft_list()}
rec["draft_gone"] = DID not in ids
rec["box_count"] = len(ids)

# ---------- 7. delete local video copies (keep SRT/cover/config/logs) ----------
deleted = []
for name in ("video_src.mp4", "video_bilibili.mp4", "f400.mp4", "source_401.mp4"):
    fp = WORK / VID / name
    if fp.exists():
        fp.unlink(); deleted.append(name)
for fp in sorted((WORK / VID).glob("chunk_*.bin")):
    fp.unlink(); deleted.append(fp.name)
for fp in sorted((WORK / VID).glob("chunk_*.part")):
    fp.unlink(); deleted.append(fp.name)
for fp in sorted((WORK / VID).glob("seg_*.bin")):
    fp.unlink(); deleted.append(fp.name)
for fp in sorted((WORK / VID).glob("aseg_*.bin")):
    fp.unlink(); deleted.append(fp.name)
rec["local_video_deleted"] = deleted

rec["ok"] = bool(rec.get("flipped_public") and rec.get("cover_ok") and rec.get("season_ok_final")
                 and rec.get("draft_gone")
                 and rec.get("desc_link_count_final") == 1
                 and rec.get("subtitle_listed_public") and rec.get("stream_gate_ok"))
OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
print(json.dumps({"ok": rec["ok"], "bvid": BVID, "aid": AID,
                  "flipped_public": True}, ensure_ascii=False), flush=True)
sys.exit(0 if rec["ok"] else 6)
