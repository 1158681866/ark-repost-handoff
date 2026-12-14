#!/usr/bin/env python3
"""o43 first-of-category: attach subtitle at -50, verify gates, DO NOT flip (LO review)."""
import json, re, time
from pathlib import Path
import requests
BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work"
VID = "0ZUCCx-rFiU"; AID = 117776324755848; BVID = "BV1UCyTzwEso"; CID = 44405622887
SRT = WORK / VID / "full_bilingual_bili.srt"; DURATION = 747
cookies = json.loads((BASE / "bili_cookies.json").read_text()); CSRF = cookies["bili_jct"]
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36",
                  "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"})
rec = {"label": "o43 attach-only private-for-review", "bvid": BVID, "aid": AID, "steps": []}
def log(**kw): rec["steps"].append(kw); print(json.dumps(kw, ensure_ascii=False), flush=True)
# archive state
r = s.get("https://member.bilibili.com/x/web/archives", params={"pn":1,"ps":50,"status":"all"}, timeout=30)
arc = None
for e in (r.json().get("data") or {}).get("arc_audits") or []:
    a = e.get("Archive") or {}
    if a.get("bvid") == BVID: arc = a
log(step="archive", state=arc.get("state"), only_self=arc.get("is_only_self"), title=arc.get("title"))
assert arc.get("state") == -50 and arc.get("is_only_self") == 1, "not private -50, stop"
r = s.get("https://member.bilibili.com/x2/creative/web/season/aid", params={"id": AID}, timeout=30)
log(step="season", body=r.text[:300])
def parse(clamp=None):
    blocks = re.split(r"\n\s*\n", SRT.read_text(encoding="utf-8-sig").strip()); body=[]
    for b in blocks:
        lines=[l for l in b.strip().splitlines() if l.strip()]
        if len(lines)<2: continue
        m=re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", lines[1])
        if not m: continue
        g=[int(x) for x in m.groups()]
        body.append({"from":round(g[0]*3600+g[1]*60+g[2]+g[3]/1000,3),
                     "to":round(g[4]*3600+g[5]*60+g[6]+g[7]/1000,3),
                     "location":2,"content":"\n".join(lines[2:]).strip() or " "})
    if clamp and body and body[-1]["to"]>clamp: body[-1]["to"]=round(clamp,3)
    return {"font_size":0.4,"font_color":"#FFFFFF","background_alpha":0.5,"background_color":"#000000","Stroke":"none","body":body}
def attach(clamp=None):
    p=parse(clamp)
    form={"lan":"zh","submit":"true","csrf":CSRF,"sign":"false","bvid":BVID,"type":"1","oid":str(CID),
          "data":json.dumps(p,ensure_ascii=False)}
    h={"Origin":"https://account.bilibili.com","Referer":f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={BVID}&cid={CID}"}
    rr=s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save",data=form,headers=h,timeout=90)
    return len(p["body"]), rr.json().get("code"), rr.text[:200]
def view_zh():
    j=s.get("https://api.bilibili.com/x/web-interface/view",params={"bvid":BVID},timeout=30).json()
    subs=(((j.get("data") or {}).get("subtitle") or {}).get("list")) or []
    return [(x.get("lan"),x.get("type")) for x in subs]
def player_lans():
    j=s.get("https://api.bilibili.com/x/player/v2",params={"aid":AID,"cid":CID},timeout=30).json()
    return [x.get("lan") for x in ((((j.get("data") or {}).get("subtitle") or {}).get("subtitles")) or [])]
cues,code,body=attach()
log(step="subtitle_save",cues=cues,code=code,body=body)
if code==79014:
    cues,code,body=attach(clamp=DURATION-0.05); log(step="subtitle_save_clamped",cues=cues,code=code,body=body)
rec["subtitle_save_code"]=code; rec["cues"]=cues
listed=False
for i in range(8):
    if i: time.sleep(31)
    lans=player_lans(); vz=view_zh()
    log(step="subtitle_read",n=i+1,player=lans,view=vz)
    if "zh" in lans or any(l=="zh" and t==0 for l,t in vz): listed=True; break
rec["subtitle_listed"]=listed; rec["flipped"]=False; rec["ok"]=bool(code==0 and listed)
(BASE/"attach_o43_run.json").write_text(json.dumps(rec,ensure_ascii=False,indent=1))
print(json.dumps({"ok":rec["ok"],"listed":listed,"flipped":False},ensure_ascii=False))
