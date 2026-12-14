import json, re, subprocess, time, os, datetime
import requests
from pathlib import Path

BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work"
cookies = json.loads((BASE / "bili_cookies.json").read_text())
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0", "Referer": "https://member.bilibili.com/"})
TZ = datetime.timezone(datetime.timedelta(hours=8))
CUTOFF = datetime.datetime(2026, 12, 3, 0, 0, 0, tzinfo=TZ).timestamp()
LOG = BASE / "chapter_backfill_2026-12-13.json"
log = json.loads(LOG.read_text()) if LOG.exists() else {}

def save():
    LOG.write_text(json.dumps(log, ensure_ascii=False, indent=1))

# enumerate archives
arcs, pn = [], 1
while True:
    r = s.get("https://member.bilibili.com/x/web/archives",
              params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
    audits = ((r.json().get("data") or {}).get("arc_audits")) or []
    if not audits:
        break
    for e in audits:
        a = e.get("Archive") or {}
        arcs.append(a)
    pn += 1
    if pn > 15:
        break
    time.sleep(0.5)

pub = [a for a in arcs if a.get("state") == 0 and not a.get("is_only_self")
       and (a.get("ptime") or 0) >= CUTOFF]
pub.sort(key=lambda a: a["ptime"])
print("archives total", len(arcs), "public since 12-03", len(pub), flush=True)

YT_RE = re.compile(r"(?:youtube\.com/watch\?v=|youtu\.be/)([A-Za-z0-9_-]{11})")
YTDLP = str(BASE / "pylib" / "bin" / "yt-dlp")
env = dict(os.environ, PYTHONPATH=str(BASE / "pylib"))

for a in pub:
    bv = a["bvid"]
    rec = log.get(bv) or {}
    rec.update({"bvid": bv, "aid": a["aid"], "title": a["title"],
                "pubdate": a["ptime"], "duration": a.get("duration")})
    if "source_id" not in rec:
        desc = a.get("desc") or ""
        m = YT_RE.search(desc)
        if not m:
            r = s.get("https://api.bilibili.com/x/web-interface/view",
                      params={"bvid": bv}, timeout=30)
            d = r.json().get("data") or {}
            m = YT_RE.search(d.get("desc") or "")
            time.sleep(0.5)
        rec["source_id"] = m.group(1) if m else None
    sid = rec["source_id"]
    if sid and "chapters" not in rec:
        info = WORK / sid / "info.json"
        ch = None
        if info.exists():
            try:
                ch = json.loads(info.read_text()).get("chapters")
                rec["chapters_src"] = "info.json"
            except Exception:
                ch = None
        if ch is None:
            try:
                p = subprocess.run([YTDLP, "--no-check-certificate", "--skip-download",
                                    "--dump-single-json", "--no-warnings",
                                    f"https://www.youtube.com/watch?v={sid}"],
                                   capture_output=True, text=True, timeout=180, env=env)
                d = json.loads(p.stdout) if p.stdout.strip().startswith("{") else None
                if d is None:
                    rec["fetch_error"] = (p.stderr or "")[-300:]
                else:
                    ch = d.get("chapters")
                    rec["chapters_src"] = "yt-dlp"
                    rec["yt_title"] = d.get("title")
            except Exception as e:
                rec["fetch_error"] = f"{type(e).__name__}: {e}"
            time.sleep(1)
        if "fetch_error" not in rec:
            rec["chapters"] = [{"start": c["start_time"], "title": c["title"]}
                               for c in (ch or [])]
    log[bv] = rec
    save()
    print(bv, sid, "chapters", len(rec.get("chapters") or []),
          rec.get("fetch_error", "")[:60], a["title"][:40], flush=True)

n_ch = sum(1 for r in log.values() if r.get("chapters"))
n_no = sum(1 for r in log.values() if r.get("chapters") == [])
n_err = sum(1 for r in log.values() if "chapters" not in r)
titles = sorted({c["title"] for r in log.values() for c in (r.get("chapters") or [])})
(BASE / "chapter_titles_unique.json").write_text(
    json.dumps(titles, ensure_ascii=False, indent=1))
print(f"checked {len(log)} with_chapters {n_ch} no_chapters {n_no} errors {n_err} "
      f"unique_titles {len(titles)}")
