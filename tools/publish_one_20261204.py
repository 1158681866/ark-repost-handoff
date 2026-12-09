#!/usr/bin/env python3
"""Full publish flow for ONE item (LO 2026-12-04 flow):
draft -> private submit (x/vu/web/add, desc source-line stripped)
-> season episodes/add + verify -> subtitle attach (fix_subtitle.py shape)
-> flip public (x/vu/web/edit, mirrored payload + videos array, is_only_self 0)
-> verify public (is_only_self=0, state 0, season intact, subtitle listed)
-> delete the draft.

Usage: publish_one_20261204.py <item.json>
item.json: {draft_id, video_id, season_id, section_id, srt (abs path or null), label}
Prints one JSON result object. Exit codes: 0 ok, 3 risk stop, 4 ambiguous submit,
5 privacy fail, 6 item-level failure.
Submit pacing: enforces >=65s between x/vu/web/add calls via .last_submit_ts.
"""
import json, re, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
TS_FILE = BASE / ".last_submit_ts"
LOG_PATH = BASE / "publish_run_20261204_log.json"

item = json.loads(Path(sys.argv[1]).read_text())
DID, VID = item["draft_id"], item["video_id"]
SEASON, SECTION, SRT = item["season_id"], item["section_id"], item.get("srt")
rec = {"label": item.get("label"), "draft_id": DID, "video_id": VID,
       "season_id": SEASON, "fixes": []}

s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)
anon = requests.Session(); anon.headers.update({"User-Agent": UA["User-Agent"]})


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


def fail(code, msg):
    rec["ok"] = False
    rec["error"] = msg
    print(json.dumps(rec, ensure_ascii=False), flush=True)
    sys.exit(code)


def pace_submit():
    now = time.time()
    last = 0.0
    if TS_FILE.exists():
        try:
            last = float(TS_FILE.read_text().strip())
        except Exception:
            last = 0.0
    wait = 65 - (now - last)
    if wait > 0:
        time.sleep(wait)
    TS_FILE.write_text(str(time.time()))


def find_archive(aid, tries=5):
    for _ in range(tries):
        for pn in (1, 2, 3):
            r = s.get("https://member.bilibili.com/x/web/archives",
                      params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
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


def attach_subtitle(bvid, cid):
    payload = parse_srt_bcc(SRT)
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


def subtitle_listed(aid, cid):
    try:
        r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": aid, "cid": cid}, timeout=30)
        j = r.json()
    except Exception:
        return []
    subs = ((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or []
    return [x.get("lan") for x in subs]


# ---------- 1. submit private ----------
r = s.get("https://member.bilibili.com/x/vupre/web/draft/view", params={"id": DID}, timeout=30)
d = r.json().get("data") or {}
if not d:
    fail(6, f"draft/view empty for {DID}")
rec["title"] = d.get("title")
source = d.get("source") or f"https://youtu.be/{VID}"
payload = {k: v for k, v in d.items() if k != "mid"}
payload["id"] = DID
payload["is_only_self"] = 1
if item.get("title_override"):
    payload["title"] = item["title_override"]
    rec["fixes"].append(f"title overridden at submit: {item['title_override']}")
desc = d.get("desc") or ""
if desc.startswith(source + "\n"):
    payload["desc"] = desc[len(source) + 1:]
    rec["fixes"].append("desc source-line stripped before submit")

def ensure_cover_hosted():
    """Submit rejects external cover URLs (code 21008). If the draft cover is
    not Bilibili-hosted, upload the identical image via the article route and
    swap the URL (content unchanged)."""
    cover = payload.get("cover") or ""
    if "hdslb.com" in cover or "bilibili" in cover:
        return
    url = "https:" + cover if cover.startswith("//") else cover
    img = requests.get(url, headers={"User-Agent": UA["User-Agent"]}, timeout=60)
    img.raise_for_status()
    r = s.post("https://api.bilibili.com/x/upload/web/image",
               files={"file": ("cover.jpg", img.content, "image/jpeg")},
               data={"bucket": "article", "csrf": CSRF}, timeout=60)
    sig = risk(r)
    if sig:
        fail(3, f"RISK on cover upload: {sig}")
    j = r.json()
    if j.get("code") != 0:
        fail(6, f"cover upload failed code={j.get('code')} msg={j.get('message')}")
    new_url = (j.get("data") or {}).get("location") or (j.get("data") or {}).get("url")
    payload["cover"] = new_url
    rec["fixes"].append(f"cover re-hosted to Bilibili (was external): {new_url}")


ensure_cover_hosted()

aid = bvid = None
for attempt in (1, 2):
    pace_submit()
    try:
        r = s.post("https://member.bilibili.com/x/vu/web/add",
                   params={"t": int(time.time() * 1000), "csrf": CSRF}, json=payload, timeout=120)
    except requests.RequestException as e:
        fail(4, f"submit raised {type(e).__name__}: outcome ambiguous, NOT retried")
    sig = risk(r)
    if sig:
        fail(3, f"RISK on submit: {sig} | {r.text[:300]}")
    j = r.json()
    if j.get("code") == 21070 and attempt == 1:
        rec["fixes"].append("hit 21070 on submit; paused and retried once")
        time.sleep(65)
        continue
    if j.get("code") != 0:
        fail(6, f"submit failed code={j.get('code')} msg={j.get('message')} body={r.text[:300]}")
    aid = (j.get("data") or {}).get("aid")
    bvid = (j.get("data") or {}).get("bvid")
    break
rec["aid"], rec["bvid"] = aid, bvid
time.sleep(4)
a, entry = find_archive(aid)
if not a:
    fail(6, f"archive {aid} not found after submit")
cid_list = entry.get("cid_list") or []
cid = cid_list[0] if cid_list else None
rec["cid"] = cid
rec["archive_state"] = a.get("state")
rec["desc_link_count"] = (a.get("desc") or "").count(f"https://youtu.be/{VID}")
if a.get("is_only_self") != 1:
    fail(5, f"PRIVACY FAIL: is_only_self={a.get('is_only_self')} after submit")
rec["private_verified"] = True
if rec["desc_link_count"] != 1:
    rec["fixes"].append(f"WARNING desc link count = {rec['desc_link_count']}")

# ---------- 2. season add ----------
r = s.post("https://member.bilibili.com/x2/creative/web/season/section/episodes/add",
           params={"csrf": CSRF},
           json={"sectionId": SECTION, "episodes": [{"title": a.get("title"), "aid": aid, "cid": cid,
                                                      "charging_pay": 0, "member_first": 0,
                                                      "limited_free": False}]}, timeout=30)
sig = risk(r)
if sig:
    fail(3, f"RISK on season add: {sig}")
j = r.json()
rec["season_add_code"] = j.get("code")
time.sleep(3)
got_season = season_of(aid)
rec["season_verified"] = (got_season == SEASON)
if j.get("code") == 0:
    rec["fixes"].append(f"added to season {SEASON} via episodes/add (verify: season/aid -> {got_season})")
else:
    rec["fixes"].append(f"season add returned code {j.get('code')}: {j.get('message')}")

# ---------- 2b. sequential-gate wait: archive must reach state 0 before subtitle/flip ----------
import os as _os
if _os.environ.get("PUBLISH_WAIT_STATE0") == "1":
    deadline = time.time() + 6 * 3600
    while True:
        a_w, _e = find_archive(aid)
        st = a_w.get("state") if a_w else None
        rec.setdefault("state_waits", []).append(st)
        if st == 0:
            break
        if time.time() > deadline:
            rec["gate"] = f"STUCK at processing gate: state={st} after 6h wait"
            print(json.dumps(rec, ensure_ascii=False), flush=True)
            sys.exit(7)
        time.sleep(240)

# ---------- 3. subtitle attach ----------
if SRT:
    cues, code, body = attach_subtitle(bvid, cid)
    rec["subtitle_cues"] = cues
    rec["subtitle_save_code"] = code
    rec["fixes"].append(f"subtitle attach save code={code} ({cues} cues)")
    if code != 0:
        rec["subtitle_save_body"] = body

# ---------- 3b. HOLD mode: stop at the private gate (LO 2026-12-04 discipline) ----------
import os
if os.environ.get("PUBLISH_NO_FLIP") == "1":
    rec["gate"] = "private-submitted; flip HELD pending subtitle-gap confirmation"
    rec["ok"] = bool(rec.get("private_verified") and rec.get("season_verified"))
    print(json.dumps(rec, ensure_ascii=False), flush=True)
    log = json.loads(LOG_PATH.read_text()) if LOG_PATH.exists() else {}
    log[VID] = rec
    LOG_PATH.write_text(json.dumps(log, ensure_ascii=False, indent=1))
    sys.exit(0 if rec["ok"] else 6)

# ---------- 3c. gate: in WAIT mode, subtitle must be LISTED before any flip ----------
if _os.environ.get("PUBLISH_WAIT_STATE0") == "1" and SRT:
    listed = False
    for _ in range(8):
        lans = subtitle_listed(aid, cid)
        if any(str(x).startswith("zh") for x in lans if x):
            listed = True
            rec["subtitle_tracks_preflip"] = lans
            break
        time.sleep(120)
    rec["subtitle_listed_preflip"] = listed
    if not listed:
        rec["gate"] = "STUCK at subtitle gate: attached but zh track not listed pre-flip; NOT flipped"
        print(json.dumps(rec, ensure_ascii=False), flush=True)
        log = json.loads(LOG_PATH.read_text()) if LOG_PATH.exists() else {}
        log[VID] = rec
        LOG_PATH.write_text(json.dumps(log, ensure_ascii=False, indent=1))
        sys.exit(7)

# ---------- 4. flip public ----------
r = s.get("https://member.bilibili.com/x/vupre/web/archive/view", params={"aid": aid}, timeout=30)
view = r.json().get("data") or {}
vids = view.get("videos") or []
if not vids:
    fail(6, "archive/view returned no videos; cannot build flip payload")
v0 = vids[0]
edit = {"aid": aid, "bvid": bvid, "title": a.get("title"), "tid": a.get("tid"),
        "desc": a.get("desc"), "tag": a.get("tag"), "cover": a.get("cover"),
        "copyright": a.get("copyright"), "no_reprint": a.get("no_reprint"),
        "source": a.get("source"), "is_only_self": 0, "season_id": SEASON,
        "subtitle": {"open": 0},
        "videos": [{"title": a.get("title"), "desc": "",
                    "filename": v0.get("filename"), "cid": v0.get("cid")}]}
for attempt in (1, 2):
    r = s.post("https://member.bilibili.com/x/vu/web/edit",
               params={"t": int(time.time() * 1000), "csrf": CSRF}, json=edit, timeout=60)
    sig = risk(r)
    if sig:
        fail(3, f"RISK on flip edit: {sig}")
    j = r.json()
    if j.get("code") == 21070 and attempt == 1:
        rec["fixes"].append("hit 21070 on flip; paused 60s and retried once")
        time.sleep(60)
        continue
    break
rec["flip_code"] = j.get("code")
if j.get("code") != 0:
    fail(6, f"flip failed code={j.get('code')} msg={j.get('message')} body={r.text[:300]}")
time.sleep(4)

# ---------- 5. verify public ----------
a2, _ = find_archive(aid)
rec["after_is_only_self"] = a2.get("is_only_self") if a2 else None
rec["after_state"] = a2.get("state") if a2 else None
rec["season_after_flip"] = season_of(aid)
try:
    rr = anon.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": bvid}, timeout=30)
    rec["anon_code"] = rr.json().get("code")
except Exception:
    rec["anon_code"] = None
if SRT:
    lans = subtitle_listed(aid, cid)
    if not any(str(x).startswith("zh") for x in lans if x):
        time.sleep(5)
        lans = subtitle_listed(aid, cid)
    rec["subtitle_tracks"] = lans
    rec["subtitle_listed"] = any(str(x).startswith("zh") for x in lans if x)
    if not rec["subtitle_listed"]:
        cues, code, body = attach_subtitle(bvid, cid)
        rec["fixes"].append(f"subtitle not listed post-flip; re-attached (code={code})")
        time.sleep(5)
        lans = subtitle_listed(aid, cid)
        rec["subtitle_tracks"] = lans
        rec["subtitle_listed"] = any(str(x).startswith("zh") for x in lans if x)
rec["after_state_desc"] = a2.get("state_desc") if a2 else None
# state 0 = open; negative states with desc 审核中 (observed -1 and -30) = flipped, review pending
rec["flipped_public"] = (rec["after_is_only_self"] == 0 and
                         (rec["after_state"] == 0 or rec.get("after_state_desc") == "审核中"))

# ---------- 6. delete draft ----------
r = s.post("https://member.bilibili.com/x/vupre/web/draft/delete",
           data={"id": DID, "csrf": CSRF}, timeout=30)
rec["draft_delete_code"] = r.json().get("code")
time.sleep(2)
r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
ids = {x["id"] for x in (r.json().get("data") or [])}
rec["draft_gone"] = DID not in ids
rec["box_count"] = len(ids)

rec["ok"] = bool(rec["flipped_public"] and rec["draft_gone"])
print(json.dumps(rec, ensure_ascii=False), flush=True)
log = json.loads(LOG_PATH.read_text()) if LOG_PATH.exists() else {}
log[VID] = rec
LOG_PATH.write_text(json.dumps(log, ensure_ascii=False, indent=1))
sys.exit(0 if rec["ok"] else 6)
