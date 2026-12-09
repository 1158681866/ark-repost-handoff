#!/usr/bin/env python3
"""Variant probes for creating the season 「方舟生存飞升趣味视频」 after the
plain form POST returned -400. Tries JSON shapes on season/add, spacing
attempts, hard-stops on any risk signal. Logs to season_create_fun2_result.json."""
import json, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
TITLE = "方舟生存飞升趣味视频"
OUT = BASE / "season_create_fun2_result.json"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/platform/upload-manager/ep", "Origin": "https://member.bilibili.com"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

rec = {"title": TITLE, "attempts": []}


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
    for kw in ("验证码", "风控", "风险"):
        if kw in msg:
            return f"risk keyword: {msg}"
    return None


def list_seasons():
    out = []
    r = s.get("https://member.bilibili.com/x2/creative/web/seasons",
              params={"pn": 1, "ps": 30, "order": "", "sort": "", "draft": 1, "source": 0}, timeout=30)
    j = r.json()
    for item in (j.get("data") or {}).get("seasons") or []:
        season = item.get("season") or {}
        secs = (item.get("sections") or {}).get("sections") or []
        out.append({"id": season.get("id"), "title": season.get("title"),
                    "sections": [{"id": sec.get("id"), "title": sec.get("title")} for sec in secs]})
    return out


def found():
    for it in list_seasons():
        if it["title"] == TITLE:
            return it
    return None


hit = found()
if hit:
    rec["ok"] = True; rec["already_exists"] = hit; save()
    print(json.dumps({"ok": True, "already_exists": hit}, ensure_ascii=False), flush=True)
    sys.exit(0)

variants = [
    ("POST season/add json{title}", "https://member.bilibili.com/x2/creative/web/season/add",
     {"json": {"title": TITLE}}),
    ("POST season/add json{title,desc,cover}", "https://member.bilibili.com/x2/creative/web/season/add",
     {"json": {"title": TITLE, "desc": "", "cover": ""}}),
]

for name, url, kwargs in variants:
    r = s.post(url, params={"csrf": CSRF}, timeout=30, **kwargs)
    sig = risk(r)
    att = {"route": name, "http": r.status_code, "body": r.text[:600], "risk": sig}
    rec["attempts"].append(att); save()
    print(json.dumps(att, ensure_ascii=False), flush=True)
    if sig:
        rec["ok"] = False; rec["error"] = f"RISK: {sig}"; save(); sys.exit(3)
    time.sleep(3)
    hit = found()
    if hit:
        rec["ok"] = True; rec["created"] = hit; rec["via"] = name; save()
        print(json.dumps({"ok": True, "created": hit, "via": name}, ensure_ascii=False), flush=True)
        sys.exit(0)
    time.sleep(5)

rec["ok"] = False
rec["error"] = "no variant created the season"
save()
print(json.dumps({"ok": False, "error": rec["error"]}, ensure_ascii=False), flush=True)
sys.exit(6)
