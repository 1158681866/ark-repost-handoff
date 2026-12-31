import json,time
from pathlib import Path
import requests
BASE=Path(__file__).resolve().parent
cookies=json.loads((BASE/"bili_cookies.json").read_text())
s=requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent":"Mozilla/5.0","Referer":"https://member.bilibili.com/"})
for i in range(9):
    r=s.get("https://member.bilibili.com/x/web/archives",params={"pn":1,"ps":5,"status":"all"},timeout=30)
    entries=(r.json().get("data") or {}).get("arc_audits") or []
    for e in entries:
        a=e.get("Archive") or {}
        if a.get("bvid")=="BV1uu2AzoEdK":
            print(time.strftime("%H:%M:%S",time.localtime(time.time()+8*3600)),"state",a.get("state"),a.get("state_desc"),"only_self",a.get("is_only_self"),flush=True)
            if a.get("state") in (-50,0):
                raise SystemExit(0)
    if i<8: time.sleep(60)
