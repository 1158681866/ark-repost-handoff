#!/usr/bin/env python3
"""Independent full reconciliation of LO's Bilibili account (read-only).
Pulls ALL submitted archives; for each PUBLIC one records pubdate (CST),
collection membership and subtitle listing (2 spaced player/v2 reads);
cross-checks subtitle expectations (audit set + local SRT narration scan),
night timestamps, collection coverage and unexpected items.
Output: tools/full_reconcile_20261205.json
"""
import json, re, time, sys
from pathlib import Path
import requests, datetime

BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work"
GOALS = Path.home() / "workspace/goals/ark-build-tutorial-repost-backlog"
OUT = BASE / "full_reconcile_20261205.json"
CST = datetime.timezone(datetime.timedelta(hours=8))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/"}

cookies = json.loads((BASE / "bili_cookies.json").read_text())
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

def ts(x):
    if not x: return None
    return datetime.datetime.fromtimestamp(x, CST).strftime("%Y-%m-%d %H:%M")

def get(url, **kw):
    r = s.get(url, timeout=25, **kw)
    if r.status_code == 429:
        print("RISK 429 — stopping", flush=True); sys.exit(3)
    return r.json()

# ---------- local expectation data ----------
queue = json.loads((BASE / "queue_chronological.json").read_text())
queue_ids = {q["id"] for q in queue}
master_text = (GOALS / "files/others-pending-master-2026-12-04.md").read_text()
master_ids = set(re.findall(r"youtu\.be/([A-Za-z0-9_-]{11})", master_text))
posts = json.loads((BASE / "space_posts.json").read_text())
hist_bvids, hist_ids = set(), set()
for p in posts:
    hist_bvids.add(p.get("bvid"))
    hist_ids.update(re.findall(r"youtu\.be/([A-Za-z0-9_-]{11})", p.get("description") or ""))

title2yt = {}
for d in WORK.iterdir():
    cfg = d / "draft_config.json"
    if cfg.exists():
        try:
            c = json.loads(cfg.read_text())
            if c.get("title") and c.get("yt_id"):
                title2yt[c["title"]] = c["yt_id"]
        except Exception:
            pass
bv2yt_hist = {}
for p in posts:
    m = re.findall(r"youtu\.be/([A-Za-z0-9_-]{11})", p.get("description") or "")
    if p.get("bvid") and m:
        bv2yt_hist[p["bvid"]] = m[0]

PLACEHOLDER = {"（音乐）", "（掌声）", "（音乐声）", "(音乐)", "[Music]", "[music]", "（笑声）", "（音效）"}
def srt_stats(path):
    text = Path(path).read_text(encoding="utf-8-sig")
    total = real = ph = 0
    for b in re.split(r"\n\s*\n", text.strip()):
        lines = [l for l in b.strip().splitlines() if l.strip()]
        if len(lines) < 3 or "-->" not in lines[1]:
            continue
        total += 1
        content = [l.strip() for l in lines[2:]]
        joined = " ".join(content)
        is_ph = all((l in PLACEHOLDER or re.fullmatch(r"[\[\]（）()a-zA-Z\s]*", l) and
                     any(m in l for m in ("[Music]", "[music]", "（音乐）", "[Applause]", "[bell]")))
                    for l in content) or joined in PLACEHOLDER
        if is_ph: ph += 1
        else: real += 1
    return total, real, ph

yt_expected_sub = {}
for d in WORK.iterdir():
    srt = d / "full_bilingual_bili.srt"
    if srt.exists():
        t, r, p = srt_stats(srt)
        yt_expected_sub[d.name] = {"cues": t, "real": r, "placeholder": p,
                                  "expected": r >= 20 and (t == 0 or p / max(t, 1) <= 0.5)}

AUDIT14 = {"BV1ax1TzBEJp","BV1oEkpz2ECH","BV1jEkpzmETp","BV1c3kpzpEn6","BV1n3kpzpE8S",
           "BV1F3kpzpEY7","BV1cukpzRE6B","BV1Fukpz9E4v","BV1f3kpzHED4","BV1Hukpz9EhN",
           "BV1nukpz9EU5","BV1E5kpznEkx","BV14pkxzrEo1","BV1HXkszAEAE"}
KNOWN_SEASONS = {5279352: "方舟生存飞升建筑", 9718491: "番外", 9718492: "建造比赛", 9718493: "建家点推荐"}

# ---------- pull all archives ----------
archives = []
pn = 1
while True:
    j = get("https://member.bilibili.com/x/web/archives", params={"status": "all", "pn": pn, "ps": 50})
    data = j.get("data") or {}
    page = data.get("arc_audits") or []
    if not page: break
    for a in page:
        archives.append(a.get("Archive") or a)
    print(f"page {pn}: +{len(page)} (total {len(archives)})", flush=True)
    pn += 1
    if pn > 12: break
    time.sleep(0.3)

pubs = [a for a in archives if a.get("is_only_self") == 0]
privs = [a for a in archives if a.get("is_only_self") == 1]
print(f"archives={len(archives)} public={len(pubs)} private={len(privs)}", flush=True)

# ---------- per-public checks ----------
rows = []
sub_rounds = {1: {}, 2: {}}
for i, a in enumerate(pubs):
    bv, aid = a.get("bvid"), a.get("aid")
    row = {"title": a.get("title"), "bvid": bv, "aid": aid, "state": a.get("state"),
           "ctime": ts(a.get("ctime"))}
    v = get("https://api.bilibili.com/x/web-interface/view", params={"bvid": bv}).get("data") or {}
    row["pubdate"] = ts(v.get("pubdate"))
    row["cid"] = v.get("cid")
    sj = get("https://member.bilibili.com/x2/creative/web/season/aid", params={"id": aid})
    sd = sj.get("data")
    sid = None
    if isinstance(sd, dict):
        sid = sd.get("season_id") or sd.get("id")
    elif isinstance(sd, list) and sd and isinstance(sd[0], dict):
        sid = sd[0].get("season_id") or sd[0].get("id")
    row["season_id"] = sid
    row["season_name"] = KNOWN_SEASONS.get(sid)
    row["season_raw"] = sd if not isinstance(sd, (dict, list)) or sid is None else None
    yt = title2yt.get(a.get("title")) or bv2yt_hist.get(bv)
    row["yt_id"] = yt
    exp = bv in AUDIT14 or (yt and yt_expected_sub.get(yt, {}).get("expected", False))
    row["expected_subtitle"] = bool(exp)
    row["srt_stats"] = yt_expected_sub.get(yt) if yt else None
    row["in_queue"] = yt in queue_ids if yt else None
    row["in_master"] = yt in master_ids if yt else None
    row["in_historical"] = bv in hist_bvids or (yt in hist_ids if yt else False)
    rows.append(row)
    if (i + 1) % 20 == 0: print(f"meta {i+1}/{len(pubs)}", flush=True)
    time.sleep(0.15)

for rnd in (1, 2):
    for i, row in enumerate(rows):
        if not row.get("cid"): continue
        j = get("https://api.bilibili.com/x/player/v2", params={"bvid": row["bvid"], "cid": row["cid"]})
        subs = ((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or []
        sub_rounds[rnd][row["bvid"]] = [x.get("lan") for x in subs]
        time.sleep(0.12)
    print(f"subtitle round {rnd} done", flush=True)
    if rnd == 1: time.sleep(5)

for row in rows:
    r1 = sub_rounds[1].get(row["bvid"], []); r2 = sub_rounds[2].get(row["bvid"], [])
    manual = lambda ls: any(l and l.startswith("zh") and l != "ai-zh" for l in ls)
    row["sub_reads"] = [r1, r2]
    row["manual_subtitle"] = bool(manual(r1) or manual(r2))

# ---------- flags ----------
def hour_of(row):
    if not row["pubdate"]: return None
    return int(row["pubdate"][11:13]) + int(row["pubdate"][14:16]) / 60

flags = {"missing_subtitle": [], "night_timestamp": [], "no_collection": [], "unexpected": []}
for row in rows:
    if row["expected_subtitle"] and not row["manual_subtitle"]:
        flags["missing_subtitle"].append({"title": row["title"], "bvid": row["bvid"], "yt_id": row["yt_id"], "reads": row["sub_reads"]})
    h = hour_of(row)
    if h is not None and not (10 <= h < 22):
        flags["night_timestamp"].append({"title": row["title"], "bvid": row["bvid"], "pubdate": row["pubdate"]})
    if not row["season_id"]:
        flags["no_collection"].append({"title": row["title"], "bvid": row["bvid"], "pubdate": row["pubdate"], "historical": row["in_historical"]})
    if not (row["in_historical"] or row["in_queue"] or row["in_master"]):
        flags["unexpected"].append({"title": row["title"], "bvid": row["bvid"], "yt_id": row["yt_id"], "pubdate": row["pubdate"]})

priv_rows = [{"title": a.get("title"), "bvid": a.get("bvid"), "state": a.get("state"),
              "submit_time": ts(a.get("ctime"))} for a in privs]

out = {"generated": ts(int(time.time())), "counts": {"archives": len(archives), "public": len(pubs), "private": len(privs)},
       "public_rows": rows, "private_rows": priv_rows, "flags": flags}
OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps({"counts": out["counts"],
                  "missing_subtitle": len(flags["missing_subtitle"]),
                  "night": len(flags["night_timestamp"]),
                  "no_collection": len(flags["no_collection"]),
                  "unexpected": len(flags["unexpected"])}, ensure_ascii=False))
print("MISSING:", json.dumps(flags["missing_subtitle"], ensure_ascii=False))
print("UNEXPECTED:", json.dumps(flags["unexpected"], ensure_ascii=False))
