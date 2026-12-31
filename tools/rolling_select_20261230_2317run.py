import json, re, glob, os, datetime
from pathlib import Path
import requests
BASE=Path(__file__).resolve().parent
cookies=json.loads((BASE/"bili_cookies.json").read_text())
s=requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent":"Mozilla/5.0","Referer":"https://member.bilibili.com/"})
entries=[]
for pn in range(1,12):
    aj=s.get("https://member.bilibili.com/x/web/archives",params={"pn":pn,"ps":50,"status":"all"},timeout=30).json()
    es=(aj.get("data") or {}).get("arc_audits") or []
    if not es: break
    entries+=es
    print(pn,len(es),aj.get("code"))
print("total",len(entries))
if entries:
    print("keys",sorted((entries[0].get("Archive") or {}).keys()))
state=json.loads(Path.home().joinpath("workspace/goals/ark-build-tutorial-repost-backlog/hidden_files/pin_rolling_recheck.json").read_text())
owed={}
for f in glob.glob(str(BASE/"owed_pin_recheck_*run.json")):
    m=re.match(r".*owed_pin_recheck_(.+)_(\d{8})_(\d{4})run\.json$",f)
    if not m: continue
    yid=m.group(1)
    # filename time is CST run label
    dt=datetime.datetime.strptime(m.group(2)+m.group(3),"%Y%m%d%H%M").replace(tzinfo=datetime.timezone(datetime.timedelta(hours=8)))
    if yid not in owed or dt>owed[yid]: owed[yid]=dt
skip={"BV1V4C9ziEnb","BV1jZUjzEE5g"}
cutoff=datetime.datetime(2026,12,3,tzinfo=datetime.timezone(datetime.timedelta(hours=8)))
cands=[]
for e in entries:
    a=e.get("Archive") or {}
    if a.get("state")!=0 or a.get("bvid") in skip: continue
    pub=a.get("pubtime") or a.get("ptime") or a.get("ctime") or 0
    # fields may be seconds
    pubdt=datetime.datetime.fromtimestamp(pub,datetime.timezone(datetime.timedelta(hours=8))) if pub else None
    if not pubdt or pubdt<cutoff: continue
    desc=a.get("desc") or ""
    m=re.search(r"(?:youtu\.be/|watch\?v=)([A-Za-z0-9_-]{11})",desc)
    yid=m.group(1) if m else None
    last=pubdt
    if yid and yid in owed and owed[yid]>last: last=owed[yid]
    st=(state.get("last_recheck") or {}).get(a.get("bvid"))
    if st:
        sdt=datetime.datetime.fromisoformat(st)
        if sdt>last: last=sdt
    cands.append({"bvid":a.get("bvid"),"aid":a.get("aid"),"title":a.get("title"),"pub":pubdt.isoformat(),"yid":yid,"owed":owed[yid].isoformat() if yid in owed else None,"last":last.isoformat()})
cands.sort(key=lambda x:x["last"])
out={"total_archives":len(entries),"candidates":len(cands),"oldest15":cands[:15]}
(BASE/"rolling_select_20261230_2317run.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))
print(json.dumps(out,ensure_ascii=False,indent=1))
