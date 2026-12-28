#!/usr/bin/env python3
import json, time
from pathlib import Path
import requests
BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)
BVID = "BV1EVCQzqE3s"

def find(bvid):
    for pn in range(1, 8):
        r = s.get("https://member.bilibili.com/x/web/archives", params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
        j = r.json(); assert j.get("code") == 0, j
        audits = (j.get("data") or {}).get("arc_audits") or []
        for e in audits:
            if (e.get("Archive") or {}).get("bvid") == bvid:
                return e
        if len(audits) < 50: break
        time.sleep(1.5)
    return None

e = find(BVID); assert e
a = e["Archive"]; AID = a["aid"]
print("before desc:", repr(a["desc"]))
print("before state_desc:", a.get("state_desc"), "limit_state:", a.get("limit_state"),
      "state:", a.get("state"), "is_only_self:", a.get("is_only_self"), "tid:", a.get("tid"))
new_desc = a["desc"].replace("。我们的QQ群：427329537", "。")
assert "427329537" not in new_desc and "youtu.be/mC1dzvA74j4" in new_desc
print("after desc:", repr(new_desc))

view = s.get("https://member.bilibili.com/x/vupre/web/archive/view", params={"aid": AID}, timeout=30).json().get("data") or {}
vids = view.get("videos") or []; assert vids
v0 = vids[0]
j = s.get("https://member.bilibili.com/x2/creative/web/season/aid", params={"id": AID}, timeout=30).json()
d = j.get("data") or {}
season_id = d.get("id") if isinstance(d, dict) else None
print("season_id:", season_id, "cid:", v0.get("cid"), "filename:", v0.get("filename"))

payload = {"aid": AID, "bvid": BVID, "title": a.get("title"), "tid": a.get("tid"),
           "desc": new_desc, "tag": a.get("tag"), "cover": a.get("cover"),
           "copyright": a.get("copyright"), "no_reprint": a.get("no_reprint"),
           "source": a.get("source"), "is_only_self": a.get("is_only_self") or 0,
           "season_id": season_id or 0, "subtitle": {"open": 0},
           "videos": [{"title": a.get("title"), "desc": "", "filename": v0.get("filename"), "cid": v0.get("cid")}]}
r = s.post("https://member.bilibili.com/x/vu/web/edit", params={"csrf": CSRF}, json=payload, timeout=60)
print("edit ->", r.status_code, r.text[:400])
assert r.json().get("code") == 0, "edit failed"

for wait in (5, 20, 40):
    time.sleep(wait)
    e2 = find(BVID); a2 = e2["Archive"]
    print(f"verify +{wait}s desc:", repr(a2.get("desc")))
    print("  state:", a2.get("state"), "state_desc:", a2.get("state_desc"),
          "limit_state:", a2.get("limit_state"), "reject_reason:", a2.get("reject_reason"),
          "problem_detail:", json.dumps(e2.get("problem_detail"), ensure_ascii=False)[:300])
    print("  title/tid/is_only_self:", a2.get("title"), a2.get("tid"), a2.get("is_only_self"))
    if a2.get("desc") == new_desc and not a2.get("limit_state"):
        break
j = s.get("https://member.bilibili.com/x2/creative/web/season/aid", params={"id": AID}, timeout=30).json()
d2 = j.get("data") or {}
print("verify season_id:", d2.get("id") if isinstance(d2, dict) else None)
# public view
v = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": BVID}, timeout=30).json()
vd = v.get("data") or {}
print("view code:", v.get("code"), "title:", vd.get("title"), "desc:", repr(vd.get("desc")))
json.dump({"before_desc": a["desc"], "after_desc": new_desc,
           "state_desc_after": a2.get("state_desc"), "limit_state_after": a2.get("limit_state")},
          open(BASE / "fix_o49_desc.json", "w"), ensure_ascii=False, indent=1)
print("DONE")
