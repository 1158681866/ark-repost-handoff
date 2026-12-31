import json, subprocess, time
from pathlib import Path
BASE=Path(__file__).resolve().parent
out={"ts_cst":time.strftime("%Y-%m-%d %H:%M:%S",time.localtime(time.time()+8*3600)),"run":"0449 owed source pinned retry bd923LjGoBs (pre-publish, draft 4348872)"}
url="https://www.youtube.com/watch?v=bd923LjGoBs"
attempts=[("default",[]),("tv",["--extractor-args","youtube:player_client=tv"]),("mweb",["--extractor-args","youtube:player_client=mweb"]),("ios",["--extractor-args","youtube:player_client=ios"]),("android",["--extractor-args","youtube:player_client=android"])]
out["attempts"]=[]
for name,extra in attempts:
    r=subprocess.run([str(Path.home()/".local/bin/yt-dlp"),"--skip-download","--get-comments","--dump-json","--no-warnings"]+extra+[url],capture_output=True,text=True,timeout=300)
    out["attempts"].append({"client":name,"rc":r.returncode,"err_tail":r.stderr[-400:] if r.returncode else ""})
    if r.returncode==0 and r.stdout.strip():
        d=json.loads(r.stdout.strip().splitlines()[-1]); cs=d.get("comments") or []; desc=d.get("description") or ""
        out["source"]={"client":name,"channel":d.get("channel"),"comment_count":d.get("comment_count"),"comments_fetched":len(cs),
          "pinned":[{"author":c.get("author"),"text":(c.get("text") or "")[:4000]} for c in cs if c.get("is_pinned")],
          "author_comments":[{"text":(c.get("text") or "")[:1500]} for c in cs if c.get("author_is_uploader")][:20],
          "desc_mod_lines":[ln.strip()[:300] for ln in desc.splitlines() if any(k in ln.lower() for k in ("mod","skin","curseforge","steam"))][:60],
          "chapters_count":len(d.get("chapters") or [])}
        if len(cs)>0: break
        out.setdefault("empty_comment_clients",[]).append(name)
(BASE/"owed_pin_recheck_bd923LjGoBs_20261229_0449run.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))
print(json.dumps(out,ensure_ascii=False,indent=1))
