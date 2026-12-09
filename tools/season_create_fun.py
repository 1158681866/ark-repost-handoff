#!/usr/bin/env python3
"""Create the new collection 「方舟生存飞升趣味视频」 via the creator-center
season API. Tries POST /x2/creative/web/season/add (form-encoded, csrf in
query + body). Logs the raw response to season_create_fun_result.json.
Aborts if a season with this title already exists."""
import json, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
TITLE = "方舟生存飞升趣味视频"
OUT = BASE / "season_create_fun_result.json"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/platform/upload-manager/ep", "Origin": "https://member.bilibili.com"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

rec = {"title": TITLE, "attempts": []}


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
    for kw in ("验证码", "风控", "风险"):
        if kw in msg:
            return f"risk keyword: {msg}"
    return None


def list_seasons():
    out = []
    for pn in range(1, 4):
        r = s.get("https://member.bilibili.com/x2/creative/web/seasons",
                  params={"pn": pn, "ps": 30, "order": "", "sort": "", "draft": 1, "source": 0}, timeout=30)
        j = r.json()
        items = (j.get("data") or {}).get("seasons") or []
        for item in items:
            season = item.get("season") or {}
            secs = (item.get("sections") or {}).get("sections") or []
            out.append({"id": season.get("id"), "title": season.get("title"),
                        "sections": [{"id": sec.get("id"), "title": sec.get("title")} for sec in secs]})
        if not items:
            break
    return out


before = list_seasons()
rec["seasons_before"] = before
for it in before:
    if it["title"] == TITLE:
        rec["ok"] = True
        rec["already_exists"] = it
        OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
        print(json.dumps({"ok": True, "already_exists": it}, ensure_ascii=False), flush=True)
        sys.exit(0)

# --- attempt 1: form-encoded POST season/add ---
form = {"title": TITLE, "desc": "", "cover": "", "csrf": CSRF}
r = s.post("https://member.bilibili.com/x2/creative/web/season/add",
           params={"csrf": CSRF}, data=form, timeout=30)
sig = risk(r)
att = {"route": "POST /x2/creative/web/season/add (form)", "http": r.status_code,
       "body": r.text[:600], "risk": sig}
rec["attempts"].append(att)
print(json.dumps(att, ensure_ascii=False), flush=True)
if sig:
    rec["ok"] = False
    rec["error"] = f"RISK: {sig}"
    OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    sys.exit(3)

time.sleep(3)
after = list_seasons()
rec["seasons_after"] = after
new = [it for it in after if it["title"] == TITLE]
if new:
    rec["ok"] = True
    rec["created"] = new[0]
    OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    print(json.dumps({"ok": True, "created": new[0]}, ensure_ascii=False), flush=True)
    sys.exit(0)

rec["ok"] = False
rec["error"] = "season/add returned without creating the season (see attempts)"
OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
print(json.dumps({"ok": False, "error": rec["error"]}, ensure_ascii=False), flush=True)
sys.exit(6)
