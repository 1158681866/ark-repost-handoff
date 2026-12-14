#!/usr/bin/env python3
"""Finish o45 UE5.8到底修没修好ARK: BEY 资讯/更新 proven category, flip directly
(LO 2026-12-13). Private BV1qPC1zJEr9 -50, NO collection, no mods, 6 chapters.
Attach bilingual SRT clamped at -50 -> spaced verify (view+player) -> flip
public mirrored edit -> verify -> delete draft + local copies. NEVER re-submits."""
import json, re, sys, time
from pathlib import Path
import requests
BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work"
VID = "a45Ryt2N3sk"; DID = int((WORK/VID/"draft_id.txt").read_text().strip())
SEASON = 0; SRT = WORK/VID/"full_bilingual_bili.srt"; DURATION = 747
OUT = BASE/"finish_o45_run.json"; TITLE = "方舟生存飞升 UE5.8到底修没修好ARK"
YT = f"https://youtu.be/{VID}"; AID = 117777717332567; BVID = "BV1qPC1zJEr9"; CID = 44413945666
cookies = json.loads((BASE/"bili_cookies.json").read_text()); CSRF = cookies["bili_jct"]
UA = {"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer":"https://member.bilibili.com/york/videoup?new","Origin":"https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)
rec = {"label":"o45 UE5.8到底修没修好ARK (FINISH incl. flip, proven 资讯/更新, no collection)","draft_id":DID,
       "video_id":VID,"season_id":SEASON,"aid":AID,"bvid":BVID,"cid":CID,"steps":[]}
def log(name,**kw):
    e={"step":name,"ts":time.strftime("%Y-%m-%d %H:%M:%S",time.localtime())}; e.update(kw)
    rec["steps"].append(e); OUT.write_text(json.dumps(rec,ensure_ascii=False,indent=1))
    print(json.dumps(e,ensure_ascii=False),flush=True)
def fail(code,msg):
    rec["ok"]=False; rec["error"]=msg; OUT.write_text(json.dumps(rec,ensure_ascii=False,indent=1))
    print(json.dumps({"ok":False,"error":msg},ensure_ascii=False),flush=True); sys.exit(code)
def risk(resp):
    if resp.status_code==429: return "HTTP 429"
    try: j=resp.json()
    except Exception: return None
    if j.get("code") in (-412,-509): return f"code {j.get('code')}"
    msg=str(j.get("message") or "")
    for kw in ("验证码","风控","风险","频繁"):
        if kw in msg: return f"risk keyword: {msg}"
    return None
def find_archive():
    for _ in range(4):
        r=s.get("https://member.bilibili.com/x/web/archives",params={"pn":1,"ps":50,"status":"all"},timeout=30)
        if risk(r): fail(3,f"RISK archives: {risk(r)}")
        for e in (r.json().get("data") or {}).get("arc_audits") or []:
            a=e.get("Archive") or {}
            if a.get("aid")==AID: return a,e
        time.sleep(4)
    return None,None
def season_of():
    r=s.get("https://member.bilibili.com/x2/creative/web/season/aid",params={"id":AID},timeout=30)
    d=r.json().get("data") or {}
    return d.get("id") if isinstance(d,dict) else None
def player_lans():
    try:
        j=s.get("https://api.bilibili.com/x/player/v2",params={"aid":AID,"cid":CID},timeout=30).json()
        return [x.get("lan") for x in (((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or [])]
    except Exception: return []
def view_subs():
    try:
        j=s.get("https://api.bilibili.com/x/web-interface/view",params={"bvid":BVID},timeout=30).json()
        subs=(((j.get("data") or {}).get("subtitle") or {}).get("list")) or []
        return [(x.get("lan"),x.get("type")) for x in subs], j
    except Exception: return [], {}
def zh_present():
    vs,_=view_subs(); pl=player_lans()
    return (any(l=="zh" and t==0 for l,t in vs) or any(str(x).startswith("zh") and x!="ai-zh" for x in pl)), pl, vs
def parse_srt(clamp=None):
    body=[]
    for b in re.split(r"\n\s*\n",SRT.read_text(encoding="utf-8-sig").strip()):
        lines=[l for l in b.strip().splitlines() if l.strip()]
        if len(lines)<2: continue
        m=re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)",lines[1])
        if not m: continue
        g=[int(x) for x in m.groups()]
        body.append({"from":round(g[0]*3600+g[1]*60+g[2]+g[3]/1000,3),
                     "to":round(g[4]*3600+g[5]*60+g[6]+g[7]/1000,3),
                     "location":2,"content":"\n".join(lines[2:]).strip() or " "})
    if clamp and body and body[-1]["to"]>clamp: body[-1]["to"]=round(clamp,3)
    return {"font_size":0.4,"font_color":"#FFFFFF","background_alpha":0.5,
            "background_color":"#000000","Stroke":"none","body":body}
def attach(clamp=None):
    p=parse_srt(clamp)
    form={"lan":"zh","submit":"true","csrf":CSRF,"sign":"false","bvid":BVID,"type":"1",
          "oid":str(CID),"data":json.dumps(p,ensure_ascii=False)}
    h={"Origin":"https://account.bilibili.com",
       "Referer":f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={BVID}&cid={CID}"}
    r=s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save",data=form,headers=h,timeout=90)
    if risk(r): fail(3,f"RISK subtitle save: {risk(r)}")
    return len(p["body"]),r.json().get("code"),r.text[:200]

# 1. live state
a,entry=find_archive()
if not a: fail(6,"archive not found")
log("archive_state",state=a.get("state"),state_desc=a.get("state_desc"),
    is_only_self=a.get("is_only_self"),bvid=a.get("bvid"),title=a.get("title"),
    tid=a.get("tid"),desc_link_count=(a.get("desc") or "").count(YT),season=season_of())
if a.get("bvid")!=BVID or a.get("title")!=TITLE: fail(7,"STUCK identity mismatch")
if a.get("is_only_self")!=1: fail(6,f"already public? is_only_self={a.get('is_only_self')}")
if a.get("state") not in (-50,0): fail(7,f"STUCK state {a.get('state')} not attachable/flippable")
if (a.get("desc") or "").count(YT)!=1: fail(7,"STUCK desc link count != 1")
if season_of() not in (None,0): fail(7,f"STUCK season {season_of()} expected none")

# 2. subtitle confirm (spaced, flicker-aware); re-attach clamped only if genuinely absent
listed=False
for i in range(6):
    ok,pl,vs=zh_present(); log("subtitle_read_preflip",n=i+1,player=pl,view=vs)
    if ok: listed=True; break
    if i<5: time.sleep(30)
if not listed:
    cues,code,body=attach(clamp=DURATION-0.05)
    log("subtitle_reattach_clamped",cues=cues,code=code,body=body)
    if code!=0: fail(7,f"STUCK re-attach code={code}")
    for i in range(10):
        ok,pl,vs=zh_present(); log("subtitle_read_retry",n=i+1,player=pl,view=vs)
        if ok: listed=True; break
        time.sleep(30)
rec["subtitle_listed_preflip"]=listed
if not listed: fail(7,"STUCK zh track never listed pre-flip")

# 3. flip public mirrored
r=s.get("https://member.bilibili.com/x/vupre/web/archive/view",params={"aid":AID},timeout=30)
if risk(r): fail(3,f"RISK archive/view: {risk(r)}")
view=r.json().get("data") or {}; vids=view.get("videos") or []
if not vids: fail(6,"archive/view no videos")
v0=vids[0]
if v0.get("cid")!=CID: fail(6,f"cid mismatch {v0.get('cid')}")
payload={"aid":AID,"bvid":BVID,"title":a.get("title"),"tid":a.get("tid"),"desc":a.get("desc"),
         "tag":a.get("tag"),"cover":a.get("cover"),"copyright":a.get("copyright"),
         "no_reprint":a.get("no_reprint"),"source":a.get("source"),"is_only_self":0,
         "season_id":SEASON,"subtitle":{"open":0},
         "videos":[{"title":a.get("title"),"desc":"","filename":v0.get("filename"),"cid":v0.get("cid")}]}
edit_code=None
for attempt in (1,2):
    r=s.post("https://member.bilibili.com/x/vu/web/edit",
             params={"t":int(time.time()*1000),"csrf":CSRF},json=payload,timeout=60)
    if risk(r): fail(3,f"RISK flip edit: {risk(r)}")
    edit_code=r.json().get("code")
    log("flip_edit",code=edit_code,message=r.json().get("message"),body=r.text[:200])
    if edit_code==21070 and attempt==1: time.sleep(70); continue
    break
if edit_code!=0: fail(6,f"flip edit failed code={edit_code}")
time.sleep(6)
a,_=find_archive()
if not a: fail(6,"archive not found post-flip")
rec["public_state"]=a.get("state"); rec["public_is_only_self"]=a.get("is_only_self")
rec["season_final"]=season_of(); rec["desc_link_count_final"]=(a.get("desc") or "").count(YT)
rv=s.get("https://api.bilibili.com/x/web-interface/view",params={"bvid":BVID},timeout=30)
sv=rv.json().get("data") or {}; pd=sv.get("pubdate")
rec["pubdate_cst"]=time.strftime("%Y-%m-%d %H:%M:%S",time.gmtime(pd+8*3600)) if pd else None
rec["public_visible"]=(rv.json().get("code")==0 and sv.get("title")==TITLE and bool(pd))
rec["public_visible_via"]="session_view"
if a.get("is_only_self")!=0 or not rec["public_visible"]:
    fail(6,f"FLIP VERIFY FAIL is_only_self={a.get('is_only_self')} visible={rec['public_visible']}")
if rec["season_final"] not in (None,0): fail(7,f"STUCK season after flip {rec['season_final']}")
if rec["desc_link_count_final"]!=1: fail(7,"STUCK desc link count after flip")
rec["flipped_public"]=True
log("flip_verified_notify_now",bvid=BVID,title=TITLE,pubdate_cst=rec["pubdate_cst"],season=rec["season_final"])
print("FLIP_VERIFIED "+json.dumps({"bvid":BVID,"title":TITLE,"pubdate_cst":rec["pubdate_cst"]},ensure_ascii=False),flush=True)

# 4. post-flip subtitle re-read (separate follow-up)
listed_post=False
for i in range(6):
    ok,pl,vs=zh_present(); log("subtitle_read_public",n=i+1,player=pl,view=vs)
    if ok: listed_post=True; break
    time.sleep(30)
rec["subtitle_listed_public"]=listed_post
if not listed_post: log("subtitle_stuck_postflip",note="recheck in midday sweep")

# 5. mods/chapters: no mod/skin list; chapters EXIST -> chapter-jump pinned comment (LO 2026-12-13)
CHAPTER_TEXT = """章节跳转：
00:00 引言与总结
01:37 视觉对比
02:28 游戏对比（含PC数据）
05:19 赞助商
06:04 更多游戏对比
06:40 真实问题与是否算改进？"""
def reply_main():
    r=s.get("https://api.bilibili.com/x/v2/reply/main",params={"oid":AID,"type":1,"mode":3,"ps":20,"pn":1},timeout=30)
    if risk(r): fail(3,f"RISK reply/main: {risk(r)}")
    return r.json()
j=reply_main(); d=j.get("data") or {}
top=((d.get("top") or {}).get("upper")) or None
top_msg=((top or {}).get("content") or {}).get("message") or ""
mine=[rp for rp in (d.get("replies") or []) if rp.get("mid")==3037486 and "章节跳转" in ((rp.get("content") or {}).get("message") or "")]
if top and "章节跳转" in top_msg:
    rec["chapter_pin"]={"action":"already_pinned","rpid":top.get("rpid"),"pin_verified":True}
elif mine:
    rpid=mine[0]["rpid"]
    pr=s.post("https://api.bilibili.com/x/v2/reply/top",data={"oid":AID,"type":1,"rpid":rpid,"action":1,"csrf":CSRF},timeout=30)
    if risk(pr): fail(3,f"RISK reply/top: {risk(pr)}")
    time.sleep(3)
    tu=(((reply_main().get("data") or {}).get("top") or {}).get("upper")) or {}
    rec["chapter_pin"]={"action":"pinned_existing","rpid":rpid,"pin_code":pr.json().get("code"),"pin_verified":tu.get("rpid")==rpid}
else:
    rr=s.post("https://api.bilibili.com/x/v2/reply/add",data={"oid":AID,"type":1,"message":CHAPTER_TEXT,"plat":1,"csrf":CSRF},timeout=30)
    if risk(rr): fail(3,f"RISK reply/add: {risk(rr)}")
    rj=rr.json()
    if rj.get("code")!=0: fail(7,f"STUCK chapter comment post code={rj.get('code')} {rj.get('message')}")
    rpid=(rj.get("data") or {}).get("rpid"); time.sleep(3)
    pr=s.post("https://api.bilibili.com/x/v2/reply/top",data={"oid":AID,"type":1,"rpid":rpid,"action":1,"csrf":CSRF},timeout=30)
    if risk(pr): fail(3,f"RISK reply/top: {risk(pr)}")
    time.sleep(3)
    tu=(((reply_main().get("data") or {}).get("top") or {}).get("upper")) or {}
    rec["chapter_pin"]={"action":"posted_and_pinned","rpid":rpid,"pin_code":pr.json().get("code"),"pin_verified":tu.get("rpid")==rpid}
rec["mods_check"]="no mod/skin list (mods_note.txt); chapter-jump pinned comment: "+json.dumps(rec["chapter_pin"],ensure_ascii=False)
log("mods_chapters_check",result=rec["mods_check"])

# 6. delete draft
r=s.post("https://member.bilibili.com/x/vupre/web/draft/delete",data={"id":DID,"csrf":CSRF},timeout=30)
rec["draft_delete_code"]=r.json().get("code"); time.sleep(2)
r=s.get("https://member.bilibili.com/x/vupre/web/draft/list",timeout=30)
ids={x["id"] for x in (r.json().get("data") or [])}
rec["draft_gone"]=DID not in ids; rec["box_count"]=len(ids)

# 7. delete local video copies
deleted=[]
for name in ("video_src.mp4","video_bilibili.mp4"):
    fp=WORK/VID/name
    if fp.exists(): fp.unlink(); deleted.append(name)
rec["local_video_deleted"]=deleted
rec["ok"]=bool(rec.get("flipped_public") and rec["season_final"] in (None,0) and rec["draft_gone"]
               and rec["desc_link_count_final"]==1 and listed_post and rec.get("chapter_pin",{}).get("pin_verified"))
OUT.write_text(json.dumps(rec,ensure_ascii=False,indent=1))
print(json.dumps({"ok":rec["ok"],"bvid":BVID,"pubdate_cst":rec["pubdate_cst"],
                  "subtitle_listed_public":listed_post,"draft_gone":rec["draft_gone"],
                  "deleted":deleted},ensure_ascii=False),flush=True)
sys.exit(0 if rec["ok"] else 6)
