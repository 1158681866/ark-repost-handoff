#!/usr/bin/env python3
"""Midday subtitle sweep 2026-12-10: items submitted 2026-11-28..2026-12-10
(Dec-3 flip batch + Dec 4-10 publishes). 3 spaced player/v2 rounds.
Read-only except it writes the report JSON. No attaches here."""
import json, re, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
WORK = Path("/home/hatch/workspace/youtube_to_bilibili/work")
OUT = Path("/home/hatch/workspace/goals/ark-build-tutorial-repost-backlog/hidden_files/midday_subtitle_sweep_20261210.json")
cookies = json.loads((BASE / "bili_cookies.json").read_text())
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://www.bilibili.com/", "Origin": "https://www.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

CUTOFF = 1764288000  # 2026-11-28 00:00 UTC
items = []  # {bvid, aid, ctime, title}
seen = set()
for pn in (1, 2, 3, 4, 5, 6):
    r = s.get("https://member.bilibili.com/x/web/archives",
              params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
    for entry in (r.json().get("data") or {}).get("arc_audits") or []:
        a = entry.get("Archive") or {}
        bvid = a.get("bvid")
        if bvid in seen:
            continue
        seen.add(bvid)
        t = a.get("title") or ""
        if not t.startswith("方舟生存飞升"):
            continue
        ct = a.get("ctime") or 0
        if ct < CUTOFF:
            continue
        items.append({"bvid": bvid, "aid": a.get("aid"), "ctime": ct,
                      "ctime_cst": time.strftime("%m-%d %H:%M", time.localtime(ct + 8 * 3600)),
                      "state": a.get("state"), "title": t})
print("candidates:", len(items))

# Per item: cid + yt id + view subtitle list, and speech verdict from work dir.
for it in items:
    try:
        r = s.get("https://api.bilibili.com/x/web-interface/view",
                  params={"bvid": it["bvid"]}, timeout=30)
        d = r.json().get("data") or {}
        pages = d.get("pages") or [{}]
        it["cid"] = pages[0].get("cid")
        desc = d.get("desc") or ""
        m = re.search(r"youtu\.be/([A-Za-z0-9_-]{11})", desc)
        it["yt_id"] = m.group(1) if m else None
        it["view_subs"] = [(x.get("lan"), x.get("lan_doc")) for x in (d.get("subtitle") or {}).get("list") or []]
    except Exception as e:
        it["cid"] = None; it["yt_id"] = None; it["view_subs"] = []; it["view_err"] = str(e)
    yt = it.get("yt_id")
    if yt:
        wd = WORK / yt
        it["has_bili_srt"] = (wd / "full_bilingual_bili.srt").exists()
        it["has_srt"] = (wd / "full_bilingual.srt").exists()
        it["work_dir"] = wd.exists()
    else:
        it["has_bili_srt"] = False; it["has_srt"] = False; it["work_dir"] = False
    time.sleep(0.15)

# 3 spaced player/v2 rounds, ~30s apart.
for rnd in (1, 2, 3):
    for it in items:
        if not it.get("cid"):
            it.setdefault("reads", []).append(None)
            continue
        try:
            r = s.get("https://api.bilibili.com/x/player/v2",
                      params={"aid": it["aid"], "cid": it["cid"]}, timeout=30)
            subs = (((r.json().get("data") or {}).get("subtitle") or {}).get("subtitles") or [])
            it.setdefault("reads", []).append(sorted({x.get("lan") for x in subs}))
        except Exception as e:
            it.setdefault("reads", []).append("ERR:" + str(e))
        time.sleep(0.12)
    print("round", rnd, "done", time.strftime("%H:%M:%S", time.localtime()))
    if rnd < 3:
        time.sleep(30)

for it in items:
    reads = it.get("reads") or []
    it["zh_seen"] = any(isinstance(x, list) and "zh" in x for x in reads)
    it["zh_hans_seen"] = any(isinstance(x, list) and "zh-Hans" in x for x in reads)
OUT.write_text(json.dumps(items, ensure_ascii=False, indent=1))
print("saved", OUT)
n_should = sum(1 for i in items if i["has_bili_srt"])
n_ok = sum(1 for i in items if i["has_bili_srt"] and i["zh_seen"])
n_missing = [i for i in items if i["has_bili_srt"] and not i["zh_seen"]]
n_music = [i for i in items if not i["has_bili_srt"]]
print(f"speech items: {n_should}, zh seen: {n_ok}, MISSING: {len(n_missing)}")
for i in n_missing:
    print(" MISSING:", i["bvid"], i["title"][:30], "| yt:", i["yt_id"], "| reads:", i["reads"], "| view_subs:", i.get("view_subs"))
print(f"music-only/no-SRT items: {len(n_music)}")
for i in n_music:
    ph = [r for r in (i.get("reads") or []) if isinstance(r, list) and r and r != ["ai-zh"]]
    if ph:
        print(" PHANTOM-TRACK?:", i["bvid"], i["title"][:30], "| reads:", i["reads"])
