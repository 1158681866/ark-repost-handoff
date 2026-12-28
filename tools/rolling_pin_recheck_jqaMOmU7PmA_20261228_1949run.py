import json, subprocess, time
from pathlib import Path
import requests
BASE=Path(__file__).resolve().parent
out={"ts_cst":time.strftime("%Y-%m-%d %H:%M:%S",time.localtime(time.time()+8*3600)),"run":"1949 rolling pin recheck jqaMOmU7PmA"}
cookies=json.loads((BASE/"bili_cookies.json").read_text())
s=requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36","Referer":"https://member.bilibili.com/york/videoup?new","Origin":"https://member.bilibili.com"})
# FAST PATH: draft box + recent archives non-public states
r=s.get("https://member.bilibili.com/x/vupre/web/draft/list",timeout=30)
dj=r.json(); drafts=dj.get("data") or []
out["fastpath"]={"draft_code":dj.get("code"),"draft_count":len(drafts) if isinstance(drafts,list) else drafts}
r=s.get("https://member.bilibili.com/x/web/archives",params={"pn":1,"ps":50,"status":"all"},timeout=30)
aj=r.json(); entries=(aj.get("data") or {}).get("arc_audits") or []
nonpub=[]
for e in entries:
    a=e.get("Archive") or {}
    if a.get("state")!=0:
        nonpub.append({"bvid":a.get("bvid"),"state":a.get("state"),"title":a.get("title")})
out["fastpath"].update({"archives_code":aj.get("code"),"archives_page1":len(entries),"nonpublic_page1":nonpub,
 "latest":[((e.get("Archive") or {}).get("bvid"),(e.get("Archive") or {}).get("state"),(e.get("Archive") or {}).get("title")) for e in entries[:3]]})
print(json.dumps(out["fastpath"],ensure_ascii=False),flush=True)
# OWED jqaMOmU7PmA source pinned recheck
url="https://www.youtube.com/watch?v=jqaMOmU7PmA"
attempts=[("default",[]),
 ("tv",["--extractor-args","youtube:player_client=tv"]),
 ("mweb",["--extractor-args","youtube:player_client=mweb"]),
 ("ios",["--extractor-args","youtube:player_client=ios"]),
 ("android",["--extractor-args","youtube:player_client=android"])]
out["attempts"]=[]
for name,extra in attempts:
    r=subprocess.run([str(Path.home()/".local/bin/yt-dlp"),"--skip-download","--get-comments","--dump-json","--no-warnings"]+extra+[url],capture_output=True,text=True,timeout=300)
    out["attempts"].append({"client":name,"rc":r.returncode,"err_tail":r.stderr[-400:] if r.returncode else ""})
    if r.returncode==0 and r.stdout.strip():
        d=json.loads(r.stdout.strip().splitlines()[-1])
        cs=d.get("comments") or []
        desc=(d.get("description") or "")
        out["source"]={"client":name,"channel":d.get("channel"),"comment_count":d.get("comment_count"),"comments_fetched":len(cs),
          "pinned":[{"author":c.get("author"),"text":(c.get("text") or "")[:4000]} for c in cs if c.get("is_pinned")],
          "author_comments":[{"text":(c.get("text") or "")[:1500]} for c in cs if c.get("author_is_uploader")][:20],
          "desc_full":desc[:8000],"desc_curseforge_urls":[w.strip() for w in desc.split() if "curseforge" in w.lower()],
          "desc_mod_lines":[ln.strip()[:300] for ln in desc.splitlines() if any(k in ln.lower() for k in ("mod","skin","curseforge","steam"))][:60],
          "chapters_count":len(d.get("chapters") or []),"chapters":(d.get("chapters") or [])[:40]}
        if len(cs)>0:
            break
        out.setdefault("empty_comment_clients",[]).append(name)
bvid="BV1jEkpzmER1"
out["matched_archive"]={"bvid":bvid,"source":"work/jqaMOmU7PmA/checkpoint.json"}
v=s.get("https://api.bilibili.com/x/web-interface/view",params={"bvid":bvid},timeout=30).json()
vd=v.get("data") or {}
rec={"view_code":v.get("code"),"aid":vd.get("aid"),"title":vd.get("title"),"state":vd.get("state"),"desc_head":(vd.get("desc") or "")[:300]}
if vd.get("aid"):
    reads=[]
    for n in range(2):
        j=s.get("https://api.bilibili.com/x/v2/reply/main",params={"oid":vd["aid"],"type":1,"mode":3},timeout=30).json()
        data=j.get("data") or {}
        top=(data.get("top") or {}).get("upper") or {}
        ups=[]
        for rep in (data.get("replies") or []):
            mem=rep.get("member") or {}
            if str(mem.get("mid"))==str((vd.get("owner") or {}).get("mid")):
                ups.append({"rpid":rep.get("rpid"),"text":((rep.get("content") or {}).get("message") or "")[:4000]})
        reads.append({"code":j.get("code"),"top_rpid":top.get("rpid"),"top_text":((top.get("content") or {}).get("message") or "")[:4000],"up_replies_page1":ups})
        if n==0: time.sleep(20)
    rec["pin_reads"]=reads
out[bvid]=rec
(BASE/"rolling_pin_recheck_jqaMOmU7PmA_20261228_1949run.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))
print(json.dumps(out,ensure_ascii=False,indent=1))
