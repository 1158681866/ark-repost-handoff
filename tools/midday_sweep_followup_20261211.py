#!/usr/bin/env python3
"""Midday sweep follow-up 2026-12-10: 5 extra spaced player/v2 rounds for the
8 items whose view list shows zh but whose 3 sweep reads showed only ai-zh.
Read-only."""
import json, time
from pathlib import Path
import requests

BASE = Path("/home/hatch/workspace/youtube_to_bilibili/tools")
OUT = Path("/home/hatch/workspace/goals/ark-build-tutorial-repost-backlog/hidden_files/midday_sweep_followup_20261211.json")
cookies = json.loads((BASE / "bili_cookies.json").read_text())
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://www.bilibili.com/", "Origin": "https://www.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

TARGETS = [
    ("BV131CjzfECZ", 117761544159659, 44330192770, "星耀15个新洞穴"),
    ("BV1yCC6z7Et7", 117759295947704, 44317082087, "精灵桥"),
    ("BV1dsCYzjE9B", 117753423857118, 44285693323, "创世纪26个洞穴"),
    ("BV1VmkZzyEBQ", 117749716091291, 44281302982, "悬挂橡果树屋"),
    ("BV1LbkSzREK8", 117744162832646, 44235623931, "10个肾上腺素时刻"),
    ("BV1KmkSzkEMt", 117743961507216, 44246371457, "哥特式联排别墅"),
    ("BV1TekazbEcd", 117731580054439, 44177100112, "姜饼小屋"),
    ("BV1oEkpz2ECH", 117726982967718, 44145117027, "瓦尔盖罗建造挑战赛"),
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
