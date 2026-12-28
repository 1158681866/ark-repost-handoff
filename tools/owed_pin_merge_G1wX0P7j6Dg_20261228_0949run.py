import json, time
from pathlib import Path
import requests
BASE=Path(__file__).resolve().parent
cookies=json.loads((BASE/"bili_cookies.json").read_text()); CSRF=cookies["bili_jct"]
s=requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent":"Mozilla/5.0","Referer":"https://www.bilibili.com/video/BV14jUKziEd2"})
AID=117790350574546; MY=3037486
NEW_TEXT="章节跳转：\n00:00 药剂更新概览\n02:29 制作药剂\n05:47 获取配方"
RISK={-412,-509,-503,12015}
out={"ts_cst":time.strftime("%Y-%m-%d %H:%M:%S",time.localtime(time.time()+8*3600)),"bvid":"BV14jUKziEd2","aid":AID,"new_text":NEW_TEXT,
 "source_chapters":[[0,"Potion update overview"],[149,"Crafting potions"],[347,"Obtaining recipes"]],
 "note":"source had no chapters at publish (mods_note: chapters=null); yt-dlp now reports 3 chapters, pinned=server-owner loot-beacon note + GiveItem command already in desc, no mod/skin list, desc no mod lines"}
def main_read():
    j=s.get("https://api.bilibili.com/x/v2/reply/main",params={"oid":AID,"type":1,"mode":3,"ps":20,"pn":1},timeout=30).json()
    if j.get("code") in RISK: raise SystemExit(f"RISK {j}")
    d=j.get("data") or {}; top=((d.get("top") or {}).get("upper")) or {}
    mine=[{"rpid":r.get("rpid"),"text":((r.get("content") or {}).get("message") or "")} for r in (d.get("replies") or []) if r.get("mid")==MY]
    return {"code":j.get("code"),"top_rpid":top.get("rpid"),"top_text":((top.get("content") or {}).get("message") or ""),"mine":mine}
pre=main_read(); out["pre"]=pre
assert pre["top_rpid"] is None, pre
assert not any("章节跳转" in m["text"] for m in pre["mine"]), pre
j=s.post("https://api.bilibili.com/x/v2/reply/add",data={"oid":AID,"type":1,"message":NEW_TEXT,"plat":1,"csrf":CSRF},timeout=30).json()
out["post"]={"code":j.get("code"),"message":j.get("message"),"rpid":(j.get("data") or {}).get("rpid")}
if j.get("code") in RISK or j.get("code")!=0 or not out["post"]["rpid"]:
    print(json.dumps(out,ensure_ascii=False,indent=1)); (BASE/"owed_pin_merge_G1wX0P7j6Dg_20261228_0949run.json").write_text(json.dumps(out,ensure_ascii=False,indent=1)); raise SystemExit("POST FAILED")
new=out["post"]["rpid"]; time.sleep(4)
j=s.post("https://api.bilibili.com/x/v2/reply/top",data={"oid":AID,"type":1,"rpid":new,"action":1,"csrf":CSRF},timeout=30).json()
out["pin"]={"code":j.get("code"),"message":j.get("message")}; time.sleep(4)
mid=main_read(); out["after_pin"]=mid
reads=[]
for n in range(2):
    time.sleep(20); reads.append(main_read())
out["verify_reads"]=reads
out["ok"]=all(r["top_rpid"]==new and r["top_text"]==NEW_TEXT for r in reads)
print(json.dumps(out,ensure_ascii=False,indent=1))
(BASE/"owed_pin_merge_G1wX0P7j6Dg_20261228_0949run.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))
