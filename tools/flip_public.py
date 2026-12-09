#!/usr/bin/env python3
"""Flip the 15 privately-submitted archives to public (LO approved 2026-12-03).

Method mirrors the 2026-12-01 proven edit: POST x/vu/web/edit with the full
mirrored payload + videos array (cid+filename) or it returns 21011.
Only is_only_self changes (1 -> 0); every other field goes back as stored.

Usage:
  python3 flip_public.py probe   -> read-only: print stored fields + filename/cid for all 15
  python3 flip_public.py one     -> flip queue #1 only, verify all 3 gates
  python3 flip_public.py rest    -> flip remaining 14, verify each; #9 extras + draft delete
"""
import json, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/platform/upload-manager/article",
      "Origin": "https://member.bilibili.com"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
LOG_PATH = BASE / "flip_public_20261203_log.json"
SEASON_ID = 5279352

ITEMS = [  # queue, aid, bvid
    (1, 117693361494705, "BV1ZR1TzmEjg"),
    (2, 117693378204980, "BV19p1TzzEMa"),
    (3, 117693378338782, "BV1Yp1Tz6EeX"),
    (4, 117693394984747, "BV19H1TzgEWC"),
    (5, 117693395049076, "BV15H1Tz3EN2"),
    (6, 117693394982332, "BV19H1TzgEUD"),
    (7, 117693411760138, "BV1Qx1TzqEEB"),
    (8, 117693411761751, "BV1Qx1TzqEMq"),
    (9, 117693411891619, "BV1ax1TzBEJp"),
    (10, 117693428604363, "BV1Gs1TzuEVz"),
    (11, 117693445380120, "BV1jj1TzyEKL"),
    (13, 117693445314657, "BV1dj1TzCEqg"),
    (14, 117693445312938, "BV1oj1TzCEjB"),
    (16, 117693445313016, "BV1oj1TzCEL7"),
    (17, 117693462091077, "BV1oL1Tz5Eks"),
]

s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)
anon = requests.Session()
anon.headers.update({"User-Agent": UA["User-Agent"]})


def load_log():
    return json.loads(LOG_PATH.read_text()) if LOG_PATH.exists() else {"items": {}}


def save_log(log):
    LOG_PATH.write_text(json.dumps(log, ensure_ascii=False, indent=1))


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
        return f"risk code {code}: {msg}"
    for kw in ("验证码", "风控", "风险"):
        if kw in msg:
            return f"risk keyword: {msg}"
    return None


def fetch_archives():
    out = {}
    for pn in range(1, 6):
        r = s.get("https://member.bilibili.com/x/web/archives",
                  params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
        sig = risk(r)
        if sig:
            raise SystemExit(f"RISK STOP on archives read: {sig}")
        for entry in (r.json().get("data") or {}).get("arc_audits") or []:
            a = entry.get("Archive") or {}
            if a.get("aid"):
                out[a["aid"]] = (a, entry)
        if len(out) >= 15:
            # keep paging anyway is unnecessary; all targets are recent
            pass
    return out


def archive_view(aid):
    r = s.get("https://member.bilibili.com/x/vupre/web/archive/view",
              params={"aid": aid}, timeout=30)
    sig = risk(r)
    if sig:
        raise SystemExit(f"RISK STOP on archive/view: {sig}")
    return r.json().get("data") or {}


def season_of(aid):
    r = s.get("https://member.bilibili.com/x2/creative/web/season/aid",
              params={"id": aid}, timeout=30)
    j = r.json()
    d = j.get("data") or {}
    return j.get("code"), (d.get("id") if isinstance(d, dict) else None)


def anon_view_code(bvid):
    r = anon.get("https://api.bilibili.com/x/web-interface/view",
                 params={"bvid": bvid}, timeout=30)
    try:
        return r.status_code, r.json().get("code")
    except Exception:
        return r.status_code, None


def anon_page_visible(bvid, title):
    """Anonymous www page check. api.bilibili.com returns 412 anti-bot pages
    for ALL anonymous calls from this network (verified with a still-private
    control video), so it cannot discriminate. The www video page can:
    public -> page <title> carries the video title; private -> 「视频去哪了呢？」."""
    import re
    r = anon.get(f"https://www.bilibili.com/video/{bvid}", timeout=30)
    m = re.search(r"<title[^>]*>(.*?)</title>", r.text)
    page_title = m.group(1) if m else ""
    return r.status_code, page_title, (title in page_title)


def do_flip(q, aid, bvid, arch_map, log):
    a, entry = arch_map[aid]
    view = archive_view(aid)
    vids = view.get("videos") or []
    if not vids:
        return {"ok": False, "error": "archive/view returned no videos"}
    v0 = vids[0]
    cid_list = entry.get("cid_list") or []
    rec = {"queue": q, "aid": aid, "bvid": bvid,
           "filename": v0.get("filename"), "cid": v0.get("cid"),
           "cid_list": cid_list,
           "before": {"is_only_self": a.get("is_only_self"), "state": a.get("state"),
                      "title": a.get("title"), "desc": a.get("desc"),
                      "tag": a.get("tag"), "cover": a.get("cover")}}
    if cid_list and v0.get("cid") not in cid_list:
        rec["ok"] = False
        rec["error"] = f"cid mismatch: view cid {v0.get('cid')} not in cid_list {cid_list}"
        return rec
    payload = {"aid": aid, "bvid": bvid, "title": a.get("title"), "tid": a.get("tid"),
               "desc": a.get("desc"), "tag": a.get("tag"), "cover": a.get("cover"),
               "copyright": a.get("copyright"), "no_reprint": a.get("no_reprint"),
               "source": a.get("source"),
               "is_only_self": 0, "season_id": SEASON_ID, "subtitle": {"open": 0},
               "videos": [{"title": a.get("title"), "desc": "",
                           "filename": v0.get("filename"), "cid": v0.get("cid")}]}
    for attempt in (1, 2):
        r = s.post("https://member.bilibili.com/x/vu/web/edit",
                   params={"t": int(time.time() * 1000), "csrf": CSRF},
                   json=payload, timeout=60)
        sig = risk(r)
        if sig:
            rec["ok"] = False
            rec["error"] = f"RISK STOP: {sig}"
            rec["edit_body"] = r.text[:400]
            return rec
        try:
            j = r.json()
        except Exception:
            rec["ok"] = False
            rec["error"] = "non-JSON edit response"
            rec["edit_body"] = r.text[:400]
            return rec
        rec["edit_http"] = r.status_code
        rec["edit_code"] = j.get("code")
        rec["edit_message"] = j.get("message")
        if j.get("code") == 21070 and attempt == 1:
            print(f"  #{q} hit 21070, pausing 60s and retrying once", flush=True)
            time.sleep(60)
            continue
        break
    if rec.get("edit_code") != 0:
        rec["ok"] = False
        return rec
    time.sleep(4)
    return rec


def verify_flip(q, aid, bvid, rec, check_season=False):
    arch_map = fetch_archives()
    a2 = (arch_map.get(aid) or (None, None))[0]
    if not a2:
        rec["verify"] = {"error": "archive not found on re-read"}
        rec["ok"] = False
        return rec
    v = {"is_only_self": a2.get("is_only_self"), "state": a2.get("state"),
         "title_same": a2.get("title") == rec["before"]["title"],
         "desc_same": a2.get("desc") == rec["before"]["desc"],
         "tag_same": a2.get("tag") == rec["before"]["tag"],
         "cover_same": a2.get("cover") == rec["before"]["cover"]}
    http, code = anon_view_code(bvid)
    v["anon_api_http"] = http
    v["anon_api_code"] = code
    p_http, p_title, p_match = anon_page_visible(bvid, rec["before"]["title"])
    v["anon_page_http"] = p_http
    v["anon_page_title"] = p_title[:80]
    v["public_visible"] = p_match
    if check_season:
        sc, sid = season_of(aid)
        v["season_code"] = sc
        v["season_id"] = sid
        v["season_ok"] = (sid == SEASON_ID)
    rec["verify"] = v
    rec["ok"] = (v["is_only_self"] == 0 and v["public_visible"]
                 and v["title_same"] and v["desc_same"]
                 and (v.get("season_ok", True)))
    return rec


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "probe"
    log = load_log()
    arch_map = fetch_archives()
    missing = [q for q, aid, _ in ITEMS if aid not in arch_map]
    if missing:
        print("archives not found for queues:", missing)
        return
    if mode == "probe":
        for q, aid, bvid in ITEMS:
            a, entry = arch_map[aid]
            view = archive_view(aid)
            v0 = (view.get("videos") or [{}])[0]
            print(f"#{q} {bvid} aid={aid} is_only_self={a.get('is_only_self')} state={a.get('state')} "
                  f"cid_list={entry.get('cid_list')} view_cid={v0.get('cid')} filename={v0.get('filename')}")
        return
    if mode == "one":
        q, aid, bvid = ITEMS[0]
        rec = do_flip(q, aid, bvid, arch_map, log)
        if rec.get("edit_code") == 0:
            rec = verify_flip(q, aid, bvid, rec, check_season=True)
        else:
            rec.setdefault("ok", False)
        log["items"][str(q)] = rec
        save_log(log)
        print(json.dumps(rec, ensure_ascii=False, indent=1)[:2000])
        print("RESULT #1:", "PASS" if rec.get("ok") else "FAIL — STOP")
        return
    if mode == "verify1":
        q, aid, bvid = ITEMS[0]
        rec = log["items"].get(str(q))
        if not rec:
            print("no #1 record in log"); return
        rec = verify_flip(q, aid, bvid, rec, check_season=True)
        log["items"][str(q)] = rec
        save_log(log)
        print(json.dumps(rec.get("verify"), ensure_ascii=False, indent=1))
        print("RESULT #1 re-verify:", "PASS" if rec.get("ok") else "FAIL")
        return
    if mode == "rest":
        for q, aid, bvid in ITEMS[1:]:
            if str(q) in log["items"] and log["items"][str(q)].get("ok"):
                print(f"#{q} already flipped ok, skipping")
                continue
            print(f"flipping #{q} {bvid} ...", flush=True)
            arch_map = fetch_archives()
            rec = do_flip(q, aid, bvid, arch_map, log)
            if rec.get("edit_code") == 0:
                rec = verify_flip(q, aid, bvid, rec, check_season=(q in (9, 17)))
            else:
                rec.setdefault("ok", False)
            log["items"][str(q)] = rec
            save_log(log)
            print(f"  #{q}: edit_code={rec.get('edit_code')} ok={rec.get('ok')} "
                  f"verify={json.dumps(rec.get('verify'), ensure_ascii=False)}", flush=True)
            if not rec.get("ok"):
                print(f"STOP: #{q} failed — not continuing. error={rec.get('error')}")
                return
            time.sleep(10)
        print("ALL REST DONE")
        return
    print("unknown mode")


if __name__ == "__main__":
    main()
