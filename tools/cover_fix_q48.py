#!/usr/bin/env python3
"""Cover fix for tutorial #48 BV1VmkZzyEBQ: swap English original cover for the PIL-composite Chinese redraw.
Rehost via article bucket -> mirrored x/vu/web/edit changing ONLY cover -> re-verify everything.
(Modelled on cover_fix_o20.py.)"""
import hashlib, json, subprocess, time
from pathlib import Path
import requests

BASE = Path("/home/hatch/workspace/youtube_to_bilibili/tools")
COVERS = BASE.parent / "covers"
BVID = "BV1VmkZzyEBQ"
SEASON_ID = 5279352
LOCAL = COVERS / "wqpP9qihSaE_zh.jpg"
OUT = BASE / "cover_fix_q48_result.json"

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)
anon = requests.Session(); anon.headers.update({"User-Agent": UA["User-Agent"]})

result = {"item": "tutorial #48 BV1VmkZzyEBQ 方舟生存飞升 悬挂橡果树屋基地建造教程",
          "redraw_route": "PIL composite (colour-mask erase + Telea inpaint + blur backdrop + Noto Sans CJK Bold render, hatched extrusion)",
          "redraw_file": "covers/wqpP9qihSaE_zh.jpg",
          "translation": "ACORN BASE GUIDE -> 橡果 / 基地 / 指南 (yellow, yellow, white — original colour blocks kept)"}

def find_archive(bvid, tries=5):
    for _ in range(tries):
        for pn in (1, 2, 3):
            r = s.get("https://member.bilibili.com/x/web/archives", params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
            for entry in (r.json().get("data") or {}).get("arc_audits") or []:
                a = entry.get("Archive") or {}
                if a.get("bvid") == bvid: return a
        time.sleep(4)
    raise SystemExit("archive not found")

def archive_view(aid):
    r = s.get("https://member.bilibili.com/x/vupre/web/archive/view", params={"aid": aid}, timeout=30)
    return r.json().get("data") or {}

def season_of(aid):
    r = s.get("https://member.bilibili.com/x2/creative/web/season/aid", params={"id": aid}, timeout=30)
    j = r.json()
    if j.get("code") != 0: return None
    d = j.get("data") or {}
    return (d.get("season") or d).get("id")

# --- snapshot BEFORE ---
before = find_archive(BVID)
AID = before.get("aid")
result["aid"] = AID
result["before"] = {k: before.get(k) for k in ("title", "desc", "tag", "tid", "cover", "is_only_self", "state", "copyright", "no_reprint", "source")}
print("aid:", AID, "| before cover:", before.get("cover"), flush=True)
assert before.get("is_only_self") == 0 and before.get("state") == 0, "archive not public!"

# --- 1. rehost redrawn cover via article bucket ---
data = LOCAL.read_bytes()
local_md5 = hashlib.md5(data).hexdigest()
r = s.post("https://api.bilibili.com/x/upload/web/image",
           files={"file": (LOCAL.name, data, "image/jpeg")},
           data={"bucket": "article", "csrf": CSRF}, timeout=90)
j = r.json()
assert j.get("code") == 0, f"image upload failed: {r.status_code} {r.text[:300]}"
new_url = j["data"]["location"]
result["article_bucket_url"] = new_url
print("new cover url:", new_url, flush=True)

# --- 2. verify byte-identical via curl ---
tmp = "/tmp/q48_cover_fetch.jpg"
subprocess.run(["curl", "-sL", "-o", tmp, new_url], check=True, timeout=120)
fetched = Path(tmp).read_bytes()
result["fetch_bytes"] = len(fetched); result["local_bytes"] = len(data)
result["fetch_md5_match"] = hashlib.md5(fetched).hexdigest() == local_md5
print("byte-identical:", result["fetch_md5_match"], len(fetched), "vs", len(data), flush=True)
assert result["fetch_md5_match"], "cover fetch not byte-identical"

# --- 3. mirrored edit, ONLY cover changes ---
view = archive_view(AID)
vids = view.get("videos") or []
assert vids, "archive/view no videos"
v0 = vids[0]
a = before
payload = {"aid": AID, "bvid": BVID, "title": a.get("title"), "tid": a.get("tid"),
           "desc": a.get("desc"), "tag": a.get("tag"), "cover": new_url,
           "copyright": a.get("copyright"), "no_reprint": a.get("no_reprint"),
           "source": a.get("source"), "is_only_self": 0, "season_id": SEASON_ID,
           "subtitle": {"open": 0},
           "videos": [{"title": a.get("title"), "desc": "", "filename": v0.get("filename"), "cid": v0.get("cid")}]}
ej = {}
for attempt in (1, 2):
    rr = s.post("https://member.bilibili.com/x/vu/web/edit",
                params={"t": int(time.time() * 1000), "csrf": CSRF}, json=payload, timeout=60)
    ej = rr.json()
    result["edit_code"] = ej.get("code"); result["edit_msg"] = str(ej.get("message"))[:200]
    print("edit:", ej.get("code"), ej.get("message"), flush=True)
    if ej.get("code") == 21070 and attempt == 1:
        time.sleep(65); continue
    break
assert ej.get("code") == 0, f"edit failed: {ej}"

# --- 4. re-verify member-side (state may flicker briefly; poll) ---
norm = lambda u: (u or "").replace("http://", "https://", 1)
after = None
for _ in range(6):
    time.sleep(5)
    after = find_archive(BVID)
    if after.get("state") == 0: break
result["after"] = {k: after.get(k) for k in ("title", "desc", "tag", "tid", "cover", "is_only_self", "state", "copyright", "no_reprint", "source")}
result["season_after"] = season_of(AID)
result["cover_field_is_new"] = norm(after.get("cover")) == norm(new_url)
result["fields_unchanged"] = all(after.get(k) == before.get(k) for k in ("title", "desc", "tag", "tid", "is_only_self", "copyright", "no_reprint", "source"))
print("member verify: cover_is_new =", result["cover_field_is_new"], "| fields_unchanged =", result["fields_unchanged"],
      "| state =", after.get("state"), "| season:", result["season_after"], flush=True)

# --- 4b. stored cover bytes md5 vs local redraw ---
tmp2 = "/tmp/q48_stored_fetch.jpg"
subprocess.run(["curl", "-sL", "-o", tmp2, after.get("cover")], check=True, timeout=120)
stored = Path(tmp2).read_bytes()
result["stored_cover_url"] = after.get("cover")
result["stored_bytes_md5_match_local_redraw"] = hashlib.md5(stored).hexdigest() == local_md5
print("stored bytes md5 match:", result["stored_bytes_md5_match_local_redraw"], flush=True)

# --- 5. public view API pic (account session — anon may 412 from this VM) ---
av = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": BVID}, timeout=30)
vd = av.json().get("data") or {}
result["view_pic"] = vd.get("pic")
result["public_view_pic_is_new"] = norm(vd.get("pic")) == norm(after.get("cover"))
print("public verify: pic_is_new =", result["public_view_pic_is_new"], flush=True)

OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1))
print("DONE", flush=True)
