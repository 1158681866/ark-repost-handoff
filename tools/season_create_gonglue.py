#!/usr/bin/env python3
"""Create season 「方舟生存飞升攻略」 (LO approved 2026-12-12) and add the
already-published BV1o7yAzYErF （龙之国度全图讲解） to it.

Route mirrors season_create_fun3.py (proven 2026-12-07 for 趣味视频）:
POST /x2/creative/web/season/add form {title, cover (BFS URL), desc,
season_price=0, csrf}; then episodes/add with the new sectionId; verify via
season/aid + section epCount. Duplicate-guarded: checks season list before
creating and before any retry. Logs season_create_gonglue_result.json."""
import json, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
TITLE = "方舟生存飞升攻略"
BVID = "BV1o7yAzYErF"
AID = 117773053198759
CID = 44393105045
EP_TITLE = "方舟生存飞升 龙之国度全图讲解"
COVER = "http://i1.hdslb.com/bfs/archive/4f8a86831745dbdf0f33ac6a316411a055b57426.jpg"
OUT = BASE / "season_create_gonglue_result.json"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/platform/upload-manager/ep", "Origin": "https://member.bilibili.com"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

rec = {"title": TITLE, "bvid": BVID, "aid": AID, "attempts": []}


def save():
    OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))


def risk(resp):
    if resp.status_code == 429:
        return "HTTP 429"
    try:
        j = resp.json()
    except Exception:
        return None
    code = j.get("code")
    msg = str(j.get("message") or j.get("msg") or "")
    if code in (-412, -509, 21070):
        return f"code {code}: {msg}"
    for kw in ("验证码", "风控", "风险", "频繁"):
        if kw in msg:
            return f"risk keyword: {msg}"
    return None


def list_seasons():
    out = []
    r = s.get("https://member.bilibili.com/x2/creative/web/seasons",
              params={"pn": 1, "ps": 30, "order": "", "sort": "", "draft": 1, "source": 0}, timeout=30)
    sig = risk(r)
    if sig:
        raise SystemExit(f"RISK on seasons list: {sig}")
    j = r.json()
    for item in (j.get("data") or {}).get("seasons") or []:
        season = item.get("season") or {}
        secs = (item.get("sections") or {}).get("sections") or []
        out.append({"id": season.get("id"), "title": season.get("title"), "state": season.get("state"),
                    "sections": [{"id": sec.get("id"), "title": sec.get("title"),
                                  "epCount": sec.get("epCount")} for sec in secs]})
    return out


def season_of(aid):
    r = s.get("https://member.bilibili.com/x2/creative/web/season/aid",
              params={"id": aid}, timeout=30)
    sig = risk(r)
    if sig:
        raise SystemExit(f"RISK on season/aid: {sig}")
    j = r.json()
    if j.get("code") != 0:
        return None, f"code={j.get('code')} msg={j.get('message')}"
    data = j.get("data") or {}
    season = data.get("season") or data
    return season.get("id"), f"season_id={season.get('id')} title={season.get('title')}"


# --- step 1: create (duplicate-guarded) ---
existing = [it for it in list_seasons() if it["title"] == TITLE]
if existing:
    season = existing[0]
    rec["already_exists"] = season
    print(json.dumps({"already_exists": season}, ensure_ascii=False), flush=True)
else:
    form = {"title": TITLE, "cover": COVER, "desc": "", "season_price": 0, "csrf": CSRF}
    r = s.post("https://member.bilibili.com/x2/creative/web/season/add", data=form, timeout=30)
    sig = risk(r)
    att = {"route": "POST season/add form{title,cover,desc,season_price,csrf}",
           "http": r.status_code, "body": r.text[:600], "risk": sig}
    rec["attempts"].append(att); save()
    print(json.dumps(att, ensure_ascii=False), flush=True)
    if sig:
        rec["ok"] = False; rec["error"] = f"RISK: {sig}"; save(); sys.exit(3)
    time.sleep(3)
    found = [it for it in list_seasons() if it["title"] == TITLE]
    if not found:
        rec["ok"] = False
        rec["error"] = "season/add returned but season not in list (no retry — check list before any re-create)"
        save(); print(json.dumps({"ok": False, "error": rec["error"]}, ensure_ascii=False)); sys.exit(6)
    season = found[0]
    rec["created"] = season; save()
    print(json.dumps({"created": season}, ensure_ascii=False), flush=True)

season_id = season["id"]
section_id = season["sections"][0]["id"]
rec["season_id"] = season_id
rec["section_id"] = section_id
save()

# --- step 2: add episode (skip if already member) ---
before, ev0 = season_of(AID)
rec["season_before"] = before; rec["season_before_ev"] = ev0; save()
print(f"season/aid before: {before} ({ev0})", flush=True)
if before == season_id:
    rec["action"] = "already_member"
else:
    if before is not None:
        rec["ok"] = False
        rec["error"] = f"archive already in another season {before}; not moving it"
        save(); print(json.dumps({"ok": False, "error": rec["error"]}, ensure_ascii=False)); sys.exit(7)
    payload = {"sectionId": section_id,
               "episodes": [{"title": EP_TITLE, "aid": AID, "cid": CID,
                             "charging_pay": 0, "member_first": 0, "limited_free": False}]}
    r = s.post("https://member.bilibili.com/x2/creative/web/season/section/episodes/add",
               params={"csrf": CSRF}, json=payload, timeout=60)
    sig = risk(r)
    att = {"route": "POST season/section/episodes/add", "http": r.status_code,
           "body": r.text[:600], "risk": sig}
    rec["attempts"].append(att); save()
    print(json.dumps(att, ensure_ascii=False), flush=True)
    if sig:
        rec["ok"] = False; rec["error"] = f"RISK: {sig}"; save(); sys.exit(3)
    rec["action"] = "added"
    time.sleep(3)

# --- step 3: verify ---
after, ev1 = season_of(AID)
rec["season_after"] = after; rec["season_after_ev"] = ev1
final = [it for it in list_seasons() if it["id"] == season_id]
rec["final_season"] = final[0] if final else None
rec["verified"] = (after == season_id)
rec["ok"] = rec["verified"]
save()
print(json.dumps({"ok": rec["ok"], "season_id": season_id, "section_id": section_id,
                  "season_after": after, "ev": ev1, "final": rec["final_season"]},
                 ensure_ascii=False), flush=True)
sys.exit(0 if rec["ok"] else 8)
