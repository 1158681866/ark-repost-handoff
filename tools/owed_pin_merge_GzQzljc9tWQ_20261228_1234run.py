import json, time
from pathlib import Path
import requests
BASE=Path(__file__).resolve().parent
cookies=json.loads((BASE/"bili_cookies.json").read_text()); CSRF=cookies["bili_jct"]
s=requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent":"Mozilla/5.0","Referer":"https://www.bilibili.com/video/BV1eSUJznENy"})
BVID="BV1eSUJznENy"; MY=3037486
NEW_TEXT=("原视频使用的模组/皮肤清单（来自原作者）：\nMODS:\n"
"https://www.curseforge.com/ark-survival-ascended/mods/arkitects-paradise\n"
"https://www.curseforge.com/ark-survival-ascended/mods/world-builder")
RISK={-412,-509,-503,12015}
v=s.get("https://api.bilibili.com/x/web-interface/view",params={"bvid":BVID},timeout=30).json()
vd=v.get("data") or {}; AID=vd.get("aid")
out={"ts_cst":time.strftime("%Y-%m-%d %H:%M:%S",time.localtime(time.time()+8*3600)),"bvid":BVID,"aid":AID,
 "view_code":v.get("code"),"title":vd.get("title"),"state":vd.get("state"),"new_text":NEW_TEXT,
 "note":"owed recheck 2026-12-28 12:34: source no pinned comment (31 comments), desc no mods, no chapters; author replies name arkitects-paradise and world-builder (World builder) - supplement per pinned-comments.md; BV had no pin/UP comment x2 spaced reads"}
assert AID and vd.get("state")==0, out
def main_read():
    j=s.get("https://api.bilibili.com/x/v2/reply/main",params={"oid":AID,"type":1,"mode":3,"ps":20,"pn":1},timeout=30).json()
    if j.get("code") in RISK: raise SystemExit(f"RISK {j}")
    d=j.get("data") or {}; top=((d.get("top") or {}).get("upper")) or {}
    mine=[{"rpid":r.get("rpid"),"text":((r.get("content") or {}).get("message") or "")} for r in (d.get("replies") or []) if r.get("mid")==MY]
    return {"code":j.get("code"),"top_rpid":top.get("rpid"),"top_text":((top.get("content") or {}).get("message") or ""),"mine":mine}
pre=main_read(); out["pre"]=pre
assert not pre["top_rpid"] and not pre["mine"], pre
j=s.post("https://api.bilibili.com/x/v2/reply/add",data={"oid":AID,"type":1,"message":NEW_TEXT,"plat":1,"csrf":CSRF},timeout=30).json()
out["post"]={"code":j.get("code"),"message":j.get("message"),"rpid":(j.get("data") or {}).get("rpid")}
if j.get("code") in RISK or j.get("code")!=0 or not out["post"]["rpid"]:
    print(json.dumps(out,ensure_ascii=False,indent=1)); (BASE/"owed_pin_merge_GzQzljc9tWQ_20261228_1234run.json").write_text(json.dumps(out,ensure_ascii=False,indent=1)); raise SystemExit("POST FAILED")
new=out["post"]["rpid"]; time.sleep(4)
j=s.post("https://api.bilibili.com/x/v2/reply/top",data={"oid":AID,"type":1,"rpid":new,"action":1,"csrf":CSRF},timeout=30).json()
out["pin"]={"code":j.get("code"),"message":j.get("message")}; time.sleep(4)
out["after_pin"]=main_read()
reads=[]
for n in range(2):
    time.sleep(20); reads.append(main_read())
out["verify_reads"]=reads
out["ok"]=all(r["top_rpid"]==new and r["top_text"]==NEW_TEXT for r in reads)
print(json.dumps(out,ensure_ascii=False,indent=1))
(BASE/"owed_pin_merge_GzQzljc9tWQ_20261228_1234run.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))
