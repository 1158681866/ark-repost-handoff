#!/usr/bin/env python3
import json, time
from pathlib import Path
import requests
BASE=Path(__file__).resolve().parent
OUT=Path.home()/"workspace/goals/ark-build-tutorial-repost-backlog/hidden_files/midday_subtitle_sweep_20261217.json"
cookies=json.loads((BASE/"bili_cookies.json").read_text())
s=requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent":"Mozilla/5.0","Referer":"https://member.bilibili.com/"})
recs=json.loads(OUT.read_text())
todo=[r for r in recs if r.get("state")==0 and not r.get("is_only_self") and r.get("has_bili_srt") and r.get("view_zh") and not r.get("player_zh")]
phantom=[r for r in recs if r["bvid"]=="BV1qzm1zFEgN"]
todo=todo+phantom
print("followup",len(todo),[r["bvid"] for r in todo],flush=True)
for i in range(5):
    time.sleep(20)
    for r in todo:
        j=s.get("https://api.bilibili.com/x/player/v2",params={"aid":r["aid"],"cid":r["cid"]},timeout=30).json()
        subs=((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or []
        r.setdefault("followup_reads",[]).append([x.get("lan") for x in subs])
        time.sleep(0.3)
    print("round",i+1,[(r["bvid"],r["followup_reads"][-1]) for r in todo],flush=True)
for r in todo:
    r["followup_player_zh"]=any(l in ("zh","zh-Hans") for rd in r["followup_reads"] for l in rd)
    print("RESULT",r["bvid"],r["title"],"followup_zh",r["followup_player_zh"],r["followup_reads"],flush=True)
OUT.write_text(json.dumps(recs,ensure_ascii=False,indent=1))
