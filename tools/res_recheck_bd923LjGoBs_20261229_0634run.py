import json, subprocess, time
from pathlib import Path
BASE=Path(__file__).resolve().parent
out={"ts_cst":time.strftime("%Y-%m-%d %H:%M:%S",time.localtime(time.time()+8*3600)),"yt_id":"bd923LjGoBs"}
for client in ["default","tv","mweb"]:
    args=[str(Path.home()/".local/bin/yt-dlp"),"--no-warnings","-J","--skip-download"]
    if client!="default": args+=["--extractor-args",f"youtube:player_client={client}"]
    args.append("https://www.youtube.com/watch?v=bd923LjGoBs")
    try:
        p=subprocess.run(args,capture_output=True,text=True,timeout=120)
        if p.returncode==0 and p.stdout.strip():
            d=json.loads(p.stdout)
            fmts=[{"id":f.get("format_id"),"h":f.get("height"),"fps":f.get("fps"),"vcodec":f.get("vcodec")} for f in d.get("formats",[]) if f.get("height")]
            out["client"]=client; out["max_height"]=max([f["h"] for f in fmts],default=None)
            out["heights"]=sorted(set(f["h"] for f in fmts))
            out["top"]=[f for f in fmts if f["h"]==out["max_height"]]
            break
        out.setdefault("errors",[]).append({"client":client,"rc":p.returncode,"err":p.stderr[-300:]})
    except Exception as e:
        out.setdefault("errors",[]).append({"client":client,"err":str(e)[:300]})
(BASE/"res_recheck_bd923LjGoBs_20261229_0634run.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))
print(json.dumps(out,ensure_ascii=False,indent=1))
