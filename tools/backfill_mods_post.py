import json, sys, time
import requests
from pathlib import Path

BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
MY_MID = 3037486
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0", "Referer": "https://www.bilibili.com/"})

plan = json.loads((BASE / "backfill_mods_plan.json").read_text())
log_path = BASE / "backfill_mods_log.json"
log = json.loads(log_path.read_text()) if log_path.exists() else {}
RISK_CODES = {-412, -509, -503, 12015}

def reply_main(aid):
    r = s.get("https://api.bilibili.com/x/v2/reply/main",
              params={"oid": aid, "type": 1, "mode": 3, "ps": 20, "pn": 1}, timeout=30)
    return r.json()

def save():
    log_path.write_text(json.dumps(log, ensure_ascii=False, indent=1))

only = sys.argv[1:] or None
for p in plan:
    bv = p["bvid"]
    if only and bv not in only: continue
    if log.get(bv, {}).get("pin_verified"): continue
    aid = p["aid"]
    rec = {"bvid": bv, "aid": aid, "title": p["title"], "source_id": p["source_id"],
           "list_found": True, "comment_text": p["comment_text"]}
    # pre-check
    j = reply_main(aid)
    d = j.get("data") or {}
    top_upper = ((d.get("top") or {}).get("upper")) or None
    if top_upper:
        rec.update({"posted": False, "skipped": "already_has_pinned_comment",
                    "existing_pin_rpid": top_upper.get("rpid"),
                    "existing_pin_mid": top_upper.get("mid")})
        log[bv] = rec; save(); print("SKIP pinned-exists", bv); continue
    mine = [rp for rp in (d.get("replies") or []) if rp.get("mid") == MY_MID
            and "模组/皮肤清单" in ((rp.get("content") or {}).get("message") or "")]
    if mine:
        rec.update({"posted": False, "skipped": "already_posted_unpinned", "rpid": mine[0].get("rpid")})
        log[bv] = rec; save(); print("SKIP already-posted", bv); continue
    # post
    r = s.post("https://api.bilibili.com/x/v2/reply/add",
               data={"oid": aid, "type": 1, "message": p["comment_text"], "plat": 1, "csrf": CSRF},
               timeout=30)
    j = r.json()
    if j.get("code") in RISK_CODES or "频繁" in (j.get("message") or "") or "过快" in (j.get("message") or ""):
        rec.update({"posted": False, "risk_stop": j})
        log[bv] = rec; save(); print("RISK STOP", bv, j); sys.exit(2)
    if j.get("code") != 0:
        rec.update({"posted": False, "post_error": j})
        log[bv] = rec; save(); print("POST FAIL", bv, j.get("code"), j.get("message")); continue
    rpid = (j.get("data") or {}).get("rpid")
    rec.update({"posted": True, "rpid": rpid})
    time.sleep(3)
    # pin
    r = s.post("https://api.bilibili.com/x/v2/reply/top",
               data={"oid": aid, "type": 1, "rpid": rpid, "action": 1, "csrf": CSRF}, timeout=30)
    j = r.json()
    rec["pin_response"] = {"code": j.get("code"), "message": j.get("message")}
    time.sleep(3)
    # verify
    j = reply_main(aid)
    d = j.get("data") or {}
    tu = ((d.get("top") or {}).get("upper")) or {}
    ok = tu.get("rpid") == rpid
    rec["pin_verified"] = bool(ok)
    if ok:
        rec["verified_message"] = ((tu.get("content") or {}).get("message") or "")[:80]
    log[bv] = rec; save()
    print(("OK  " if ok else "PIN-UNVERIFIED "), bv, "rpid", rpid, "pin_code", rec["pin_response"]["code"])
    time.sleep(20)
print("done")
