import json, subprocess, time
from pathlib import Path
import requests
BASE=Path(__file__).resolve().parent
out={"ts_cst":time.strftime("%Y-%m-%d %H:%M:%S",time.localtime(time.time()+8*3600)),"run":"0504 idle owed-pin retry q124"}
r=subprocess.run([str(Path.home()/".local/bin/yt-dlp"),"--skip-download","--get-comments","--dump-json","--no-warnings","https://www.youtube.com/watch?v=QMHdSZlvTZA"],capture_output=True,text=True,timeout=300)
out["ytdlp_rc"]=r.returncode
if r.returncode==0 and r.stdout.strip():
    d=json.loads(r.stdout.strip().splitlines()[-1])
    cs=d.get("comments") or []
    desc=(d.get("description") or "").lower()
    slugs=["klinger-additional-skin-cosmetics-rustic","castle-craft","modern-concrete","arkitects-paradise","chinaes-structure-skin"]
    out["source"]={"channel":d.get("channel"),"comments_fetched":len(cs),
      "pinned":[{"author":c.get("author"),"text":(c.get("text") or "")[:3000]} for c in cs if c.get("is_pinned")],
      "author_comments":[{"text":(c.get("text") or "")[:800]} for c in cs if c.get("author_is_uploader")][:8],
      "desc_slugs_present":{s:(s in desc) for s in slugs}}
else:
    out["source_error"]=r.stderr[-800:]
cookies=json.loads((BASE/"bili_cookies.json").read_text())
s=requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent":"Mozilla/5.0","Referer":"https://www.bilibili.com/"})
bvid="BV12HUJzzEdH"
v=s.get("https://api.bilibili.com/x/web-interface/view",params={"bvid":bvid},timeout=30).json()
vd=v.get("data") or {}
rec={"view_code":v.get("code"),"aid":vd.get("aid"),"title":vd.get("title"),"state":vd.get("state")}
if vd.get("aid"):
    reads=[]
    for n in range(2):
        j=s.get("https://api.bilibili.com/x/v2/reply/main",params={"oid":vd["aid"],"type":1,"mode":3},timeout=30).json()
        top=((j.get("data") or {}).get("top") or {}).get("upper") or {}
        reads.append({"code":j.get("code"),"top_rpid":top.get("rpid"),"top_text":((top.get("content") or {}).get("message") or "")[:1000]})
        if n==0: time.sleep(20)
    rec["pin_reads"]=reads
out[bvid]=rec
print(json.dumps(out,ensure_ascii=False,indent=1))
(BASE/"owed_pin_recheck_q124_20261227_0504run.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))
