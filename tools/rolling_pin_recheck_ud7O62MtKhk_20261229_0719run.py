import json, subprocess, time
from pathlib import Path
import requests
BASE=Path(__file__).resolve().parent
YID="ud7O62MtKhk"; BVID="BV1n3kpzpE8S"
out={"ts_cst":time.strftime("%Y-%m-%d %H:%M:%S",time.localtime(time.time()+8*3600)),"run":"0719 rolling pin recheck ud7O62MtKhk","bvid":BVID}
cookies=json.loads((BASE/"bili_cookies.json").read_text())
s=requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36","Referer":"https://member.bilibili.com/york/videoup?new","Origin":"https://member.bilibili.com"})
url=f"https://www.youtube.com/watch?v={YID}"
attempts=[("default",[]),("tv",["--extractor-args","youtube:player_client=tv"]),("mweb",["--extractor-args","youtube:player_client=mweb"]),("ios",["--extractor-args","youtube:player_client=ios"]),("android",["--extractor-args","youtube:player_client=android"])]
out["attempts"]=[]
for name,extra in attempts:
    try:
        r=subprocess.run([str(Path.home()/".local/bin/yt-dlp"),"--skip-download","--get-comments","--dump-json","--no-warnings"]+extra+[url],capture_output=True,text=True,timeout=300)
    except Exception as e:
        out["attempts"].append({"client":name,"rc":None,"err_tail":str(e)[-400:]}); continue
    out["attempts"].append({"client":name,"rc":r.returncode,"err_tail":r.stderr[-400:] if r.returncode else ""})
    if r.returncode==0 and r.stdout.strip():
        d=json.loads(r.stdout.strip().splitlines()[-1])
        cs=d.get("comments") or []
        desc=(d.get("description") or "")
        byid={c.get("id"):c for c in cs}
        def ctx(c):
            p=byid.get(c.get("parent")) if c.get("parent") not in (None,"root") else None
            return {"author":c.get("author"),"text":(c.get("text") or "")[:1500],
                    "parent_author":p.get("author") if p else None,
                    "parent_text":(p.get("text") or "")[:800] if p else None}
        kw=("mod","skin","curseforge","steam workshop","what mod","which mod")
        out["source"]={"client":name,"channel":d.get("channel"),"title":d.get("title"),"comment_count":d.get("comment_count"),"comments_fetched":len(cs),
          "pinned":[ctx(c) for c in cs if c.get("is_pinned")],
          "author_comments":[ctx(c) for c in cs if c.get("author_is_uploader")][:40],
          "mod_keyword_comments":[ctx(c) for c in cs if any(k in (c.get("text") or "").lower() for k in kw)][:40],
          "desc_full":desc[:8000],
          "desc_mod_lines":[ln.strip()[:300] for ln in desc.splitlines() if any(k in ln.lower() for k in ("mod","skin","curseforge","steam"))][:60],
          "chapters_count":len(d.get("chapters") or []),"chapters":(d.get("chapters") or [])[:60]}
        if len(cs)>0:
            break
        out.setdefault("empty_comment_clients",[]).append(name)
v=s.get("https://api.bilibili.com/x/web-interface/view",params={"bvid":BVID},timeout=30).json()
vd=v.get("data") or {}
rec={"view_code":v.get("code"),"aid":vd.get("aid"),"title":vd.get("title"),"state":vd.get("state"),"owner_mid":(vd.get("owner") or {}).get("mid"),"desc_head":(vd.get("desc") or "")[:300]}
if vd.get("aid"):
    reads=[]
    for n in range(2):
        j=s.get("https://api.bilibili.com/x/v2/reply/main",params={"oid":vd["aid"],"type":1,"mode":3,"ps":20,"pn":1},timeout=30).json()
        data=j.get("data") or {}
        top=(data.get("top") or {}).get("upper") or {}
        ups=[]
        for rep in (data.get("replies") or []):
            mem=rep.get("member") or {}
            if str(rep.get("mid") or mem.get("mid"))==str(rec["owner_mid"]):
                ups.append({"rpid":rep.get("rpid"),"text":((rep.get("content") or {}).get("message") or "")[:4000]})
        reads.append({"code":j.get("code"),"top_rpid":top.get("rpid"),"top_text":((top.get("content") or {}).get("message") or "")[:6000],"up_replies_page1":ups})
        if n==0: time.sleep(20)
    rec["pin_reads"]=reads
out[BVID]=rec
out["done_cst"]=time.strftime("%Y-%m-%d %H:%M:%S",time.localtime(time.time()+8*3600))
(BASE/"rolling_pin_recheck_ud7O62MtKhk_20261229_0719run.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))
print(json.dumps(out,ensure_ascii=False,indent=1))
