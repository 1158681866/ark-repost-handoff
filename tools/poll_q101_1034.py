import json, time
from pathlib import Path
import requests
BASE=Path(__file__).resolve().parent
cookies=json.loads((BASE/"bili_cookies.json").read_text())
s=requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent":"Mozilla/5.0","Referer":"https://member.bilibili.com/"})
for i in range(10):
    r=s.get("https://member.bilibili.com/x/web/archives",params={"pn":1,"ps":5,"coop":1,"interactive":1},timeout=30)
    j=r.json(); items=((j.get("data") or {}).get("arc_audits") or [])
    for it in items:
        a=it.get("Archive") or it.get("archive") or it
        if a.get("bvid")=="BV1oJmdzXEnG":
            print(time.strftime("%H:%M:%S",time.localtime(time.time()+8*3600)),"state",a.get("state"),"only_self",a.get("is_only_self"),flush=True)
            if a.get("state") in (-50,0):
                raise SystemExit(0)
    time.sleep(75)
print("not settled")
