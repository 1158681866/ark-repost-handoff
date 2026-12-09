#!/usr/bin/env python3
"""One-off run 2026-12-07: finish tutorial #40 (ZW16TeTl5HY, draft 4227050)
and #41 (YpGaBzgLuQc, draft 4227311). Submit private -> season verify ->
poll state to attachable (-50/0) -> attach bilingual SRT (difyz9 shape) ->
flip public -> full public verify -> delete draft.

State persists in run_t40_t41_20261207_log.json so a restart resumes.
"""
import json, re, sys, time
from pathlib import Path
import requests

BASE = Path("/home/hatch/workspace/youtube_to_bilibili/tools")
WORK = BASE.parent / "work"
LOG_PATH = BASE / "run_t40_t41_20261207_log.json"
SEASON_ID = 5279352
SECTION_ID = 5869634
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)
anon = requests.Session(); anon.headers.update({"User-Agent": UA["User-Agent"]})

ITEMS = {
    40: {"draft_id": 4227050, "yt": "ZW16TeTl5HY", "duration": 6450,
         "title": "方舟生存飞升 失落殖民地全能综合基地建造教程"},
    41: {"draft_id": 4227311, "yt": "YpGaBzgLuQc", "duration": 3741,
         "title": "方舟生存飞升 现代A型全能泰克基地建造教程"},
}

class Abort(Exception): pass
class Stuck(Exception): pass

def log():
    return json.loads(LOG_PATH.read_text()) if LOG_PATH.exists() else {"items": {}}
def save(l):
    LOG_PATH.write_text(json.dumps(l, ensure_ascii=False, indent=1))
def rec(q):
    l = log(); r = l["items"].setdefault(str(q), {"queue": q}); return l, r
def put(q, **kw):
    l, r = rec(q); r.update(kw); save(l)

def risk(resp, where=""):
    if resp.status_code == 429:
        raise Abort(f"{where}: HTTP 429")
    try: j = resp.json()
    except Exception: return None
    code = j.get("code"); msg = str(j.get("message") or j.get("msg") or "")
    if code in (-412, -509, 21070):
        raise Abort(f"{where}: risk code {code}: {msg}")
    for kw in ("频繁", "风控", "风险", "验证码"):
        if kw in msg:
            raise Abort(f"{where}: risk keyword: {msg}")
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
        try:
            return s.get(url, params=params, timeout=timeout)
        except Exception as e:
            last = e
            print(f"GET retry {i+1}/{tries} {url}: {type(e).__name__}", flush=True)
            time.sleep(10)
    raise last

def find_archive(aid, tries=5):
    for _ in range(tries):
        r = get_retry("https://member.bilibili.com/x/web/archives",
                      params={"pn": 1, "ps": 50, "status": "all"})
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

def parse_srt_bcc(path):
    text = Path(path).read_text(encoding="utf-8-sig")
    blocks = re.split(r"\n\s*\n", text.strip())
    body = []
    for b in blocks:
        lines = [x for x in b.strip().splitlines() if x.strip()]
        if len(lines) < 2: continue
        m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", lines[1])
        if not m: continue
        g = [int(x) for x in m.groups()]
        start = g[0]*3600+g[1]*60+g[2]+g[3]/1000
        end = g[4]*3600+g[5]*60+g[6]+g[7]/1000
        body.append({"from": round(start,3), "to": round(end,3), "location": 2,
                     "content": "\n".join(lines[2:]).strip() or " "})
    return {"font_size": 0.4, "font_color": "#FFFFFF", "background_alpha": 0.5,
            "background_color": "#000000", "Stroke": "none", "body": body}

def player_subs(aid, cid):
    last = None
    for attempt in range(3):
        try:
            r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": aid, "cid": cid}, timeout=30)
            j = r.json()
            subs = ((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or []
            return [{"lan": x.get("lan"), "lan_doc": x.get("lan_doc")} for x in subs]
        except Exception as e:
            last = e
            print(f"player/v2 attempt {attempt+1} transport error: {type(e).__name__}", flush=True)
            time.sleep(10)
    raise last

def zh_listed(aid, cid):
    subs = player_subs(aid, cid)
    return any(x["lan"] in ("zh-Hans", "zh-CN", "zh") for x in subs), subs

def submit(q):
    it = ITEMS[q]
    l, r = rec(q)
    if r.get("aid"): return r["aid"], r["bvid"], r["cid"]
    d = draft_view(it["draft_id"])
    assert d.get("tid") == 65 and d.get("season_id") == SEASON_ID, f"draft fields off: tid={d.get('tid')} season={d.get('season_id')}"
    yt = f"https://youtu.be/{it['yt']}"
    source = d.get("source") or yt
    payload = {k: v for k, v in d.items() if k != "mid"}
    payload["id"] = it["draft_id"]; payload["is_only_self"] = 1
    desc = d.get("desc") or ""
    if desc.startswith(source + "\n"):
        payload["desc"] = desc[len(source)+1:]
    rr = s.post("https://member.bilibili.com/x/vu/web/add",
                params={"t": int(time.time()*1000), "csrf": CSRF}, json=payload, timeout=120)
    j = risk(rr, f"submit q{q}")
    if j.get("code") != 0:
        raise Abort(f"q{q} submit failed code={j.get('code')} msg={j.get('message')} body={rr.text[:400]}")
    data = j.get("data") or {}
    aid, bvid = data.get("aid"), data.get("bvid")
    print(f"[q{q}] submitted aid={aid} bvid={bvid}", flush=True)
    time.sleep(4)
    a, entry = find_archive(aid)
    if not a: raise Abort(f"q{q}: archive {aid} not in upload-manager list after submit")
    cid = (entry.get("cid_list") or [None])[0]
    put(q, aid=aid, bvid=bvid, cid=cid, submit_code=0,
        archive_state=a.get("state"), archive_state_desc=a.get("state_desc"),
        archive_is_only_self=a.get("is_only_self"), archive_desc_link_count=(a.get("desc") or "").count(yt),
        archive_cover=a.get("cover"), archive_title=a.get("title"))
    if a.get("is_only_self") != 1:
        raise Abort(f"q{q}: PRIVACY GATE FAIL is_only_self={a.get('is_only_self')}")
    av = anon.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": bvid}, timeout=30)
    acode = av.json().get("code") if av.headers.get("content-type","").startswith("application/json") else None
    put(q, anon_view_code=acode)
    if acode == 0:
        raise Abort(f"q{q}: PRIVACY GATE FAIL anon view code 0")
    print(f"[q{q}] private confirmed: state={a.get('state')} ({a.get('state_desc')}) cid={cid} desc_links={(a.get('desc') or '').count(yt)}", flush=True)
    return aid, bvid, cid

def season_step(q):
    l, r = rec(q)
    if r.get("season_verified"): return
    aid, cid, title = r["aid"], r["cid"], ITEMS[q]["title"]
    before = season_of(aid)
    put(q, season_before=before)
    if before == SEASON_ID:
        put(q, season_verified=True, season_action="already_member"); print(f"[q{q}] already in season", flush=True); return
    http, code, msg = add_episode(aid, cid, title)
    time.sleep(3)
    after = season_of(aid)
    put(q, season_add_http=http, season_add_code=code, season_add_msg=msg, season_after=after,
        season_verified=(after == SEASON_ID))
    print(f"[q{q}] season add code={code} after={after} verified={after==SEASON_ID}", flush=True)
    if after != SEASON_ID:
        raise Stuck(f"q{q}: season membership not verified after add (after={after})")

def poll_attachable(q, max_min=45):
    """Wait until archive state is -50 or 0. Returns state."""
    l, r = rec(q)
    if r.get("attachable_state") is not None: return r["attachable_state"]
    aid = r["aid"]
    deadline = time.time() + max_min*60
    while time.time() < deadline:
        a, _ = find_archive(aid, tries=1)
        st = a.get("state") if a else None
        print(f"[q{q}] state poll: {st} ({a.get('state_desc') if a else '?'})", flush=True)
        put(q, last_state=st, last_state_desc=a.get("state_desc") if a else None)
        if st in (-50, 0):
            put(q, attachable_state=st); return st
        if st == -1:
            # in review; keep waiting a bit, it may pass to -50
            pass
        time.sleep(180)
    raise Stuck(f"q{q}: state never reached attachable (-50/0) in {max_min} min; last={r.get('last_state')}")

def attach(q):
    l, r = rec(q)
    if r.get("subtitle_verified"): return
    aid, bvid, cid = r["aid"], r["bvid"], r["cid"]
    # If a previous run already saved (code 0) but crashed before verifying,
    # check listing first instead of blindly re-saving.
    if r.get("subtitle_save_code") == 0:
        seen = 0
        for i in range(4):
            time.sleep(45)
            listed, subs = zh_listed(aid, cid)
            print(f"[q{q}] pre-save check read {i+1}: listed={listed} subs={subs}", flush=True)
            if listed: seen += 1
            if seen >= 2:
                put(q, subtitle_verified=True, subtitle_evidence=str(subs)); return
        print(f"[q{q}] previous save not listing after checks; re-saving", flush=True)
    srt = WORK / ITEMS[q]["yt"] / "full_bilingual_bili.srt"
    payload = parse_srt_bcc(srt)
    dur = ITEMS[q]["duration"]
    # Bilibili duration check: clamp final cue if it overshoots
    try:
        v = archive_view(aid)
        bd = (v.get("videos") or [{}])[0].get("duration") or v.get("duration")
        if bd: dur = float(bd)
    except Exception:
        pass
    put(q, bili_duration=dur)
    form = {"lan": "zh", "submit": "true", "csrf": CSRF, "sign": "false",
            "bvid": bvid, "type": "1", "oid": str(cid),
            "data": json.dumps(payload, ensure_ascii=False)}
    headers = {"Origin": "https://account.bilibili.com",
               "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={bvid}&cid={cid}"}
    rr = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, headers=headers, timeout=90)
    j = risk(rr, f"subtitle save q{q}")
    print(f"[q{q}] subtitle save http={rr.status_code} code={j.get('code')} msg={j.get('message')}", flush=True)
    put(q, subtitle_save_http=rr.status_code, subtitle_save_code=j.get("code"),
        subtitle_save_msg=str(j.get("message"))[:200], subtitle_cues=len(payload["body"]))
    if j.get("code") == 79014:
        # clamp final cue end to duration-0.05 and retry once
        payload["body"][-1]["to"] = round(dur - 0.05, 3)
        form["data"] = json.dumps(payload, ensure_ascii=False)
        rr = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, headers=headers, timeout=90)
        j = risk(rr, f"subtitle save retry q{q}")
        print(f"[q{q}] subtitle save retry (clamped) code={j.get('code')} msg={j.get('message')}", flush=True)
        put(q, subtitle_save_retry_code=j.get("code"), subtitle_clamped=True)
    if j.get("code") != 0:
        raise Stuck(f"q{q}: subtitle save failed code={j.get('code')} msg={j.get('message')}")
    # spaced verification: post-save lag up to ~4 min, flicker-aware
    seen = 0
    for i in range(6):
        time.sleep(60)
        listed, subs = zh_listed(aid, cid)
        print(f"[q{q}] player/v2 read {i+1}: listed={listed} subs={subs}", flush=True)
        if listed: seen += 1
        if seen >= 2:
            put(q, subtitle_verified=True, subtitle_evidence=str(subs)); return
    raise Stuck(f"q{q}: subtitle save code 0 but zh track never listed in 6 spaced reads")

def flip(q):
    l, r = rec(q)
    if r.get("flipped"): return
    aid, bvid = r["aid"], r["bvid"]
    a, entry = find_archive(aid)
    view = archive_view(aid)
    vids = view.get("videos") or []
    if not vids: raise Abort(f"q{q}: archive/view no videos")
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
        j = risk(rr, f"flip q{q}")
        put(q, flip_edit_code=j.get("code"), flip_edit_msg=str(j.get("message"))[:200])
        if j.get("code") == 21070 and attempt == 1:
            print(f"[q{q}] flip hit 21070, pausing 60s", flush=True); time.sleep(60); continue
        break
    if j.get("code") != 0:
        raise Abort(f"q{q}: flip edit failed code={j.get('code')} msg={j.get('message')}")
    put(q, flipped=True)
    print(f"[q{q}] flip edit code 0", flush=True)

def verify_public(q):
    l, r = rec(q)
    if r.get("public_verified"): return
    aid, bvid, cid = r["aid"], r["bvid"], r["cid"]
    title = ITEMS[q]["title"]
    time.sleep(5)
    a, _ = find_archive(aid)
    # anonymous page check (api returns 412 anti-bot for all anon calls; use www page title)
    pr = anon.get(f"https://www.bilibili.com/video/{bvid}", timeout=30)
    m = re.search(r"<title[^>]*>(.*?)</title>", pr.text)
    page_title = m.group(1) if m else ""
    public_visible = title in page_title
    av = anon.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": bvid}, timeout=30)
    pubdate = None
    try:
        pubdate = (av.json().get("data") or {}).get("pubdate")
    except Exception:
        pass
    season = season_of(aid)
    listed, subs = zh_listed(aid, cid)
    v = {"is_only_self": a.get("is_only_self"), "state": a.get("state"),
         "title_same": a.get("title") == title,
         "desc_same": a.get("desc") == r.get("archive_desc_check", a.get("desc")),
         "desc_link_count": (a.get("desc") or "").count(f"https://youtu.be/{ITEMS[q]['yt']}"),
         "cover_same": a.get("cover") == r.get("archive_cover"),
         "anon_page_http": pr.status_code, "anon_page_title": page_title[:80],
         "public_visible": public_visible, "pubdate": pubdate,
         "season": season, "season_ok": season == SEASON_ID,
         "subtitle_listed": listed, "subtitle_subs": subs}
    put(q, public_verify=v)
    print(f"[q{q}] public verify: {json.dumps(v, ensure_ascii=False)}", flush=True)
    ok = (v["is_only_self"] == 0 and v["public_visible"] and v["title_same"]
          and v["season_ok"] and v["subtitle_listed"] and v["desc_link_count"] == 1)
    if not ok:
        raise Stuck(f"q{q}: public verify failed: {json.dumps(v, ensure_ascii=False)}")
    put(q, public_verified=True)
    # re-check subtitle once more spaced (flicker): one extra read after a short wait
    time.sleep(90)
    listed2, subs2 = zh_listed(aid, cid)
    put(q, subtitle_recheck_after_flip={"listed": listed2, "subs": subs2})
    print(f"[q{q}] subtitle recheck after flip: listed={listed2} {subs2}", flush=True)
    if not listed2:
        raise Stuck(f"q{q}: subtitle track missing on post-flip recheck")

def delete_draft_step(q):
    l, r = rec(q)
    if r.get("draft_deleted"): return
    did = ITEMS[q]["draft_id"]
    rr = s.post("https://member.bilibili.com/x/vupre/web/draft/delete",
                data={"id": did, "csrf": CSRF}, timeout=30)
    ok = rr.json().get("code") == 0
    still = did in draft_ids()
    put(q, draft_deleted=ok, draft_still_present=still)
    print(f"[q{q}] draft delete code0={ok} still_present={still}", flush=True)

def run_item(q):
    submit(q)
    season_step(q)
    poll_attachable(q)
    attach(q)
    return True

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode == "submit40":
        submit(40); return
    if mode == "submit41":
        submit(41); return
    if mode == "finish40":
        run_item(40); flip(40); verify_public(40); delete_draft_step(40); return
    if mode == "finish41":
        run_item(41); flip(41); verify_public(41); delete_draft_step(41); return
    if mode == "all":
        # submit #40, pace >=65s, submit #41 (overlap allowed), then settle both in order
        submit(40)
        print("pacing 70s before #41 submit", flush=True); time.sleep(70)
        submit(41)
        season_step(40); season_step(41)
        poll_attachable(40); attach(40)
        poll_attachable(41); attach(41)
        # flip in queue order (#40 first; dates 2026-01-15 vs 2026-01-16, swap allowed
        # only if #40 were merely settling — it is not, its gates are green)
        flip(40); verify_public(40); delete_draft_step(40)
        flip(41); verify_public(41); delete_draft_step(41)
        print("BOTH ITEMS DONE", flush=True)

if __name__ == "__main__":
    main()
