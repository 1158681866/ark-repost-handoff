#!/usr/bin/env python3
"""Hourly roster watch scan: flat-playlist top-8 per channel, diff vs previous scan + watermark.
Usage: PYTHONPATH=pylib python3 watch_scan.py [output_path]
Output defaults to hidden_files/watch/watch_<CST clock>.json ; previous scan is the
newest existing watch/scan JSON in that dir (excluding the output file)."""
import json, os, subprocess, sys, glob
from datetime import datetime, timezone, timedelta

CST = timezone(timedelta(hours=8))
WATCH_DIR = os.path.expanduser("~/workspace/goals/ark-build-tutorial-repost-backlog/hidden_files/watch")
WM = os.path.expanduser("~/workspace/goals/ark-build-tutorial-repost-backlog/hidden_files/watch_watermark.json")
TOOLS = os.path.dirname(os.path.abspath(__file__))

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        WATCH_DIR, "watch_" + datetime.now(CST).strftime("%Y%m%d_%H%M") + ".json")
    prev_candidates = sorted(
        [p for p in glob.glob(os.path.join(WATCH_DIR, "*.json")) if os.path.abspath(p) != os.path.abspath(out)],
        key=os.path.getmtime)
    assert prev_candidates, "no previous scan found"
    prev_path = prev_candidates[-1]
    assert os.path.exists(prev_path), prev_path
    prev = json.load(open(prev_path))
    wm = json.load(open(WM)).get("per_channel_latest", {})

    result, errors = {}, {}
    for name, info in prev.items():
        cid = info["channel_id"]
        url = f"https://www.youtube.com/channel/{cid}/videos"
        cmd = [sys.executable, "-m", "yt_dlp", "--no-check-certificate", "--flat-playlist",
               "--playlist-end", "8", "-J", url]
        env = dict(os.environ, PYTHONPATH=os.path.join(TOOLS, "pylib"))
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=180, env=env, cwd=TOOLS)
            if r.returncode != 0:
                errors[name] = (r.stderr or r.stdout)[-500:]
                result[name] = {"channel_id": cid, "entries": [], "error": errors[name]}
                continue
            data = json.loads(r.stdout)
            entries = [{"id": e.get("id"), "title": e.get("title"), "duration": e.get("duration")}
                       for e in (data.get("entries") or []) if e]
            result[name] = {"channel_id": cid, "entries": entries}
        except Exception as ex:
            errors[name] = repr(ex)
            result[name] = {"channel_id": cid, "entries": [], "error": repr(ex)}

    with open(out, "w") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)

    print(f"prev={prev_path}\nout={out}")
    for name in result:
        cur = [e["id"] for e in result[name]["entries"]]
        old = [e["id"] for e in prev[name]["entries"]]
        new_vs_prev = [i for i in cur if i not in old]
        top = cur[0] if cur else None
        wm_id = wm.get(name)
        status = "IDENTICAL" if cur == old else "CHANGED"
        print(f"{name}: {status} top={top} watermark={wm_id} new_vs_prev={new_vs_prev}")
        for e in result[name]["entries"]:
            if e["id"] in new_vs_prev:
                print(f"  NEW {e['id']} dur={e['duration']} {e['title']}")
    if errors:
        print("ERRORS:", json.dumps(errors, ensure_ascii=False))

if __name__ == "__main__":
    main()
