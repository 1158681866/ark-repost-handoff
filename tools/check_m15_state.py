import json, time
import requests
from pathlib import Path

BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0", "Referer": "https://member.bilibili.com/"})

AID = 117738492141554
BVID = "BV1HDCMzpEDt"

# member archive state
found = None
for pn in (1, 2, 3):
    r = s.get("https://member.bilibili.com/x/web/archives",
              params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
    d = r.json().get("data") or {}
    for e in d.get("arc_audits") or []:
        a = e.get("Archive") or {}
        if a.get("aid") == AID:
            found = a
            break
    if found:
        break
if found:
    print(json.dumps({k: found.get(k) for k in ("aid", "bvid", "title", "state", "is_only_self", "pubdate", "duration")}, ensure_ascii=False))
else:
    print("NOT_FOUND_IN_ARCHIVES")

# public view (pubdate / state)
r = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": BVID}, timeout=30)
j = r.json()
d = j.get("data") or {}
print("view code:", j.get("code"), "pubdate:", d.get("pubdate"),
      time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(d["pubdate"])) if d.get("pubdate") else None,
      "title:", d.get("title"))

# current subtitle tracks
r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": AID, "cid": 44220221503}, timeout=30)
subs = ((r.json().get("data") or {}).get("subtitle") or {}).get("subtitles") or []
print("tracks:", [x.get("lan") for x in subs])
