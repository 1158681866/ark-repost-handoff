import json,time
from pathlib import Path
import requests
BASE=Path(__file__).resolve().parent
cookies=json.loads((BASE/"bili_cookies.json").read_text()); CSRF=cookies["bili_jct"]
s=requests.Session(); s.cookies.update(cookies); s.headers.update({"User-Agent":"Mozilla/5.0","Referer":"https://www.bilibili.com/video/BV1NcUzzdEug"})
AID=117810651012371
text=(BASE.parent/"work/RGeuO2mQz1Q/mod_comment.txt").read_text().strip()
lines=text.splitlines(); header=lines[0]; rest=lines[1:]
# entries are name+url pairs
entries=["\n".join(rest[i:i+2]) for i in range(0,len(rest),2)]
parts=[]; cur=header+"（1/2）"
for e in entries:
    if len(cur)+1+len(e)>950:
        parts.append(cur); cur="本期跨平台模组清单（续）：\n"+e
    else:
        cur+="\n"+e
parts.append(cur)
print([len(p) for p in parts])
# check existing top / own comments to avoid dup
rj=s.get("https://api.bilibili.com/x/v2/reply/main",params={"oid":AID,"type":1,"mode":3,"ps":20,"pn":1},timeout=30).json()
dd=rj.get("data") or {}; top=((dd.get("top") or {}).get("upper")) or None
print("existing_top", top.get("rpid") if top else None)
if top: raise SystemExit("already pinned")
rpids=[]
for i,p in enumerate(parts):
    rr=s.post("https://api.bilibili.com/x/v2/reply/add",data={"oid":AID,"type":1,"message":p,"plat":1,"csrf":CSRF},timeout=30)
    jj=rr.json(); print(i,jj.get("code"),jj.get("message"))
    if jj.get("code")!=0: raise SystemExit(f"post {i} failed {jj}")
    rpids.append((jj.get("data") or {}).get("rpid")); time.sleep(4)
pr=s.post("https://api.bilibili.com/x/v2/reply/top",data={"oid":AID,"type":1,"rpid":rpids[0],"action":1,"csrf":CSRF},timeout=30)
print("pin",pr.json().get("code"),pr.json().get("message")); time.sleep(3)
for n in range(3):
    vj=s.get("https://api.bilibili.com/x/v2/reply/main",params={"oid":AID,"type":1,"mode":3,"ps":20,"pn":1},timeout=30).json()
    tu=(((vj.get("data") or {}).get("top") or {}).get("upper")) or {}
    replies=(vj.get("data") or {}).get("replies") or []
    print("verify",n,"top",tu.get("rpid"),"replies",[r.get("rpid") for r in replies])
    if tu.get("rpid")==rpids[0]: break
    time.sleep(5)
Path(BASE/"pin_RGeuO2mQz1Q_split.json").write_text(json.dumps({"rpids":rpids,"pinned":rpids[0],"parts_len":[len(p) for p in parts]},ensure_ascii=False,indent=1))
