#!/usr/bin/env python3
"""Finish other-type #19 (GroKRnnLWvo) from its draft: verify draft ->
private submit (x/vu/web/add) -> season verify (9718492) -> poll to
attachable state (-50/0) -> attach bilingual SRT -> spaced player/v2 zh
verification -> flip public (order flexibility: #18 is 2026-05-11, #19 is
2026-05-13, 2 days apart, so #19 may flip first if #18 is only still
settling; a STUCK #18 halts the flip) -> full public verify -> delete draft
+ both local video copies. Exit 7 = stuck gate, exit 3 = risk signal.
Draft id is read from work/GroKRnnLWvo/draft_id.txt at runtime."""
import json, re, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work"
VID = "GroKRnnLWvo"
W = WORK / VID
DID = int((W / "draft_id.txt").read_text().strip())
SEASON = 9718492
SECTION = 10903664
SRT = W / "full_bilingual_bili.srt"
DURATION = 3388
TITLE = "方舟生存飞升 Etholdir组织了中世纪奇幻建造挑战赛·3"
YT = f"https://youtu.be/{VID}"
CID_DRAFT = None  # filled from draft view
M18_AID = 117742602558127
OUT = BASE / "finish_m19_result.json"

cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

rec = {"label": "m19 建造比赛 中世纪奇幻·3", "draft_id": DID, "video_id": VID,
       "season_id": SEASON, "steps": []}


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


def anon_view(bvid, tries=3):
    for i in range(tries):
        try:
            r = requests.get("https://api.bilibili.com/x/web-interface/view",
                             params={"bvid": bvid},
                             headers={"User-Agent": UA["User-Agent"]}, timeout=30)
            try:
                j = r.json()
                return {"http": r.status_code, "code": j.get("code"),
                        "message": j.get("message"),
                        "pubdate": (j.get("data") or {}).get("pubdate") if isinstance(j.get("data"), dict) else None,
                        "state": (j.get("data") or {}).get("state") if isinstance(j.get("data"), dict) else None}
            except Exception:
                if i == tries - 1:
                    return {"http": r.status_code, "code": None, "raw": r.text[:120]}
        except Exception as e:
            if i == tries - 1:
                return {"http": None, "code": None, "raw": f"err {type(e).__name__}"}
        time.sleep(5)
    return {"http": None, "code": None, "raw": "unreachable"}


def draft_list():
    r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
    sig = risk(r)
    if sig:
        fail(3, f"RISK on draft/list: {sig}")
    return r.json().get("data") or []


def draft_view(did):
    r = s.get("https://member.bilibili.com/x/vupre/web/draft/view", params={"id": did}, timeout=30)
    d = r.json().get("data") or {}
    if not d:
        fail(6, f"draft/view empty for {did}: {r.text[:200]}")
    return d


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


def find_archive_by_cid(cid):
    for pn in (1, 2, 3, 4):
        r = s.get("https://member.bilibili.com/x/web/archives",
                  params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
        sig = risk(r)
        if sig:
            fail(3, f"RISK on archives list: {sig}")
        for entry in (r.json().get("data") or {}).get("arc_audits") or []:
            a = entry.get("Archive") or {}
            if cid in (entry.get("cid_list") or []) or a.get("title") == TITLE:
                return a, entry
    return None, None


def latest_submit_age():
    newest = 0
    r = s.get("https://member.bilibili.com/x/web/archives",
              params={"pn": 1, "ps": 50, "status": "all"}, timeout=30)
    for entry in (r.json().get("data") or {}).get("arc_audits") or []:
        a = entry.get("Archive") or {}
        ct = a.get("ctime") or 0
        if ct > newest:
            newest = ct
    return (time.time() - newest) if newest else 9999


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


# ---------- 1. verify draft ----------
drafts = draft_list()
mine = [d for d in drafts if d["id"] == DID]
log_step("draft_list", box_count=len(drafts), found=bool(mine),
         validate=mine[0].get("validate") if mine else None)
if not mine:
    fail(7, f"STUCK: draft {DID} not in draft list")
if not mine[0].get("validate"):
    fail(7, f"STUCK: draft {DID} validate=False — video behind draft EXPIRED.")
d = draft_view(DID)
CID_DRAFT = (d.get("videos") or [{}])[0].get("cid")
log_step("draft_view", tid=d.get("tid"), season_id=d.get("season_id"),
         cover=d.get("cover"), title=d.get("title"),
         desc_link_count=(d.get("desc") or "").count(YT),
         source=d.get("source"), cid=CID_DRAFT)
if d.get("tid") != 65 or d.get("season_id") != SEASON:
    fail(7, f"STUCK: draft fields wrong tid={d.get('tid')} season_id={d.get('season_id')}")
if (d.get("desc") or "").count(YT) != 1:
    fail(7, f"STUCK: draft desc link count {(d.get('desc') or '').count(YT)} != 1")
rec["draft_cover"] = d.get("cover")
rec["cid_draft"] = CID_DRAFT

# ---------- duplicate-submit guard ----------
if CID_DRAFT:
    a_dup, _ = find_archive_by_cid(CID_DRAFT)
    if a_dup:
        fail(7, f"STUCK: archive already exists for this cid/title: aid={a_dup.get('aid')} "
                f"bvid={a_dup.get('bvid')} state={a_dup.get('state')}. NOT duplicate-submitting.")

# ---------- 2. cross-line spacing ----------
age = latest_submit_age()
log_step("spacing_check", seconds_since_latest_submit=round(age, 1))
if age < 75:
    wait = 75 - age
    log_step("spacing_wait", seconds=round(wait, 1))
    time.sleep(wait)

# ---------- 3. private submit ----------
source = d.get("source") or YT
payload = {k: v for k, v in d.items() if k != "mid"}
payload["id"] = DID
payload["is_only_self"] = 1
desc = d.get("desc") or ""
if desc.startswith(source + "\n"):
    payload["desc"] = desc[len(source) + 1:]
submit_code = None
for attempt in (1, 2):
    r = s.post("https://member.bilibili.com/x/vu/web/add",
               params={"t": int(time.time() * 1000), "csrf": CSRF}, json=payload, timeout=120)
    sig = risk(r)
    if sig:
        fail(3, f"RISK on submit: {sig}")
    j = r.json()
    submit_code = j.get("code")
    if submit_code == 21070 and attempt == 1:
        log_step("submit_21070_retry")
        time.sleep(65)
        continue
    break
log_step("submit", code=submit_code, message=j.get("message"), body=r.text[:300])
if submit_code != 0:
    fail(6, f"submit failed code={submit_code} msg={j.get('message')} body={r.text[:400]}")
data = j.get("data") or {}
AID = data.get("aid"); BVID = data.get("bvid")
rec["aid"] = AID; rec["bvid"] = BVID
if not AID or not BVID:
    fail(6, f"submit code 0 but no aid/bvid in data: {r.text[:300]}")
time.sleep(4)
a, entry = find_archive(AID)
if not a:
    fail(6, f"archive {AID} not found in upload-manager list after submit")
cid_list = entry.get("cid_list") or []
CID = cid_list[0] if cid_list else None
rec["cid"] = CID
log_step("archive_verify", is_only_self=a.get("is_only_self"), state=a.get("state"),
         state_desc=a.get("state_desc"), tid=a.get("tid"),
         desc_link_count=(a.get("desc") or "").count(YT), cid=CID)
if a.get("is_only_self") != 1:
    fail(6, f"PRIVACY GATE FAIL: is_only_self={a.get('is_only_self')} aid={AID} bvid={BVID}")
anon = anon_view(BVID)
rec["anon_code_private"] = anon.get("code")
log_step("anon_private", anon=anon)
if anon.get("code") == 0:
    fail(6, f"PRIVACY GATE FAIL: anonymous view returned code 0 for {BVID}")
if (a.get("desc") or "").count(YT) != 1:
    fail(7, f"STUCK: stored desc link count {(a.get('desc') or '').count(YT)} != 1")
rec["private_confirmed"] = True

# ---------- 4. season verify (add if omitted) ----------
sid = season_of(AID)
log_step("season_check", season=sid)
if sid != SEASON:
    sj = season_add(AID, CID)
    log_step("season_add", code=sj.get("code"), message=sj.get("message"),
             body=json.dumps(sj, ensure_ascii=False)[:300])
    time.sleep(3)
    sid = season_of(AID)
    log_step("season_recheck", season=sid)
    if sid != SEASON:
        fail(7, f"STUCK: season membership not {SEASON} after add (got {sid})")
rec["season_ok"] = True

# ---------- 5. poll to attachable state ----------
deadline = time.time() + 2 * 3600
state = None
while time.time() < deadline:
    a, _ = find_archive(AID)
    if not a:
        fail(6, "archive not found while waiting for attachable state")
    state = a.get("state")
    log_step("state_poll", state=state, is_only_self=a.get("is_only_self"),
             state_desc=a.get("state_desc"))
    if state == -50 or (state == 0 and a.get("is_only_self") == 1):
        break
    if state in (-2, -3, -4, -6, -7, -8, -9, -10):
        fail(7, f"STUCK: archive in reject state {state} ({a.get('state_desc')})")
    time.sleep(60)
else:
    fail(7, f"STUCK: archive never reached -50 (last state {state}) after 2h")
rec["state_at_attach"] = state

# ---------- 6. attach subtitles ----------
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

# ---------- 7. spaced player/v2 verification ----------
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

# ---------- 8. flip public (order-flexibility gate vs #18) ----------
a, _ = find_archive(AID)
if not a or a.get("is_only_self") != 1:
    fail(6, f"pre-flip archive check failed: {a}")
a18, _ = find_archive(M18_AID)
if a18:
    log_step("m18_gate_check", is_only_self=a18.get("is_only_self"), state=a18.get("state"),
             state_desc=a18.get("state_desc"))
    if a18.get("state") in (-2, -3, -4, -6, -7, -8, -9, -10):
        fail(7, f"STUCK: #18 in reject state {a18.get('state')} — flips halted past it")
    m18_public = a18.get("is_only_self") == 0 and a18.get("state") == 0
    rec["m18_public_before_m19_flip"] = m18_public
    if not m18_public:
        log_step("order_flexibility_flip",
                 note="#18 still settling (private); #19 flips first under 7-day order flexibility (orig dates 2026-05-11 vs 2026-05-13)")
else:
    log_step("m18_gate_check", note="archive for #18 not found; proceeding on #19's own gates")
view = s.get("https://member.bilibili.com/x/vupre/web/archive/view", params={"aid": AID}, timeout=30)
vdata = view.json().get("data") or {}
vids = vdata.get("videos") or []
if not vids:
    fail(6, "archive/view returned no videos; cannot build flip payload")
v0 = vids[0]
edit = {"aid": AID, "bvid": BVID, "title": a.get("title"), "tid": a.get("tid"),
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
        log_step("flip_21070_retry")
        time.sleep(60)
        continue
    break
log_step("flip_edit", code=j.get("code"), message=j.get("message"))
if j.get("code") != 0:
    fail(6, f"flip failed code={j.get('code')} msg={j.get('message')} body={r.text[:300]}")
rec["flip_code"] = j.get("code")

# ---------- 9. full public verify ----------
time.sleep(5)
a2 = None
for i in range(20):
    a2, _ = find_archive(AID)
    log_step("postflip_poll", n=i + 1, state=a2.get("state") if a2 else None,
             is_only_self=a2.get("is_only_self") if a2 else None,
             state_desc=a2.get("state_desc") if a2 else None)
    if a2 and a2.get("is_only_self") == 0 and a2.get("state") == 0:
        break
    time.sleep(30)
rec["after_is_only_self"] = a2.get("is_only_self") if a2 else None
rec["after_state"] = a2.get("state") if a2 else None
rec["after_state_desc"] = a2.get("state_desc") if a2 else None
rec["pubdate"] = a2.get("pubdate") if a2 else None
if not (a2 and a2.get("is_only_self") == 0 and a2.get("state") == 0):
    fail(7, f"STUCK: post-flip gates not met (is_only_self={rec['after_is_only_self']}, state={rec['after_state']})")
rec["season_after_flip"] = season_of(AID)
rec["season_ok_after_flip"] = (rec["season_after_flip"] == SEASON)
rec["desc_link_count_after_flip"] = (a2.get("desc") or "").count(YT)
post_reads = []
listed_post = False
for i in range(6):
    lans = tracks(AID, CID)
    post_reads.append(lans)
    log_step("subtitle_read_postflip", n=i + 1, tracks=lans)
    if any(str(x).startswith("zh") for x in lans if x):
        listed_post = True
        break
    time.sleep(30)
rec["subtitle_reads_postflip"] = post_reads
rec["subtitle_listed_postflip"] = listed_post
if not listed_post:
    cues, code, body = attach_subtitle(BVID, CID)
    log_step("subtitle_reattach_postflip", cues=cues, code=code, body=body[:200])
    if code == 0:
        time.sleep(60)
        for i in range(6):
            lans = tracks(AID, CID)
            post_reads.append(lans)
            log_step("subtitle_read_postflip_retry", n=i + 1, tracks=lans)
            if any(str(x).startswith("zh") for x in lans if x):
                listed_post = True
                break
            time.sleep(30)
        rec["subtitle_reads_postflip"] = post_reads
        rec["subtitle_listed_postflip"] = listed_post
if not listed_post:
    fail(7, "STUCK: zh track not listed post-flip after re-attach")
anon2 = anon_view(BVID)
rec["anon_code"] = anon2.get("code")
rec["anon_state"] = anon2.get("state")
rec["anon_pubdate"] = anon2.get("pubdate")
log_step("anon_public", anon=anon2)

# ---------- 10. delete draft + local copies ----------
r = s.post("https://member.bilibili.com/x/vupre/web/draft/delete",
           data={"id": DID, "csrf": CSRF}, timeout=30)
rec["draft_delete_code"] = r.json().get("code")
time.sleep(2)
ids = {x["id"] for x in draft_list()}
rec["draft_gone"] = DID not in ids
rec["box_count"] = len(ids)
for name in ("video_400.mp4", "video_bilibili.mp4", "audio_140.m4a"):
    p = W / name
    if p.exists():
        p.unlink()
        log_step("local_deleted", file=name)
rec["local_copies_deleted"] = not (W / "video_400.mp4").exists() and not (W / "video_bilibili.mp4").exists()

rec["ok"] = bool(rec.get("after_is_only_self") == 0 and rec.get("after_state") == 0
                 and rec.get("season_ok_after_flip") and rec.get("subtitle_listed_postflip")
                 and rec.get("draft_gone") and rec.get("desc_link_count_after_flip") == 1)
OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
print(json.dumps({"ok": rec["ok"], "bvid": BVID, "aid": AID,
                  "pubdate": rec.get("pubdate")}, ensure_ascii=False), flush=True)
sys.exit(0 if rec["ok"] else 6)
