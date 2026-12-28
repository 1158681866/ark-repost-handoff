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
VID = "34h8CBljfAQ"
DID = int((WORK / VID / "draft_id.txt").read_text().strip())
SEASON = 5279352
SRT = WORK / VID / "full_bilingual_bili.srt"
DURATION = 1543
OUT = BASE / "finish_q146_run.json"
TITLE = "方舟生存飞升 创世纪琥珀谷马厩建造教程"
YT = f"https://youtu.be/{VID}"
AID = 117829475043933
BVID = "BV1HYUkzhE3P"
CID = 44669799717
HAS_SRT = True
MODS_FILE = WORK / VID / "mod_comment.txt"
EXPECTED_COVER_HASH = "0b549522ff660317b0ecdd4591dc4f0f693b8057"

cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
MY_MID = 3037486
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

rec = {"label": "q146 创世纪琥珀谷马厩建造教程 (FINISH incl. flip, season 5279352, bilingual SRT 586 cues kwscan-clean, chapter+skin pin 1 skin desc, source pinned=structures list no mods checked 2026-12-22)", "draft_id": DID, "video_id": VID,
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


# TAIL recovery after runtime restart interrupted post-flip subtitle reads
rec = json.loads(OUT.read_text())
a, _ = find_archive(AID)
log_step("tail_archive_state", state=a.get("state"), is_only_self=a.get("is_only_self"), title=a.get("title"))
assert a.get("state") == 0 and a.get("is_only_self") == 0, "not public"
rec["season_final"] = season_of(AID); rec["season_ok_final"] = rec["season_final"] == SEASON
rec["desc_link_count_final"] = (a.get("desc") or "").count("youtu")
reads = []; listed = False
for i in range(8):
    lans = tracks(AID, CID); reads.append(lans)
    log_step("subtitle_read_public_tail", n=i+1, tracks=lans)
    if any("zh" in (x or "") and "ai" not in (x or "") for x in lans):
        listed = True; break
    time.sleep(20)
rec["subtitle_reads_public"] = reads; rec["subtitle_listed_public"] = listed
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
