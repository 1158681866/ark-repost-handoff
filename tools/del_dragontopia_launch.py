#!/usr/bin/env python3
"""Delete the cancelled Dragontopia Launch Trailer private archive.

Target: BV14KCWzBEMD / aid 117765704780394 (Survivetheark OSDfokjc-DA).
LO cancelled public release 2026-12-11 12:22 and chose "delete the private
archive" on 2026-12-11 14:16. This is IRREVERSIBLE by design.

Route (verified against difyz9/bilibili-go-sdk DeleteVideo):
  POST https://member.bilibili.com/x/vu/web/delete
  form: aid, wts, w_rid  (WBI-signed; no csrf in the SDK's call)

Safety: before deleting, the script re-reads member-side x/web/archives and
refuses unless the aid's title is the Dragontopia trailer AND its state is
-50 (private, never public). After deleting, it re-reads the archive list
and confirms the aid is gone. Log: del_dragontopia_launch_log.json.
"""
import hashlib, json, sys, time
from pathlib import Path
from urllib.parse import urlencode
import requests

BASE = Path(__file__).resolve().parent
AID = 117765704780394
BVID = "BV14KCWzBEMD"
EXPECTED_TITLE_FRAG = "龙托邦"
LOG_PATH = BASE / "del_dragontopia_launch_log.json"

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/", "Origin": "https://member.bilibili.com"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

MIXIN_TAB = [46,47,18,2,53,8,23,32,15,50,10,31,58,3,45,35,27,43,5,49,33,9,42,19,29,28,14,39,12,38,41,13,37,48,7,16,24,55,40,61,26,17,0,1,60,51,30,4,22,25,54,21,56,59,6,63,57,62,11,36,20,34,44,52]

def log(**kw):
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()), **kw}
    try:
        data = json.loads(LOG_PATH.read_text()) if LOG_PATH.exists() else []
    except Exception:
        data = []
    data.append(rec); LOG_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    print(json.dumps(rec, ensure_ascii=False))

def get_mixin_key():
    r = s.get("https://api.bilibili.com/x/web-interface/nav", timeout=30)
    j = r.json()
    if j.get("code") != 0:
        raise SystemExit(f"nav failed: {j}")
    img = j["data"]["wbi_img"]["img_url"]; sub = j["data"]["wbi_img"]["sub_url"]
    raw = img.split("/")[-1].split(".")[0] + sub.split("/")[-1].split(".")[0]
    return "".join(raw[i] for i in MIXIN_TAB)

def wbi_sign(params):
    mixin = get_mixin_key()
    params = dict(params); params["wts"] = int(time.time())
    qs = urlencode(sorted(params.items()))
    params["w_rid"] = hashlib.md5((qs + mixin).encode()).hexdigest()
    return params

def find_archive(aid):
    # member-side list, newest first; page through until found or 3 pages
    for pn in (1, 2, 3):
        r = s.get("https://member.bilibili.com/x/web/archives",
                  params={"status": "is_pubing,pubed,not_pubed", "pn": pn, "ps": 20,
                          "order": "ctime", "order_sort": "desc"}, timeout=30)
        j = r.json()
        if j.get("code") != 0:
            raise SystemExit(f"archives list failed pn={pn}: {j}")
        for a in j["data"]["arc_audits"]:
            if a.get("Archive", {}).get("aid") == aid:
                return a["Archive"]
        if pn * 20 >= j["data"].get("page", {}).get("count", 0):
            break
    return None

def main():
    before = find_archive(AID)
    log(step="precheck", found=bool(before),
        title=before.get("title") if before else None,
        state=before.get("state") if before else None,
        is_only_self=before.get("is_only_self") if before else None)
    if not before:
        print("ABORT: archive not found in member list — nothing to delete (already gone?)")
        return 1
    if EXPECTED_TITLE_FRAG not in (before.get("title") or ""):
        print(f"ABORT: title mismatch: {before.get('title')!r} — refusing to delete a different video")
        return 1
    if before.get("state") != -50:
        print(f"ABORT: state is {before.get('state')}, expected -50 private — refusing")
        return 1
    if before.get("is_only_self") != 1:
        print(f"ABORT: is_only_self={before.get('is_only_self')} — not private-only, refusing")
        return 1

    form = wbi_sign({"aid": AID})
    r = s.post("https://member.bilibili.com/x/vu/web/delete", data=form, timeout=30)
    j = r.json()
    log(step="delete", http=r.status_code, code=j.get("code"), message=j.get("message"))
    if r.status_code == 429 or j.get("code") in (-412, -509, 21070):
        print("RATE/RISK STOP — do not retry blindly")
        return 2
    if j.get("code") != 0:
        print(f"DELETE FAILED: code={j.get('code')} msg={j.get('message')}")
        return 2

    time.sleep(5)
    after = find_archive(AID)
    log(step="verify", still_present=bool(after))
    if after:
        print("VERIFY FAILED: archive still listed after delete")
        return 2
    print("DELETED and verified gone from member archive list.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
