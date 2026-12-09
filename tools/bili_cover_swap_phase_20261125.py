#!/usr/bin/env python3
"""Swap phase for the 2026-11-25 cover rollout.
Reads verified bfs/article URLs from cover_rollout_20261125.json (uploads already
done + curl-verified byte-identical), then per draft: record old cover via
draft/view, draft/update cover+cover43, verify stored fields. On failure,
restore the recorded original cover and continue.
Usage: bili_cover_swap_phase_20261125.py <in_json> <out_json>
"""
import json, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

FIELDS = ["title", "copyright", "source", "tid", "tag", "desc", "dynamic", "recreate",
          "videos", "act_reserve_create", "act_reserve_create_title", "no_disturbance",
          "is_only_self", "space_hidden", "watermark", "subtitle", "no_reprint",
          "ai_cover", "is_ab_cover", "ab_cover_info", "topic_name", "topic_from", "season_id"]

in_path, out_path = Path(sys.argv[1]), Path(sys.argv[2])
jobs = json.loads(in_path.read_text())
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

for job in jobs:
    draft_id = job["draft_id"]; url = job["new_cover"]
    rec = dict(job); rec.pop("error", None)
    rec["status"] = None
    try:
        d = view(draft_id)
        rec["old_cover"] = d.get("cover")
        rec["title_before"] = d.get("title")
        rec["tid_before"] = d.get("tid")
        rec["season_before"] = d.get("season_id")
        update_cover(draft_id, d, url)
        d2 = view(draft_id)
        rec["cover_after"] = d2.get("cover")
        rec["title_after"] = d2.get("title")
        rec["tid_after"] = d2.get("tid")
        rec["season_after"] = d2.get("season_id")
        ok = (d2.get("cover") == url and d2.get("cover43") == url
              and d2.get("title") == d.get("title")
              and d2.get("tid") == d.get("tid") and d2.get("season_id") == d.get("season_id"))
        rec["status"] = "swapped" if ok else "verify_failed"
        if not ok:
            raise AssertionError(f"verify mismatch: cover={d2.get('cover')} cover43={d2.get('cover43')}")
    except Exception as e:
        rec["error"] = str(e)
        if rec.get("status") is None:
            rec["status"] = "failed"
        old = rec.get("old_cover")
        if old and rec["status"] == "verify_failed":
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
    out_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

ok = sum(1 for r in results if r["status"] == "swapped")
print(f"SUMMARY: {ok}/{len(results)} swapped", flush=True)
for r in results:
    if r["status"] != "swapped":
        print("NOT SWAPPED:", r["draft_id"], r["status"], r.get("error", ""), flush=True)
