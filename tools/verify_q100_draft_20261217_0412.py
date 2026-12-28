import json, time
from pathlib import Path
import requests
BASE=Path(__file__).resolve().parent
cookies=json.loads((BASE/"bili_cookies.json").read_text())
s=requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent":"Mozilla/5.0","Referer":"https://member.bilibili.com/"})
did=4278747
v=s.get("https://member.bilibili.com/x/vupre/web/draft/view",params={"id":did},timeout=30).json()
data=v.get("data") or {}
desc=data.get("desc") or ""
out={"id":did,"code":v.get("code"),"title":data.get("title"),"tid":data.get("tid"),
"season_id":data.get("season_id"),"cover":data.get("cover"),"tag":data.get("tag"),
"desc_yt_link_count":desc.count("fTRSJCz8ok8"),"desc_head":desc[:200],
"videos":data.get("videos"),"verified_cst":time.strftime("%Y-%m-%d %H:%M",time.localtime(time.time()+8*3600))}
print(json.dumps(out,ensure_ascii=False,indent=1))
Path(BASE.parent/"work/fTRSJCz8ok8/verify_draft.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))
