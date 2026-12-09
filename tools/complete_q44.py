#!/usr/bin/env python3
"""Complete #44 (already public) without re-submitting: verify public state via
the same endpoints finish_q44.py uses (find_archive, archive_view, season/aid,
anon page, spaced player/v2 reads), then delete draft 4229769.
Foreign-track rule: a phantom zh-CN/en-US listing is a known Bilibili flicker;
require no foreign track in 2 of 3 spaced reads AND empty view-API subtitle list."""
import json, time, sys, re
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
LOG = BASE / "finish_q44_log.json"
AID, BVID, CID, DRAFT = 117744179617380, "BV1JHkSz8EPJ", 44249974244, 4229769
TITLE = "方舟生存飞升 维多利亚科幻中型基地建造教程"
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
                  "Referer": "https://www.bilibili.com"})
anon = requests.Session()
anon.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"})
log = json.loads(LOG.read_text())
ARCHIVE_COVER = log.get("archive_cover")

def find_archive(aid, tries=5):
    for _ in range(tries):
        r = s.get("https://member.bilibili.com/x/web/archives", params={"pn": 1, "ps": 50, "status": "all"}, timeout=30)
        for entry in (r.json().get("data") or {}).get("arc_audits") or []:
            a = entry.get("Archive") or {}
            if a.get("aid") == aid: return a
        time.sleep(4)
    return None

def season_of(aid):
    r = s.get("https://member.bilibili.com/x2/creative/web/season/aid", params={"id": aid}, timeout=30)
    j = r.json()
    if j.get("code") != 0: return None
    d = j.get("data") or {}
    return (d.get("season") or d).get("id")

def player_subs(aid, cid):
    r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": aid, "cid": cid}, timeout=30)
    subs = ((r.json().get("data") or {}).get("subtitle") or {}).get("subtitles") or []
    return [{"lan": x.get("lan"), "lan_doc": x.get("lan_doc")} for x in subs]

a = find_archive(AID)
print("archive:", json.dumps(a, ensure_ascii=False)[:400] if a else None, flush=True)
av = None
for _sess in (anon, s):
    for _try in range(3):
        try:
            _r = _sess.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": BVID}, timeout=30)
            _j = _r.json()
            if _j.get("data"): av = _j; break
        except Exception: time.sleep(10)
    if av: break
pubdate = ((av or {}).get("data") or {}).get("pubdate") or log.get("public_verify", {}).get("pubdate")
view_subs = ((av or {}).get("data") or {}).get("subtitle", {}).get("list") or []
pr = anon.get(f"https://www.bilibili.com/video/{BVID}", timeout=30)
m = re.search(r"<title[^>]*>(.*?)</title>", pr.text)
public_visible = TITLE in (m.group(1) if m else "")
reads = []
for i in range(3):
    reads.append(player_subs(AID, CID)); print(f"sub read {i+1}: {reads[-1]}", flush=True); time.sleep(40)
foreign_hits = sum(1 for r in reads if any(x["lan"] in ("zh-CN", "en-US") for x in r))
season = season_of(AID)
v = {"is_only_self": a.get("is_only_self") if a else None, "state": a.get("state") if a else None,
     "title_same": (a.get("title") == TITLE) if a else False,
     "desc_link_count": (a.get("desc") or "").count("https://youtu.be/WmaixVYA1WE") if a else 0,
     "cover_same": (a.get("cover") == ARCHIVE_COVER) if a else False,
     "anon_page_http": pr.status_code, "public_visible": public_visible, "pubdate": pubdate,
     "season": season, "season_ok": season == 5279352,
     "subtitle_reads": reads, "foreign_track_reads": foreign_hits, "view_subtitle_list": view_subs}
print("public verify:", json.dumps(v, ensure_ascii=False), flush=True)
ok = (v["is_only_self"] == 0 and v["state"] == 0 and v["public_visible"] and v["title_same"]
      and v["season_ok"] and v["desc_link_count"] == 1 and foreign_hits <= 1 and not view_subs)
log["public_verify_manual"] = v
log["public_verified"] = bool(ok)
print("PUBLIC VERIFIED" if ok else "PUBLIC VERIFY FAILED", flush=True)
if not ok:
    LOG.write_text(json.dumps(log, ensure_ascii=False, indent=1)); sys.exit(1)

rr = s.post("https://member.bilibili.com/x/vupre/web/draft/delete", data={"id": DRAFT, "csrf": CSRF}, timeout=30)
print("draft delete:", rr.status_code, rr.text[:200], flush=True)
ok_del = rr.json().get("code") == 0
# confirm draft gone
r2 = s.get("https://member.bilibili.com/x/vupre/web/draft/view", params={"id": DRAFT}, timeout=30)
still = (r2.json().get("data") or {}).get("id") == DRAFT
log["draft_deleted"] = bool(ok_del); log["draft_still_present"] = still
LOG.write_text(json.dumps(log, ensure_ascii=False, indent=1))
print("Q44 COMPLETE" if (ok_del and not still) else "DRAFT DELETE UNCLEAR", flush=True)
