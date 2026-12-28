#!/usr/bin/env python3
"""Submit-only fast-track ImSammieeee 方舟生存飞升 龙之国度麒麟驯服攻略: re-verify draft -> private submit
(x/vu/web/add) -> season verify. Then END (next run finishes it once -50).
Adapted from submit_q70_run.py (same flow). NEVER re-uploads or duplicate-submits.
Exit 7 = stuck gate (report at once), exit 3 = risk signal."""
import json, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work"
VID = "1w6iMCzNgJE"
DID = 4278291
SEASON = 9789933
SECTION = None
TITLE = "方舟生存飞升 龙之国度麒麟驯服攻略"
YT = f"https://youtu.be/{VID}"
CID_DRAFT = 44510416634
OUT = BASE / "submit_fasttrack_qilin_run.json"

cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

rec = {"label": "fast-track 方舟生存飞升 龙之国度麒麟驯服攻略 (SUBMIT ONLY)", "draft_id": DID, "video_id": VID,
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


# ---------- 1. re-verify draft ----------
drafts = draft_list()
mine = [d for d in drafts if d["id"] == DID]
log_step("draft_list", box_count=len(drafts), found=bool(mine),
         validate=mine[0].get("validate") if mine else None)
if not mine:
    fail(7, "STUCK: draft not in draft list (deleted or expired shell?)")
if not mine[0].get("validate"):
    fail(7, "STUCK: draft validate=False — video behind draft EXPIRED. "
            "Needs re-download + re-upload; do not submit.")
d = draft_view(DID)
log_step("draft_view", tid=d.get("tid"), season_id=d.get("season_id"),
         cover=d.get("cover"), title=d.get("title"),
         desc_link_count=(d.get("desc") or "").count(YT),
         source=d.get("source"))
if d.get("tid") != 65:
    fail(7, f"STUCK: draft tid wrong: {d.get('tid')}")
if d.get("season_id") != SEASON:
    fail(7, f"STUCK: draft season_id {d.get('season_id')} != {SEASON}")
if (d.get("desc") or "").count(YT) != 1:
    fail(7, f"STUCK: draft desc link count {(d.get('desc') or '').count(YT)} != 1")
if d.get("title") != TITLE:
    fail(7, f"STUCK: draft title {d.get('title')!r} != {TITLE!r}")
if "cda6137de9a5e6b926ddd099d25a7f0e04ccca3b" not in (d.get("cover") or ""):
    fail(7, f"STUCK: draft cover is not verified zh redraw cover cda6137d...: {d.get('cover')}")
rec["draft_cover"] = d.get("cover")

# ---------- duplicate-submit guard ----------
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

# ---------- 2b. publish-window guard (08:00-24:00 CST) ----------
def cst_now():
    return time.gmtime(time.time() + 8*3600)
t = cst_now()
log_step("window_check", cst=time.strftime("%Y-%m-%d %H:%M:%S", t))
if t.tm_hour < 8:
    target = time.time() + ((8 - t.tm_hour)*3600 - t.tm_min*60 - t.tm_sec) + 5
    wait_s = target - time.time()
    if wait_s > 900:
        fail(7, f"STUCK: outside submit window, {wait_s:.0f}s to 08:00 CST - not waiting in this run")
    log_step("window_wait", seconds=round(wait_s,1))
    time.sleep(wait_s)
    log_step("window_open", cst=time.strftime("%Y-%m-%d %H:%M:%S", cst_now()))

# ---------- 3. private submit ----------
source = d.get("source") or YT
payload = {k: v for k, v in d.items() if k != "mid"}
payload["id"] = DID
payload["is_only_self"] = 1
desc = (d.get("desc") or "").lstrip()
if desc.startswith(source + "\n"):
    payload["desc"] = desc[len(source) + 1:]
elif desc.startswith(source):
    payload["desc"] = desc[len(source):].lstrip("\n")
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
anon = requests.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": BVID},
                    headers={"User-Agent": UA["User-Agent"]}, timeout=30)
try:
    anon_j = anon.json()
    rec["anon_code_private"] = anon_j.get("code")
except Exception:
    rec["anon_code_private"] = None
    rec["anon_private_raw"] = anon.text[:120]
if rec["anon_code_private"] == 0:
    fail(6, f"PRIVACY GATE FAIL: anonymous view returned code 0 for {BVID}")
if (a.get("desc") or "").count(YT) != 1:
    fail(7, f"STUCK: stored desc link count {(a.get('desc') or '').count(YT)} != 1")
rec["private_confirmed"] = True

# ---------- 4. season verify ----------
sid = season_of(AID)
log_step("season_check", season=sid)
if sid != SEASON:
    fail(7, f"STUCK: season membership {sid} != {SEASON} after submit (draft carried season; no section-add fallback for 攻略 season)")
    sj = season_add(AID, CID)
    log_step("season_add", code=sj.get("code"), message=sj.get("message"), body=json.dumps(sj, ensure_ascii=False)[:300])
    time.sleep(3)
    sid = season_of(AID)
    log_step("season_recheck", season=sid)
    if sid != SEASON:
        fail(7, f"STUCK: season membership not {SEASON} after add (got {sid})")
rec["season_ok"] = True
rec["ok"] = True
rec["submitted_ts"] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
print(json.dumps({"ok": True, "bvid": BVID, "aid": AID, "cid": CID,
                  "submitted_ts": rec["submitted_ts"]}, ensure_ascii=False), flush=True)
sys.exit(0)
