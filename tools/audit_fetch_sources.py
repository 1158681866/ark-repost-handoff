import json, subprocess, time, os
from pathlib import Path
BASE = Path('.')
YTDLP = str(BASE / "pylib" / "bin" / "yt-dlp")
env = dict(os.environ, PYTHONPATH=str(BASE / "pylib"))
TARGETS = [
 ("#46","e8H3yn3fWj8"),("#47","VTgNZsMU7Jg"),("#48","wqpP9qihSaE"),
 ("#49","XWKzSnj3N7M"),("#50","-zNIiFXEBmo"),("#51","cQ_7_kdaV8E"),
 ("#52","DI7kXih2JBg"),("o20","fDz-u5Ve1R0"),("o21","2byYn7NdBTE"),
 ("o22","Z-oeQBR8afI"),("o23","66ynimMgRqA"),
 ("cand-cliffans","s7njP2ajHuk"),("cand-bey20mods","R7tStYNoze4"),
 ("cand-dragontopia","nU-zwwVq_a0"),
]
out_path = BASE / "audit_sources.json"
done = {}
if out_path.exists():
    done = {r["label"]: r for r in json.loads(out_path.read_text())}
for label, vid in TARGETS:
    if label in done and not done[label].get("fetch_error"):
        print("skip", label); continue
    url = f"https://www.youtube.com/watch?v={vid}"
    rec = {"label": label, "source_id": vid}
    try:
        p = subprocess.run([YTDLP, "--no-check-certificate", "--skip-download",
                            "--write-comments",
                            "--extractor-args", "youtube:comment_sort=top;max_comments=60,all,0",
                            "--dump-single-json", "--no-warnings", url],
                           capture_output=True, text=True, timeout=240, env=env)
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
    done[label] = rec
    out_path.write_text(json.dumps(list(done.values()), ensure_ascii=False, indent=1))
    print(("ERR " if rec.get("fetch_error") else "ok  ") + label + " " + vid +
          (" pinned!" if rec.get("pinned_comment") else ""), flush=True)
    time.sleep(1)
print("done:", len(done))
