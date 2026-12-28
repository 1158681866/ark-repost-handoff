import json, time
from pathlib import Path
import requests
BASE=Path(__file__).resolve().parent
cookies=json.loads((BASE/"bili_cookies.json").read_text()); CSRF=cookies["bili_jct"]
s=requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent":"Mozilla/5.0","Referer":"https://www.bilibili.com/video/BV16pUmzkERh"})
AID=117832813644095; OLD=327849129840; MY=3037486
OLD_TEXT="本视频使用的皮肤模组：\nGolden Dynasty Eastern Cosmetics\nhttps://www.curseforge.com/ark-survival-ascended/mods/golden-dynasty-eastern-cosmetics"
NEW_TEXT=OLD_TEXT+"\narkitects-paradise（花园顶玻璃，原作者评论补充）\nhttps://www.curseforge.com/ark-survival-ascended/mods/arkitects-paradise"
RISK={-412,-509,-503,12015}
out={"ts_cst":time.strftime("%Y-%m-%d %H:%M:%S",time.localtime(time.time()+8*3600)),"bvid":"BV16pUmzkERh","aid":AID,"old_rpid":OLD,"new_text":NEW_TEXT}
def main_read():
    j=s.get("https://api.bilibili.com/x/v2/reply/main",params={"oid":AID,"type":1,"mode":3,"ps":20,"pn":1},timeout=30).json()
    if j.get("code") in RISK: raise SystemExit(f"RISK {j}")
    d=j.get("data") or {}; top=((d.get("top") or {}).get("upper")) or {}
    mine=[{"rpid":r.get("rpid"),"text":((r.get("content") or {}).get("message") or "")} for r in (d.get("replies") or []) if r.get("mid")==MY]
    return {"code":j.get("code"),"top_rpid":top.get("rpid"),"top_text":((top.get("content") or {}).get("message") or ""),"mine":mine}
pre=main_read(); out["pre"]=pre
assert pre["top_rpid"]==OLD and pre["top_text"]==OLD_TEXT, pre
assert not any("arkitects-paradise" in m["text"] for m in pre["mine"]), pre
j=s.post("https://api.bilibili.com/x/v2/reply/add",data={"oid":AID,"type":1,"message":NEW_TEXT,"plat":1,"csrf":CSRF},timeout=30).json()
out["post"]={"code":j.get("code"),"message":j.get("message"),"rpid":(j.get("data") or {}).get("rpid")}
if j.get("code") in RISK or j.get("code")!=0 or not out["post"]["rpid"]:
    print(json.dumps(out,ensure_ascii=False,indent=1)); (BASE/"owed_pin_merge_q150_20261227_1149run.json").write_text(json.dumps(out,ensure_ascii=False,indent=1)); raise SystemExit("POST FAILED")
new=out["post"]["rpid"]; time.sleep(4)
j=s.post("https://api.bilibili.com/x/v2/reply/top",data={"oid":AID,"type":1,"rpid":new,"action":1,"csrf":CSRF},timeout=30).json()
out["pin"]={"code":j.get("code"),"message":j.get("message")}; time.sleep(4)
mid=main_read(); out["after_pin"]=mid
assert mid["top_rpid"]==new and mid["top_text"]==NEW_TEXT, mid
j=s.post("https://api.bilibili.com/x/v2/reply/del",data={"oid":AID,"type":1,"rpid":OLD,"csrf":CSRF},timeout=30).json()
out["delete_old"]={"code":j.get("code"),"message":j.get("message")}
reads=[]
for n in range(2):
    time.sleep(20); r=main_read(); reads.append(r)
out["verify_reads"]=reads
out["ok"]=all(r["top_rpid"]==new and r["top_text"]==NEW_TEXT and OLD not in [m["rpid"] for m in r["mine"]] for r in reads) and out["delete_old"]["code"]==0
print(json.dumps(out,ensure_ascii=False,indent=1))
(BASE/"owed_pin_merge_q150_20261227_1149run.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))
