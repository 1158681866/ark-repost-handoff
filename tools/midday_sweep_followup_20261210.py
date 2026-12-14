#!/usr/bin/env python3
"""Midday sweep follow-up 2026-12-10: 5 extra spaced player/v2 rounds for the
4 items whose view list shows zh but whose 3 sweep reads showed only ai-zh.
Read-only."""
import json, time
from pathlib import Path
import requests

BASE = Path("/home/hatch/workspace/youtube_to_bilibili/tools")
OUT = Path("/home/hatch/workspace/goals/ark-build-tutorial-repost-backlog/hidden_files/midday_sweep_followup_20261210.json")
cookies = json.loads((BASE / "bili_cookies.json").read_text())
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://www.bilibili.com/", "Origin": "https://www.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

TARGETS = [
    ("BV1ZxCvzWEpB", 117754178832178, 44295982458, "q51 精灵高塔"),
    ("BV1t5kYzcEiK", 117733626813907, 44196561819, "星耀沙漠20个最佳建家点"),
    ("BV1i7kazuEAf", 117731764476208, 44180504664, "姜饼屋"),
    ("BV1jEkpzmETp", 117726983029735, 44146625289, "冬季建造挑战赛"),
]
res = {b: [] for b, _, _, _ in TARGETS}
for rnd in (1, 2, 3, 4, 5):
    for bvid, aid, cid, label in TARGETS:
        try:
            r = s.get("https://api.bilibili.com/x/player/v2",
                      params={"aid": aid, "cid": cid}, timeout=30)
            subs = (((r.json().get("data") or {}).get("subtitle") or {}).get("subtitles") or [])
            res[bvid].append(sorted({x.get("lan") for x in subs}))
        except Exception as e:
            res[bvid].append("ERR:" + str(e))
    print("round", rnd, "done", time.strftime("%H:%M:%S", time.localtime()), flush=True)
    if rnd < 5:
        time.sleep(40)
for bvid, aid, cid, label in TARGETS:
    reads = res[bvid]
    print(bvid, label, "zh_seen:", any(isinstance(x, list) and "zh" in x for x in reads), "reads:", reads)
OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1))
print("saved", OUT)
