#!/usr/bin/env python3
"""Publish official fast-lane item: draft 4218600 (Survivetheark mod spotlight,
YouTube LAq1jfZTIjc, music-only, NO collection, NO subtitles).

Route (proven): submit self-only via POST x/vu/web/add with the draft-mirrored
payload (the endpoint prepends "{source}\n" to desc, so strip our leading copy;
season_id key is dropped entirely - official items take no collection), verify
the private archive, then flip public via POST x/vu/web/edit (full mirrored
payload + videos array), verify is_only_self 0 / state 0 / pubdate, then delete
the draft. Log: official_publish_20261205_log.json
"""
import json, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
LOG_PATH = BASE / "official_publish_20261205_log.json"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/platform/upload-manager/article",
      "Origin": "https://member.bilibili.com"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]

DRAFT_ID = 4218600
VID = "LAq1jfZTIjc"
YT = f"https://youtu.be/{VID}"
TITLE = "方舟生存飞升 跨平台模组聚焦 2026年11月30日-12月4日"

s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)
anon = requests.Session(); anon.headers.update({"User-Agent": UA["User-Agent"]})

LOG = {"draft_id": DRAFT_ID, "video_id": VID, "steps": []}


def save_log():
    LOG_PATH.write_text(json.dumps(LOG, ensure_ascii=False, indent=1))


def note(step, data):
    rec = {"step": step, "ts": time.strftime("%Y-%m-%d %H:%M:%S"), **data}
    LOG["steps"].append(rec)
    save_log()
    print(json.dumps(rec, ensure_ascii=False), flush=True)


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


class Abort(Exception):
    pass


def draft_view(did):
    r = s.get("https://member.bilibili.com/x/vupre/web/draft/view", params={"id": did}, timeout=30)
    sig = risk(r)
    if sig:
        raise Abort(f"RISK on draft/view: {sig}")
    d = r.json().get("data") or {}
    if not d:
        raise Abort(f"draft/view empty: {r.text[:200]}")
    return d


def draft_list_entry(did):
    r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
    for it in (r.json().get("data") or []):
        if it.get("id") == did:
            return it
    return None


def fetch_archives():
    out = {}
    for pn in range(1, 6):
        r = s.get("https://member.bilibili.com/x/web/archives",
                  params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
        sig = risk(r)
        if sig:
            raise Abort(f"RISK on archives read: {sig}")
        for entry in (r.json().get("data") or {}).get("arc_audits") or []:
            a = entry.get("Archive") or {}
            if a.get("aid"):
                out[a["aid"]] = (a, entry)
    return out


def season_of(aid):
    r = s.get("https://member.bilibili.com/x2/creative/web/season/aid",
              params={"id": aid}, timeout=30)
    j = r.json()
    d = j.get("data") or {}
    return j.get("code"), (d.get("id") if isinstance(d, dict) else None)


def archive_view(aid):
    r = s.get("https://member.bilibili.com/x/vupre/web/archive/view",
              params={"aid": aid}, timeout=30)
    sig = risk(r)
    if sig:
        raise Abort(f"RISK on archive/view: {sig}")
    return r.json().get("data") or {}


def main():
    # ---- Step 1: re-validate draft ----
    # NOTE: draft/list "duration" is 0 for EVERY API-created draft in the box,
    # including drafts 4218109/4218265 whose videos were submitted and are now
    # public and playing - it is not a transcoding signal. validate=true is
    # the real gate (verified 2026-12-05 before this run).
    ok = False
    for i in range(3):
        ent = draft_list_entry(DRAFT_ID)
        if ent is None:
            raise Abort("draft 4218600 not found in draft/list")
        note("validate_check", {"attempt": i + 1, "validate": ent.get("validate"),
                                "duration": ent.get("duration")})
        if ent.get("validate"):
            ok = True
            break
        time.sleep(40)
    if not ok:
        raise Abort("draft validate never became true - STOP")

    # ---- Step 2: submit self-only via x/vu/web/add ----
    d = draft_view(DRAFT_ID)
    if d.get("title") != TITLE:
        raise Abort(f"draft title mismatch: {d.get('title')}")
    if (d.get("season_id") or 0) not in (0, None):
        raise Abort(f"draft unexpectedly carries season_id={d.get('season_id')} - STOP")
    source = d.get("source") or YT
    payload = {k: v for k, v in d.items() if k not in ("mid", "season_id")}
    payload["id"] = DRAFT_ID
    payload["is_only_self"] = 1
    # First submit attempt failed 21008: the draft still carries the external
    # YouTube cover URL, which submit rejects. Cover was rehosted via the
    # proven article-bucket route (x/upload/web/image, bucket=article):
    payload["cover"] = "http://i0.hdslb.com/bfs/article/440e075a40c7e9901f686078f6601fa5e8eaeb4a.jpg"
    payload["cover43"] = payload["cover"]
    desc = d.get("desc") or ""
    if desc.startswith(source + "\n"):
        payload["desc"] = desc[len(source) + 1:]
    note("submit_payload", {"desc_after_strip_startswith": payload["desc"][:40],
                            "has_season_id_key": "season_id" in payload})
    aid = bvid = None
    for attempt in (1, 2):
        try:
            r = s.post("https://member.bilibili.com/x/vu/web/add",
                       params={"t": int(time.time() * 1000), "csrf": CSRF},
                       json=payload, timeout=120)
        except requests.RequestException as e:
            raise Abort(f"submit raised {type(e).__name__} - outcome ambiguous, NOT retried")
        sig = risk(r)
        if sig:
            raise Abort(f"RISK on submit: {sig} | {r.text[:200]}")
        j = r.json()
        note("submit", {"attempt": attempt, "http": r.status_code, "code": j.get("code"),
                        "message": j.get("message")})
        if j.get("code") == 21070 and attempt == 1:
            print("21070 rate limit - pausing 60s, retry once", flush=True)
            time.sleep(60)
            continue
        if j.get("code") != 0:
            raise Abort(f"submit failed code={j.get('code')} msg={j.get('message')}")
        data = j.get("data") or {}
        aid, bvid = data.get("aid"), data.get("bvid")
        break
    if not aid:
        raise Abort("submit returned no aid")
    LOG["aid"] = aid; LOG["bvid"] = bvid; save_log()
    print(f"submitted -> aid={aid} bvid={bvid}", flush=True)

    # ---- Step 3a: verify private archive ----
    time.sleep(4)
    a = entry = None
    for _ in range(4):
        arch = fetch_archives()
        if aid in arch:
            a, entry = arch[aid]
            break
        time.sleep(4)
    if not a:
        raise Abort(f"archive {aid} not found in arc_audits after submit")
    stored_desc = a.get("desc") or ""
    link_count = stored_desc.count(YT)
    sc, sid = season_of(aid)
    note("archive_private", {"title": a.get("title"), "tid": a.get("tid"),
                             "is_only_self": a.get("is_only_self"), "state": a.get("state"),
                             "desc_link_count": link_count, "desc": stored_desc[:120],
                             "season_code": sc, "season_id": sid})
    if a.get("is_only_self") != 1:
        raise Abort(f"expected private archive, is_only_self={a.get('is_only_self')}")
    if a.get("tid") != 65:
        raise Abort(f"tid mismatch: {a.get('tid')}")
    if link_count != 1:
        raise Abort(f"desc YouTube link count = {link_count}, expected 1")
    if sid not in (0, None):
        raise Abort(f"archive unexpectedly in season {sid}")

    # ---- Step 3b: flip public via x/vu/web/edit ----
    view = archive_view(aid)
    vids = view.get("videos") or []
    if not vids:
        raise Abort("archive/view returned no videos")
    v0 = vids[0]
    cid_list = entry.get("cid_list") or []
    if cid_list and v0.get("cid") not in cid_list:
        raise Abort(f"cid mismatch: view {v0.get('cid')} vs cid_list {cid_list}")
    epayload = {"aid": aid, "bvid": bvid, "title": a.get("title"), "tid": a.get("tid"),
                "desc": a.get("desc"), "tag": a.get("tag"), "cover": a.get("cover"),
                "copyright": a.get("copyright"), "no_reprint": a.get("no_reprint"),
                "source": a.get("source"), "is_only_self": 0, "subtitle": {"open": 0},
                "videos": [{"title": a.get("title"), "desc": "",
                            "filename": v0.get("filename"), "cid": v0.get("cid")}]}
    for attempt in (1, 2):
        r = s.post("https://member.bilibili.com/x/vu/web/edit",
                   params={"t": int(time.time() * 1000), "csrf": CSRF},
                   json=epayload, timeout=60)
        sig = risk(r)
        if sig:
            raise Abort(f"RISK on edit/flip: {sig}")
        j = r.json()
        note("flip", {"attempt": attempt, "http": r.status_code, "code": j.get("code"),
                      "message": j.get("message")})
        if j.get("code") == 21070 and attempt == 1:
            print("21070 on flip - pausing 60s, retry once", flush=True)
            time.sleep(60)
            continue
        if j.get("code") != 0:
            raise Abort(f"flip failed code={j.get('code')} msg={j.get('message')}")
        break

    # ---- Step 3c: verify public + pubdate ----
    pub = None
    for i in range(8):
        time.sleep(8)
        arch = fetch_archives()
        a2 = (arch.get(aid) or (None, None))[0]
        if not a2:
            continue
        note("verify_public", {"attempt": i + 1, "is_only_self": a2.get("is_only_self"),
                               "state": a2.get("state"), "pubdate_raw": a2.get("pubdate")})
        if a2.get("is_only_self") == 0 and a2.get("state") == 0:
            pub = a2
            break
    if not pub:
        # last look: anonymous view for pubdate/visibility evidence
        r = anon.get("https://api.bilibili.com/x/web-interface/view",
                     params={"bvid": bvid}, timeout=30)
        try:
            aj = r.json()
        except Exception:
            aj = {}
        note("verify_public_anon", {"http": r.status_code, "code": aj.get("code"),
                                    "data_pubdate": (aj.get("data") or {}).get("pubdate")})
        raise Abort("archive did not reach is_only_self=0/state=0 in the verify window - see log")
    import datetime
    cst = datetime.timezone(datetime.timedelta(hours=8))
    pubdate_raw = pub.get("pubdate")
    pubdate_str = (datetime.datetime.fromtimestamp(pubdate_raw, cst).strftime("%Y-%m-%d %H:%M:%S CST")
                   if pubdate_raw else None)
    # anonymous public view as a second witness + pubdate cross-check
    r = anon.get("https://api.bilibili.com/x/web-interface/view",
                 params={"bvid": bvid}, timeout=30)
    try:
        aj = r.json(); acode = aj.get("code"); adata = aj.get("data") or {}
    except Exception:
        acode, adata = None, {}
    note("final", {"bvid": bvid, "aid": aid, "is_only_self": pub.get("is_only_self"),
                   "state": pub.get("state"), "pubdate_raw": pubdate_raw,
                   "pubdate": pubdate_str, "anon_code": acode,
                   "anon_pubdate": adata.get("pubdate"), "anon_title": adata.get("title")})
    LOG["result"] = {"bvid": bvid, "pubdate": pubdate_str, "state": pub.get("state"),
                     "is_only_self": pub.get("is_only_self"), "desc_link_count": link_count,
                     "season_id": sid}
    save_log()

    # ---- Step 4: delete draft after public verifies ----
    r = s.post("https://member.bilibili.com/x/vupre/web/draft/delete",
               data={"id": DRAFT_ID, "csrf": CSRF}, timeout=30)
    try:
        dcode = r.json().get("code")
    except Exception:
        dcode = None
    gone = draft_list_entry(DRAFT_ID) is None
    note("draft_delete", {"code": dcode, "absent_from_list": gone})
    LOG["result"]["draft_deleted"] = bool(dcode == 0 and gone)
    save_log()
    print("DONE", json.dumps(LOG["result"], ensure_ascii=False), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Abort as e:
        note("ABORT", {"error": str(e)})
        print(f"ABORT: {e}", flush=True)
        sys.exit(2)
