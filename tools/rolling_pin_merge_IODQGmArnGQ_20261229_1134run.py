import json, time
from pathlib import Path
import requests
BASE=Path(__file__).resolve().parent
cookies=json.loads((BASE/"bili_cookies.json").read_text()); CSRF=cookies["bili_jct"]
s=requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent":"Mozilla/5.0","Referer":"https://www.bilibili.com/video/BV1f3kpzHED4"})
BVID="BV1f3kpzHED4"; MY=3037486; OLD_RPID=326901400048
OLD_TEXT='章节跳转：\n00:00 介绍与概览\n01:04 铺设地基\n02:17 大门与入口\n03:43 工坊平台\n06:22 工坊屋顶\n07:53 主建筑墙体\n10:13 主建筑屋顶\n13:01 室内地板\n14:03 温室建造\n16:22 建造侧边结构\n18:30 上层施工\n21:27 上层墙体与房间\n24:31 最后细节\n26:00 参观与总结'
NEW_TEXT=OLD_TEXT+"\n\n原视频使用的模组/皮肤清单（来自原作者）：\nCastle Craft Decor（床，作者在评论回复中补充）\nVariant Cycle Tool（建筑变体工具，作者在评论回复中补充）"
RISK={-412,-509,-503,12015}
v=s.get("https://api.bilibili.com/x/web-interface/view",params={"bvid":BVID},timeout=30).json()
vd=v.get("data") or {}; AID=vd.get("aid")
out={"ts_cst":time.strftime("%Y-%m-%d %H:%M:%S",time.localtime(time.time()+8*3600)),"bvid":BVID,"aid":AID,
 "view_code":v.get("code"),"title":vd.get("title"),"state":vd.get("state"),"new_text":NEW_TEXT,"old_rpid":OLD_RPID,
 "note":"rolling recheck 2026-12-29 1134: source 19 comments, pinned=structures list only, desc mentions Lost Colony structure skins (official DLC, not a mod list), chapters 14 match existing pin; author replies: bed 'From Castle Craft Decor'/'Not a skin, it is from Castle Craft Decor Mod', variant tool gun modname='Variant Cycle Tool' - extra mods not in pin, merge per pinned-comments.md"}
assert AID and vd.get("state")==0, out
def main_read():
    j=s.get("https://api.bilibili.com/x/v2/reply/main",params={"oid":AID,"type":1,"mode":3,"ps":20,"pn":1},timeout=30).json()
    if j.get("code") in RISK: raise SystemExit(f"RISK {j}")
    d=j.get("data") or {}; top=((d.get("top") or {}).get("upper")) or {}
    mine=[{"rpid":r.get("rpid"),"text":((r.get("content") or {}).get("message") or "")} for r in (d.get("replies") or []) if r.get("mid")==MY]
    return {"code":j.get("code"),"top_rpid":top.get("rpid"),"top_text":((top.get("content") or {}).get("message") or ""),"mine":mine}
pre=main_read(); out["pre"]=pre
assert pre["top_rpid"]==OLD_RPID and pre["top_text"]==OLD_TEXT, pre
assert not any("Castle Craft" in m["text"] for m in pre["mine"]), pre
j=s.post("https://api.bilibili.com/x/v2/reply/add",data={"oid":AID,"type":1,"message":NEW_TEXT,"plat":1,"csrf":CSRF},timeout=30).json()
out["post"]={"code":j.get("code"),"message":j.get("message"),"rpid":(j.get("data") or {}).get("rpid")}
if j.get("code") in RISK or j.get("code")!=0 or not out["post"]["rpid"]:
    print(json.dumps(out,ensure_ascii=False,indent=1)); (BASE/"rolling_pin_merge_IODQGmArnGQ_20261229_1134run.json").write_text(json.dumps(out,ensure_ascii=False,indent=1)); raise SystemExit("POST FAILED")
new=out["post"]["rpid"]; time.sleep(4)
j=s.post("https://api.bilibili.com/x/v2/reply/top",data={"oid":AID,"type":1,"rpid":new,"action":1,"csrf":CSRF},timeout=30).json()
out["pin"]={"code":j.get("code"),"message":j.get("message")}; time.sleep(4)
out["after_pin"]=main_read()
assert out["after_pin"]["top_rpid"]==new, out["after_pin"]
j=s.post("https://api.bilibili.com/x/v2/reply/del",data={"oid":AID,"type":1,"rpid":OLD_RPID,"csrf":CSRF},timeout=30).json()
out["delete_old"]={"code":j.get("code"),"message":j.get("message")}
reads=[]
for n in range(2):
    time.sleep(20); reads.append(main_read())
out["verify_reads"]=reads
out["ok"]=all(r["top_rpid"]==new and r["top_text"]==NEW_TEXT and all(m["rpid"]!=OLD_RPID for m in r["mine"]) for r in reads)
print(json.dumps(out,ensure_ascii=False,indent=1))
(BASE/"rolling_pin_merge_IODQGmArnGQ_20261229_1134run.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))
