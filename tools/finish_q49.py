#!/usr/bin/env python3
"""Finish tutorial #49 (XWKzSnj3N7M, Etholdir Dreadnoughtus Platform Saddle Base) — NARRATED, bilingual subtitles (349 cues).
Draft id is read from work/XWKzSnj3N7M/draft_id.txt at submit time (written by resumable_draft.py).
Submit private -> season verify -> poll to -50 (attachable) -> flip public -> verify -> delete draft.
Subtitles: 885 timed sentences from auto-captions, real continuous narration, SRT content read and verified.
State persists in finish_q49_log.json so a restart resumes.
"""
import json, re, sys, time
from pathlib import Path
import requests

BASE = Path("/home/hatch/workspace/youtube_to_bilibili/tools")
WORK = BASE.parent / "work"
LOG_PATH = BASE / "finish_q49_log.json"
SEASON_ID = 5279352
SECTION_ID = 5869634
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)
anon = requests.Session(); anon.headers.update({"User-Agent": UA["User-Agent"]})

ITEM = {"yt": "XWKzSnj3N7M", "duration": 1145,
        "title": "方舟生存飞升 无畏龙平台鞍基地建造教程",
        "srt": WORK / "XWKzSnj3N7M" / "full_bilingual_bili.srt"}

class Abort(Exception): pass
class Stuck(Exception): pass

def log(): return json.loads(LOG_PATH.read_text()) if LOG_PATH.exists() else {}
def save(l): LOG_PATH.write_text(json.dumps(l, ensure_ascii=False, indent=1))
def put(**kw):
    l = log(); l.update(kw); save(l)

def risk(resp, where=""):
    if resp.status_code == 429:
        raise Abort(f"{where}: HTTP 429")
    try: j = resp.json()
    except Exception: return None
    code = j.get("code"); msg = str(j.get("message") or j.get("msg") or "")
    if code in (-412, -509, 21070):
        raise Abort(f"{where}: risk code {code}: {msg}")
    return j

def draft_view(did):
    r = s.get("https://member.bilibili.com/x/vupre/web/draft/view", params={"id": did}, timeout=30)
    d = r.json().get("data") or {}
    if not d: raise Abort(f"draft/view empty for {did}: {r.text[:200]}")
    return d

def draft_ids():
    r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
    return {d["id"] for d in (r.json().get("data") or [])}

def get_retry(url, params=None, timeout=30, tries=3):
    last = None
    for i in range(tries):
        try: return s.get(url, params=params, timeout=timeout)
        except Exception as e:
            last = e; print(f"GET retry {i+1}/{tries} {url}: {type(e).__name__}", flush=True); time.sleep(10)
    raise last

def find_archive(aid, tries=5):
    for _ in range(tries):
        r = get_retry("https://member.bilibili.com/x/web/archives", params={"pn": 1, "ps": 50, "status": "all"})
        for entry in (r.json().get("data") or {}).get("arc_audits") or []:
            a = entry.get("Archive") or {}
            if a.get("aid") == aid: return a, entry
        time.sleep(4)
    return None, None

def archive_view(aid):
    r = s.get("https://member.bilibili.com/x/vupre/web/archive/view", params={"aid": aid}, timeout=30)
    return r.json().get("data") or {}

def season_of(aid):
    r = s.get("https://member.bilibili.com/x2/creative/web/season/aid", params={"id": aid}, timeout=30)
    j = risk(r, f"season/aid {aid}")
    if j.get("code") != 0: return None
    d = j.get("data") or {}
    season = d.get("season") or d
    return season.get("id")

def add_episode(aid, cid, title):
    payload = {"sectionId": SECTION_ID,
               "episodes": [{"title": title, "aid": aid, "cid": cid,
                             "charging_pay": 0, "member_first": 0, "limited_free": False}]}
    r = s.post("https://member.bilibili.com/x2/creative/web/season/section/episodes/add",
               params={"csrf": CSRF}, json=payload, timeout=60)
    j = risk(r, f"episodes/add {aid}")
    return r.status_code, j.get("code"), j.get("message")

def latest_submit_age():
    newest = 0
    r = s.get("https://member.bilibili.com/x/web/archives", params={"pn": 1, "ps": 50, "status": "all"}, timeout=30)
    for entry in (r.json().get("data") or {}).get("arc_audits") or []:
        a = entry.get("Archive") or {}
        ct = a.get("ctime") or 0
        if ct > newest: newest = ct
    return (time.time() - newest) if newest else 9999

def player_subs(aid, cid):
    for attempt in range(3):
        try:
            r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": aid, "cid": cid}, timeout=30)
            subs = ((r.json().get("data") or {}).get("subtitle") or {}).get("subtitles") or []
            return [{"lan": x.get("lan"), "lan_doc": x.get("lan_doc")} for x in subs]
        except Exception as e:
            print(f"player/v2 attempt {attempt+1} transport error: {type(e).__name__}", flush=True); time.sleep(10)
    raise Abort("player/v2 failed 3x")

def zh_listed(aid, cid):
    subs = player_subs(aid, cid)
    manual = [x for x in subs if x["lan"] in ("zh-Hans", "zh-CN", "zh")]
    return bool(manual), subs

def parse_srt_bcc(path):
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
    return {"font_size": 0.4, "font_color": "#FFFFFF", "background_alpha": 0.5,
            "background_color": "#000000", "Stroke": "none", "body": body}

def draft_id():
    r = log()
    if r.get("draft_id"): return r["draft_id"]
    p = WORK / "XWKzSnj3N7M" / "draft_id.txt"
    if not p.exists():
        raise Abort("no draft_id yet: work/XWKzSnj3N7M/draft_id.txt missing — draft not created")
    did = int(p.read_text().strip())
    put(draft_id=did)
    return did

def submit():
    r = log()
    if r.get("aid"): return r["aid"], r["bvid"], r["cid"]
    age = latest_submit_age()
    print(f"seconds since newest archive submit: {age:.0f}", flush=True)
    if age < 70:
        print(f"pacing {70-age:.0f}s for cross-line 65s spacing", flush=True); time.sleep(70 - age)
    did = draft_id()
    d = draft_view(did)
    assert d.get("tid") == 65 and d.get("season_id") == SEASON_ID, f"draft fields off: tid={d.get('tid')} season={d.get('season_id')}"
    yt = f"https://youtu.be/{ITEM['yt']}"
    source = d.get("source") or yt
    payload = {k: v for k, v in d.items() if k != "mid"}
    payload["id"] = did; payload["is_only_self"] = 1
    desc = d.get("desc") or ""
    if desc.startswith(source + "\n"):
        payload["desc"] = desc[len(source)+1:]
    rr = s.post("https://member.bilibili.com/x/vu/web/add",
                params={"t": int(time.time()*1000), "csrf": CSRF}, json=payload, timeout=120)
    j = risk(rr, "submit q49")
    if j.get("code") != 0:
        raise Abort(f"submit failed code={j.get('code')} msg={j.get('message')} body={rr.text[:400]}")
    data = j.get("data") or {}
    aid, bvid = data.get("aid"), data.get("bvid")
    print(f"submitted aid={aid} bvid={bvid}", flush=True)
    time.sleep(4)
    a, entry = find_archive(aid)
    if not a: raise Abort(f"archive {aid} not in upload-manager list after submit")
    cid = (entry.get("cid_list") or [None])[0]
    put(aid=aid, bvid=bvid, cid=cid, submit_code=0,
        archive_state=a.get("state"), archive_state_desc=a.get("state_desc"),
        archive_is_only_self=a.get("is_only_self"), archive_desc_link_count=(a.get("desc") or "").count(yt),
        archive_cover=a.get("cover"), archive_title=a.get("title"))
    if a.get("is_only_self") != 1:
        raise Abort(f"PRIVACY GATE FAIL is_only_self={a.get('is_only_self')}")
    av = anon.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": bvid}, timeout=30)
    acode = av.json().get("code") if av.headers.get("content-type","").startswith("application/json") else None
    put(anon_view_code=acode)
    if acode == 0:
        raise Abort("PRIVACY GATE FAIL anon view code 0")
    print(f"private confirmed: state={a.get('state')} ({a.get('state_desc')}) cid={cid} desc_links={(a.get('desc') or '').count(yt)}", flush=True)
    return aid, bvid, cid

def season_step():
    r = log()
    if r.get("season_verified"): return
    aid, cid, title = r["aid"], r["cid"], ITEM["title"]
    before = season_of(aid)
    put(season_before=before)
    if before == SEASON_ID:
        put(season_verified=True, season_action="already_member"); print("already in season", flush=True); return
    http, code, msg = add_episode(aid, cid, title)
    time.sleep(3)
    after = season_of(aid)
    put(season_add_http=http, season_add_code=code, season_add_msg=msg, season_after=after,
        season_verified=(after == SEASON_ID))
    print(f"season add code={code} after={after} verified={after==SEASON_ID}", flush=True)
    if after != SEASON_ID:
        raise Stuck(f"season membership not verified after add (after={after})")

def poll_attachable(max_min=60):
    r = log()
    if r.get("attachable_state") is not None: return r["attachable_state"]
    aid = r["aid"]
    deadline = time.time() + max_min*60
    while time.time() < deadline:
        a, _ = find_archive(aid, tries=1)
        st = a.get("state") if a else None
        print(f"state poll: {st} ({a.get('state_desc') if a else '?'})", flush=True)
        put(last_state=st, last_state_desc=a.get("state_desc") if a else None)
        if st in (-50, 0):
            put(attachable_state=st); return st
        time.sleep(180)
    raise Stuck(f"state never reached attachable (-50/0) in {max_min} min; last={log().get('last_state')}")

def attach():
    r = log()
    if r.get("subtitle_verified"): return
    aid, bvid, cid = r["aid"], r["bvid"], r["cid"]
    if r.get("subtitle_save_code") == 0:
        seen = 0
        for i in range(4):
            time.sleep(45)
            listed, subs = zh_listed(aid, cid)
            print(f"pre-save check read {i+1}: listed={listed} subs={subs}", flush=True)
            if listed: seen += 1
            if seen >= 2:
                put(subtitle_verified=True, subtitle_evidence=str(subs)); return
        print("previous save not listing after checks; re-saving", flush=True)
    payload = parse_srt_bcc(ITEM["srt"])
    dur = ITEM["duration"]
    try:
        v = archive_view(aid)
        bd = (v.get("videos") or [{}])[0].get("duration") or v.get("duration")
        if bd: dur = float(bd)
    except Exception:
        pass
    put(bili_duration=dur)
    form = {"lan": "zh", "submit": "true", "csrf": CSRF, "sign": "false",
            "bvid": bvid, "type": "1", "oid": str(cid),
            "data": json.dumps(payload, ensure_ascii=False)}
    headers = {"Origin": "https://account.bilibili.com",
               "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={bvid}&cid={cid}"}
    rr = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, headers=headers, timeout=90)
    j = risk(rr, "subtitle save q49")
    print(f"subtitle save http={rr.status_code} code={j.get('code')} msg={j.get('message')}", flush=True)
    put(subtitle_save_http=rr.status_code, subtitle_save_code=j.get("code"),
        subtitle_save_msg=str(j.get("message"))[:200], subtitle_cues=len(payload["body"]))
    if j.get("code") == 79014:
        payload["body"][-1]["to"] = round(dur - 0.05, 3)
        form["data"] = json.dumps(payload, ensure_ascii=False)
        rr = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, headers=headers, timeout=90)
        j = risk(rr, "subtitle save retry q49")
        print(f"subtitle save retry (clamped) code={j.get('code')} msg={j.get('message')}", flush=True)
        put(subtitle_save_retry_code=j.get("code"), subtitle_clamped=True)
    if j.get("code") != 0:
        raise Stuck(f"subtitle save failed code={j.get('code')} msg={j.get('message')}")
    seen = 0
    for i in range(6):
        time.sleep(60)
        listed, subs = zh_listed(aid, cid)
        print(f"player/v2 read {i+1}: listed={listed} subs={subs}", flush=True)
        if listed: seen += 1
        if seen >= 2:
            put(subtitle_verified=True, subtitle_evidence=str(subs)); return
    raise Stuck("subtitle save code 0 but zh track never listed in 6 spaced reads")

def flip():
    r = log()
    if r.get("flipped"): return
    aid, bvid = r["aid"], r["bvid"]
    a, entry = find_archive(aid)
    view = archive_view(aid)
    vids = view.get("videos") or []
    if not vids: raise Abort("archive/view no videos")
    v0 = vids[0]
    payload = {"aid": aid, "bvid": bvid, "title": a.get("title"), "tid": a.get("tid"),
               "desc": a.get("desc"), "tag": a.get("tag"), "cover": a.get("cover"),
               "copyright": a.get("copyright"), "no_reprint": a.get("no_reprint"),
               "source": a.get("source"), "is_only_self": 0, "season_id": SEASON_ID,
               "subtitle": {"open": 0},
               "videos": [{"title": a.get("title"), "desc": "", "filename": v0.get("filename"), "cid": v0.get("cid")}]}
    for attempt in (1, 2):
        rr = s.post("https://member.bilibili.com/x/vu/web/edit",
                    params={"t": int(time.time()*1000), "csrf": CSRF}, json=payload, timeout=60)
        j = risk(rr, "flip")
        put(flip_edit_code=j.get("code"), flip_edit_msg=str(j.get("message"))[:200])
        if j.get("code") == 21070 and attempt == 1:
            print("flip hit 21070, pausing 60s", flush=True); time.sleep(60); continue
        break
    if j.get("code") != 0:
        raise Abort(f"flip edit failed code={j.get('code')} msg={j.get('message')}")
    put(flipped=True)
    print("flip edit code 0", flush=True)

def verify_public():
    r = log()
    if r.get("public_verified"): return
    aid, bvid, cid = r["aid"], r["bvid"], r["cid"]
    title = ITEM["title"]
    time.sleep(5)
    a, _ = find_archive(aid)
    pr = anon.get(f"https://www.bilibili.com/video/{bvid}", timeout=30)
    m = re.search(r"<title[^>]*>(.*?)</title>", pr.text)
    page_title = m.group(1) if m else ""
    public_visible = title in page_title
    av = anon.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": bvid}, timeout=30)
    pubdate = None
    try: pubdate = (av.json().get("data") or {}).get("pubdate")
    except Exception: pass
    season = season_of(aid)
    subs = player_subs(aid, cid)
    manual = [x for x in subs if x["lan"] in ("zh-Hans", "zh-CN", "zh")]
    v = {"is_only_self": a.get("is_only_self"), "state": a.get("state"),
         "title_same": a.get("title") == title,
         "desc_link_count": (a.get("desc") or "").count(f"https://youtu.be/{ITEM['yt']}"),
         "cover_same": a.get("cover") == r.get("archive_cover"),
         "anon_page_http": pr.status_code, "public_visible": public_visible, "pubdate": pubdate,
         "season": season, "season_ok": season == SEASON_ID,
         "subs": subs, "manual_subtitle_present": bool(manual)}
    put(public_verify=v)
    print(f"public verify: {json.dumps(v, ensure_ascii=False)}", flush=True)
    ok = (v["is_only_self"] == 0 and v["public_visible"] and v["title_same"]
          and v["season_ok"] and v["desc_link_count"] == 1 and v["manual_subtitle_present"])
    if not ok:
        raise Stuck(f"public verify failed: {json.dumps(v, ensure_ascii=False)}")
    put(public_verified=True)
    print("PUBLIC VERIFIED (bilingual zh track listed)", flush=True)

def delete_draft_step():
    r = log()
    if r.get("draft_deleted"): return
    did = draft_id()
    rr = s.post("https://member.bilibili.com/x/vupre/web/draft/delete",
                data={"id": did, "csrf": CSRF}, timeout=30)
    ok = rr.json().get("code") == 0
    still = did in draft_ids()
    put(draft_deleted=ok, draft_still_present=still)
    print(f"draft delete code0={ok} still_present={still}", flush=True)

def mods_step():
    """MOD/SKIN PINNED COMMENT (LO, 2026-12-08): if the source lists mods/skins
    in its YouTube description or its own pinned comment, post that list as a
    pinned comment on the archive and verify the pin. Source texts are the
    local copies fetched at prep time (meta.json description, comments.info.json
    pinned comment). If candidate list content is found, stop for manual
    handling rather than auto-posting unreviewed text."""
    r = log()
    if "mods" in r: return
    aid = r["aid"]
    wdir = WORK / ITEM["yt"]
    desc = ""
    pinned = ""
    try:
        desc = (json.loads((wdir / "meta.json").read_text()).get("description") or "")
    except Exception:
        pass
    try:
        cj = json.loads((wdir / "comments.info.json").read_text())
        for c in (cj.get("comments") or []):
            if c.get("is_pinned"):
                pinned = c.get("text") or ""
                break
    except Exception:
        pass
    hay = (desc + "\n" + pinned).lower()
    hits = [k for k in ("mod", "skin", "workshop", "curseforge") if k in hay]
    if hits:
        put(mods={"list_found": "candidate", "hits": hits})
        raise Stuck(f"mod/skin candidate content found in source (hits={hits}) — manual review required before posting")
    put(mods={"list_found": False, "posted": False,
              "basis": "source description + pinned comment contain no mod/skin list (pinned comment is a vanilla structure list)"})
    print("mods step: no mod/skin list in source description or pinned comment — no comment", flush=True)

def main():
    submit()
    season_step()
    poll_attachable()
    attach()
    flip()
    verify_public()
    delete_draft_step()
    mods_step()
    print("Q49 DONE", flush=True)

if __name__ == "__main__":
    main()
