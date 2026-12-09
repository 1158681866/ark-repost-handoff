import json, subprocess, sys, time, os
from pathlib import Path

BASE = Path(__file__).resolve().parent
YTDLP = str(BASE / "pylib" / "bin" / "yt-dlp")
env = dict(os.environ, PYTHONPATH=str(BASE / "pylib"))

items = json.loads((BASE / "backfill_mods_items.json").read_text())
out_path = BASE / "backfill_mods_sources.json"
done = {}
if out_path.exists():
    done = {r["bvid"]: r for r in json.loads(out_path.read_text())}

for it in items:
    if it["bvid"] in done:
        continue
    vid = it["source_id"]
    url = f"https://www.youtube.com/watch?v={vid}"
    rec = {"bvid": it["bvid"], "source_id": vid, "title": it["title"]}
    try:
        p = subprocess.run([YTDLP, "--no-check-certificate", "--skip-download",
                            "--write-comments",
                            "--extractor-args", "youtube:comment_sort=top;max_comments=60,all,0",
                            "--dump-single-json", "--no-warnings", url],
                           capture_output=True, text=True, timeout=180, env=env)
        d = json.loads(p.stdout) if p.stdout.strip().startswith("{") else None
        if d is None:
            rec["fetch_error"] = (p.stderr or "")[-300:]
        else:
            rec["yt_title"] = d.get("title")
            rec["description"] = d.get("description") or ""
            cs = d.get("comments") or []
            rec["comments_fetched"] = len(cs)
            pinned = [c for c in cs if c.get("is_pinned")]
            rec["pinned_comment"] = None
            if pinned:
                c = pinned[0]
                rec["pinned_comment"] = {"author": c.get("author"), "text": c.get("text") or ""}
            rec["channel"] = d.get("channel") or d.get("uploader")
    except Exception as e:
        rec["fetch_error"] = f"{type(e).__name__}: {e}"
    done[it["bvid"]] = rec
    out_path.write_text(json.dumps(list(done.values()), ensure_ascii=False, indent=1))
    print(("ERR " if rec.get("fetch_error") else "ok  ") + it["bvid"] + " " + vid +
          (" pinned!" if rec.get("pinned_comment") else ""), flush=True)
    time.sleep(1)

print("done:", len(done))
