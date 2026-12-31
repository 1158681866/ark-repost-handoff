import json, time
from pathlib import Path
import requests
BASE=Path(__file__).resolve().parent
cookies=json.loads((BASE/"bili_cookies.json").read_text())
s=requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36","Referer":"https://member.bilibili.com/york/videoup?new","Origin":"https://member.bilibili.com"})
out={"ts_cst":time.strftime("%Y-%m-%d %H:%M:%S",time.localtime(time.time()+8*3600))}
r=s.get("https://member.bilibili.com/x/vupre/web/draft/list",timeout=30)
dj=r.json(); drafts=dj.get("data") or []
out["draft_code"]=dj.get("code"); out["draft_count"]=len(drafts) if isinstance(drafts,list) else drafts
if isinstance(drafts,list):
    out["drafts"]=[{k:d.get(k) for k in ("id","title","validate")} if isinstance(d,dict) else str(d)[:200] for d in drafts]
r=s.get("https://member.bilibili.com/x/web/archives",params={"pn":1,"ps":50,"status":"all"},timeout=30)
aj=r.json(); entries=(aj.get("data") or {}).get("arc_audits") or []
out["archives_code"]=aj.get("code"); out["page1"]=len(entries)
out["nonpublic"]=[{"bvid":(e.get("Archive") or {}).get("bvid"),"state":(e.get("Archive") or {}).get("state"),"title":(e.get("Archive") or {}).get("title")} for e in entries if (e.get("Archive") or {}).get("state")!=0]
out["latest"]=[((e.get("Archive") or {}).get("bvid"),(e.get("Archive") or {}).get("state"),(e.get("Archive") or {}).get("title")) for e in entries[:5]]
(BASE/"fastpath_20261229_2204run.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))
print(json.dumps(out,ensure_ascii=False,indent=1))
