import json, time
from pathlib import Path
import requests
BASE=Path(__file__).resolve().parent
cookies=json.loads((BASE/"bili_cookies.json").read_text()); CSRF=cookies["bili_jct"]
s=requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent":"Mozilla/5.0","Referer":"https://www.bilibili.com/video/BV1T5UPzFEVX"})
AID=117787397726106; MY=3037486
NEW_TEXT="章节跳转：\n00:00 更正与更新\n01:34 炼金装备收益\n02:33 元素矿脉机制\n03:59 波次战斗策略\n05:01 战利品与奖励\n06:08 防御方法\n07:44 双桅帆船战斗技巧"
RISK={-412,-509,-503,12015}
out={"ts_cst":time.strftime("%Y-%m-%d %H:%M:%S",time.localtime(time.time()+8*3600)),"bvid":"BV1T5UPzFEVX","aid":AID,"new_text":NEW_TEXT,
 "source_chapters":[[0,"Correction and update"],[94,"Alchemy gear benefits"],[153,"Element vein mechanics"],[239,"Wave combat strategies"],[301,"Loot and rewards"],[368,"Defense methods"],[464,"Brigantine combat tips"]],
 "note":"source had no chapters at publish (info.json chapters=null, desc no timestamps); yt-dlp now reports 7 chapters, no pinned/author mod-skin list, desc no mod lines"}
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
    print(json.dumps(out,ensure_ascii=False,indent=1)); (BASE/"owed_pin_merge_516TG5DvarM_20261228_0749run.json").write_text(json.dumps(out,ensure_ascii=False,indent=1)); raise SystemExit("POST FAILED")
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
(BASE/"owed_pin_merge_516TG5DvarM_20261228_0749run.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))
