#!/usr/bin/env python3
"""Roll out the 19 remaining redrawn covers via the bfs/article route (2026-11-25).
Per draft: upload zh file -> verify URL serves exact bytes -> record old cover
-> draft/update cover+cover43 -> verify stored fields. On mid-way failure,
restore the recorded original cover and continue.
Usage: bili_cover_rollout_20261125.py [log_json_path]
"""
import json, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
COVERS = Path(__file__).resolve().parent.parent / "covers"
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

JOBS = [
    (4144270, "zh_WPBJocFTGSA.jpg"),
    (4144742, "zh_2Iq0B9-JhWU.jpg"),
    (4144750, "zh_m8vlxJQ-GFU.jpg"),
    (4145068, "zh_ENOrcDZWzuw.jpg"),
    (4156464, "zh_Nf2c7FNOg5M.jpg"),
    (4156545, "zh_gruqi0XqQLc.jpg"),
    (4156716, "zh_2wCD7UXScy0.jpg"),
    (4156912, "zh_HDQxQLsNXws.jpg"),
    (4156950, "zh_R7Mg_MGMraU.jpg"),
    (4157077, "zh_86AHY-usjy8.jpg"),
    (4157210, "zh_2W1Cu9JuZJ8.jpg"),
    (4157416, "zh_Ai9iKU9FpYI.jpg"),
    (4157475, "zh_-ZazHiPIQbw.jpg"),
    (4157629, "zh_YQbfacmepyw.jpg"),
    (4159131, "zh_dPYETCDVpV8.jpg"),
    (4159273, "zh_NCE5K-y7olc.jpg"),
    (4159791, "zh_o8ab2LrkMg0.jpg"),
    (4161459, "zh_WxMXwWA5kck.jpg"),
    (4162276, "zh_wOqyBjAkY3M.jpg"),
]

FIELDS = ["title", "copyright", "source", "tid", "tag", "desc", "dynamic", "recreate",
          "videos", "act_reserve_create", "act_reserve_create_title", "no_disturbance",
          "is_only_self", "space_hidden", "watermark", "subtitle", "no_reprint",
          "ai_cover", "is_ab_cover", "ab_cover_info", "topic_name", "topic_from", "season_id"]

log_path = Path(sys.argv[1]) if len(sys.argv) > 1 else BASE / "cover_rollout_20261125.json"
results = []

def view(draft_id):
    v = s.get("https://member.bilibili.com/x/vupre/web/draft/view",
              params={"id": draft_id}, timeout=30).json()
    d = v.get("data") or {}
    assert d, f"draft/view empty for {draft_id}: {v}"
    return d

def update_cover(draft_id, d, url):
    payload = {k: d[k] for k in FIELDS if k in d}
    payload["id"] = draft_id
    payload["cover"] = url
    payload["cover43"] = url
    r = s.post("https://member.bilibili.com/x/vupre/web/draft/update",
               params={"t": int(time.time() * 1000), "csrf": CSRF}, json=payload, timeout=60)
    j = r.json()
    assert j.get("code") == 0, f"draft/update failed: {r.status_code} {r.text[:300]}"
    return j

for draft_id, fname in JOBS:
    rec = {"draft_id": draft_id, "file": fname, "status": None}
    try:
        path = COVERS / fname
        data = path.read_bytes()
        rec["local_bytes"] = len(data)
        # (1) upload via article bucket
        r = s.post("https://api.bilibili.com/x/upload/web/image",
                   files={"file": (fname, data, "image/jpeg")},
                   data={"bucket": "article", "csrf": CSRF}, timeout=90)
        j = r.json()
        assert j.get("code") == 0, f"image upload failed: {r.status_code} {r.text[:300]}"
        loc = j["data"]["location"]
        url = loc.replace("http://", "https://", 1) if loc.startswith("http://") else loc
        rec["new_cover"] = url
        # (2) fetch the URL, must be 200 with exact byte size
        fr = s.get(url, timeout=60)
        rec["fetch_status"] = fr.status_code
        rec["fetch_bytes"] = len(fr.content)
        assert fr.status_code == 200 and len(fr.content) == len(data), \
            f"uploaded URL fetch mismatch: {fr.status_code} {len(fr.content)} vs local {len(data)}"
        # (3) record current cover, then update
        d = view(draft_id)
        rec["old_cover"] = d.get("cover")
        rec["title_before"] = d.get("title")
        rec["tid_before"] = d.get("tid")
        rec["season_before"] = d.get("season_id")
        update_cover(draft_id, d, url)
        # (4) verify
        d2 = view(draft_id)
        rec["cover_after"] = d2.get("cover")
        rec["title_after"] = d2.get("title")
        rec["tid_after"] = d2.get("tid")
        rec["season_after"] = d2.get("season_id")
        ok = (d2.get("cover") == url and d2.get("title") == d.get("title")
              and d2.get("tid") == d.get("tid") and d2.get("season_id") == d.get("season_id"))
        rec["status"] = "swapped" if ok else "verify_failed"
        if not ok:
            raise AssertionError(f"verify mismatch after update: {d2.get('cover')} vs {url}")
    except Exception as e:
        rec["error"] = str(e)
        if rec.get("status") is None:
            rec["status"] = "skipped_or_failed"
        # restore recorded original cover if we changed it (or attempted to)
        old = rec.get("old_cover")
        if old and rec.get("status") in ("verify_failed",):
            try:
                d = view(draft_id)
                update_cover(draft_id, d, old)
                d3 = view(draft_id)
                rec["restored"] = d3.get("cover") == old
                rec["status"] = "restored_after_failure"
            except Exception as e2:
                rec["restore_error"] = str(e2)
                rec["status"] = "FAILED_NEEDS_MANUAL_RESTORE"
    results.append(rec)
    print(json.dumps(rec, ensure_ascii=False), flush=True)
    log_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

ok = sum(1 for r in results if r["status"] == "swapped")
print(f"SUMMARY: {ok}/{len(results)} swapped", flush=True)
for r in results:
    if r["status"] != "swapped":
        print("NOT SWAPPED:", r["draft_id"], r["status"], r.get("error", ""), flush=True)
