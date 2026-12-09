import json, time, datetime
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
    j = r.json()
    d = j.get("data") or {}
    audits = d.get("arc_audits") or []
    if not audits:
        break
    for e in audits:
        a = e.get("Archive") or {}
        all_arcs.append({k: a.get(k) for k in ("aid","bvid","title","state","is_only_self","pubdate","duration")})
    pn += 1
    if pn > 12:
        break
    time.sleep(0.5)

(BASE / "backfill_mods_archives_raw.json").write_text(json.dumps(all_arcs, ensure_ascii=False, indent=1))
tz = datetime.timezone(datetime.timedelta(hours=8))
today0 = datetime.datetime(2026,12,8,0,0,0, tzinfo=tz).timestamp()
from collections import Counter
print("total archives:", len(all_arcs))
print("states:", Counter(a["state"] for a in all_arcs))
pub = [a for a in all_arcs if a["state"] == 0]
print("state==0:", len(pub))
pub_old = [a for a in pub if a["pubdate"] and a["pubdate"] < today0]
pub_today = [a for a in pub if a["pubdate"] and a["pubdate"] >= today0]
print("public before today:", len(pub_old), "| public today:", len(pub_today))
for a in sorted(pub_today, key=lambda x: x["pubdate"] or 0):
    print("TODAY:", a["bvid"], datetime.datetime.fromtimestamp(a["pubdate"], tz).strftime("%H:%M"), a["title"])
