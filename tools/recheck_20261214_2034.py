import json,time,requests
from pathlib import Path
BASE=Path(__file__).resolve().parent
cookies=json.loads((BASE/"bili_cookies.json").read_text())
s=requests.Session();s.cookies.update(cookies);s.headers.update({"User-Agent":"Mozilla/5.0","Referer":"https://member.bilibili.com/"})
out={"run":"2026-12-14 20:34 CST supervisor","steps":[]}
for n in range(1,9):
    r=s.get("https://member.bilibili.com/x/web/archives",params={"pn":1,"ps":20,"coop":1,"interactive":1},timeout=30)
    items=((r.json().get("data") or {}).get("arc_audits") or [])
    states={}
    for it in items:
        a=it.get("Archive") or it
        if a.get("bvid") in ("BV1reCRzSELp","BV14KCdzZEAq"):
            states[a["bvid"]]=(a.get("state"),a.get("is_only_self"))
    r=s.get("https://api.bilibili.com/x/player/v2",params={"aid":117784277161985,"cid":44446650221},timeout=30)
    player=[x.get("lan") for x in (((r.json().get("data") or {}).get("subtitle") or {}).get("subtitles") or [])]
    rv=s.get("https://api.bilibili.com/x/web-interface/view",params={"bvid":"BV14KCdzZEAq"},timeout=30)
    view=[x.get("lan") for x in ((((rv.json().get("data") or {}).get("subtitle") or {}).get("list")) or [])]
    step={"n":n,"ts_utc":time.strftime("%H:%M:%S"),"states":states,"player_7lEr":player,"view_7lEr":view}
    out["steps"].append(step);print(step,flush=True)
    if states.get("BV1reCRzSELp",[None])[0]==-50: break
    if n<8: time.sleep(30)
out["q77_state"]=out["steps"][-1]["states"].get("BV1reCRzSELp")
out["zh_hits"]=sum(1 for st in out["steps"] if any(x.startswith("zh") and x!="ai-zh" for x in st["player_7lEr"]+st["view_7lEr"]))
(BASE/"recheck_20261214_2034.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))
print(json.dumps(out,ensure_ascii=False))
