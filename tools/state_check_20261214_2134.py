#!/usr/bin/env python3
import json, time
from pathlib import Path
import requests
BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0", "Referer": "https://member.bilibili.com/"})
out = {"ts_cst": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() + 8*3600 - time.timezone if False else time.time()))}
# archives: page through recent
r = s.get("https://member.bilibili.com/x/web/archives", params={"pn": 1, "ps": 20, "coop": 1, "interactive": 1}, timeout=30)
j = r.json(); out["archives_code"] = j.get("code")
items = ((j.get("data") or {}).get("arc_audits") or [])
targets = {"BV1reCRzSELp", "BV14KCdzZEAq"}
found = []
for it in items:
    a = it.get("Archive") or it.get("archive") or it
    if a.get("bvid") in targets:
        found.append({k: a.get(k) for k in ("bvid", "aid", "state", "state_desc", "is_only_self", "title", "ptime", "pubdate")})
out["targets"] = found
out["recent"] = [((it.get("Archive") or it).get("bvid"), (it.get("Archive") or it).get("state"), (it.get("Archive") or it).get("is_only_self")) for it in items[:8]]
r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
j = r.json(); out["draft_code"] = j.get("code")
data = j.get("data")
drafts = data if isinstance(data, list) else ((data or {}).get("drafts") or (data or {}).get("list") or [])
out["drafts"] = [{k: d.get(k) for k in ("id", "title", "validate")} for d in drafts] if isinstance(drafts, list) else str(type(drafts))
# subtitle reads for fast item
for bvid, aid, cid in [("BV14KCdzZEAq", 117784277161985, 44446650221), ("BV1reCRzSELp", 117784629478807, 44449336492)]:
    r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": aid, "cid": cid}, timeout=30)
    lans = [x.get("lan") for x in (((r.json().get("data") or {}).get("subtitle") or {}).get("subtitles") or [])]
    rv = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": bvid}, timeout=30)
    vlans = [x.get("lan") for x in ((((rv.json().get("data") or {}).get("subtitle") or {}).get("list")) or [])]
    out[bvid] = {"player": lans, "view": vlans}
print(json.dumps(out, ensure_ascii=False, indent=1))
(BASE / "state_check_20261214_2134.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
