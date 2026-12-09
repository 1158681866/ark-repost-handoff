import json, re, time, datetime
import requests
from pathlib import Path

BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0", "Referer": "https://member.bilibili.com/"})

all_arcs = []
pn = 1
while True:
    r = s.get("https://member.bilibili.com/x/web/archives",
              params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
    d = r.json().get("data") or {}
    audits = d.get("arc_audits") or []
    if not audits:
        break
    for e in audits:
        a = e.get("Archive") or {}
        all_arcs.append({k: a.get(k) for k in ("aid","bvid","title","state","is_only_self","desc","source","ptime","duration")})
    pn += 1
    if pn > 12: break
    time.sleep(0.4)

YT = re.compile(r"(?:youtu\.be/|youtube\.com/watch\?v=)([A-Za-z0-9_-]{11})")
def src_id(a):
    for text in (a.get("desc") or "", a.get("source") or ""):
        m = YT.search(text.split("\n")[0] if text == (a.get("desc") or "") else text)
        if m: return m.group(1)
    return None

tz = datetime.timezone(datetime.timedelta(hours=8))
today0 = int(datetime.datetime(2026,12,8,0,0,0, tzinfo=tz).timestamp())
print("today0 epoch:", today0)

items = []
skipped_today = []
for a in all_arcs:
    if a["state"] != 0:
        continue
    sid = src_id(a)
    if not sid:
        continue
    # public pubdate from view API
    r = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": a["bvid"]}, timeout=30)
    j = r.json(); vd = j.get("data") or {}
    pd_ = vd.get("pubdate")
    rec = {"aid": a["aid"], "bvid": a["bvid"], "title": a["title"], "source_id": sid,
           "pubdate": pd_, "pubdate_str": datetime.datetime.fromtimestamp(pd_, tz).strftime("%Y-%m-%d %H:%M") if pd_ else None}
    if pd_ and pd_ >= today0:
        skipped_today.append(rec)
    else:
        items.append(rec)
    time.sleep(0.3)

items.sort(key=lambda x: x["pubdate"] or 0)
(BASE / "backfill_mods_items.json").write_text(json.dumps(items, ensure_ascii=False, indent=1))
print("repost public before today:", len(items))
print("repost public today (excluded):", len(skipped_today))
for r in skipped_today: print("  TODAY:", r["bvid"], r["pubdate_str"], r["title"])
for r in items: print(" ", r["bvid"], r["pubdate_str"], r["source_id"], r["title"])
