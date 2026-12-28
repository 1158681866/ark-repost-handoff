#!/usr/bin/env python3
import json, time, re
from pathlib import Path
from collections import Counter
import requests
BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

all_arch = []
for pn in range(1, 15):
    r = s.get("https://member.bilibili.com/x/web/archives", params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
    j = r.json(); assert j.get("code") == 0, j
    audits = (j.get("data") or {}).get("arc_audits") or []
    all_arch += audits
    if len(audits) < 50: break
    time.sleep(1.5)
print("total", len(all_arch))
arch = { (e.get("Archive") or {}).get("bvid"): e for e in all_arch }

TARGET="BV1EVCQzqE3s"
SIBS=["BV1UCyTzwEso","BV1ZiUKzQECQ","BV1XrCUzDEph","BV1XrCUzDEpg","BV182CUz7EeY","BV18yCUzUEfG","BV1EVCQzqE3s"]
# neighbors by ptime around target
t = arch[TARGET]["Archive"]
print("target ptime", t.get("ptime"), "ctime", t.get("ctime"))
sorted_arch = sorted(all_arch, key=lambda e:(e["Archive"].get("ptime") or 0))
idx=[i for i,e in enumerate(sorted_arch) if e["Archive"].get("bvid")==TARGET][0]
for e in sorted_arch[max(0,idx-4):idx+5]:
    a=e["Archive"]; print(" neighbor", a["bvid"], a["title"], a.get("ptime"), "limit", a.get("limit_state"))

KEYS=["title","tid","tag","desc","source","copyright","no_reprint","desc_format_id","dynamic","state","state_desc","limit_state","is_only_self","up_from","attribute","forward","mission_id","order_id","adorder_id","ArcAegisState","ArcXcodeState","is_once_aduit_gray","had_passed","duration","cover"]
out={}
for bv in SIBS:
    e=arch.get(bv)
    if not e: print(bv,"NOT FOUND"); continue
    a=e["Archive"]
    print("\n===",bv,a["title"])
    for k in KEYS: print(" ",k,"=",repr(a.get(k))[:300])
    print("  problem_detail=",json.dumps(e.get("problem_detail"),ensure_ascii=False)[:800])
    print("  captions_count",e.get("captions_count"),"ai",e.get("ai_captions_count"))
    out[bv]={k:a.get(k) for k in KEYS}

# distribution stats across all
for k in ["source","desc_format_id","copyright","tid","up_from","ArcAegisState","is_once_aduit_gray","had_passed"]:
    c=Counter()
    for e in all_arch:
        v=e["Archive"].get(k)
        if k=="source": v="nonempty" if v else "empty"
        c[str(v)]+=1
    print("\nDIST",k,dict(c))
# desc template variants: normalize youtu.be id
def norm(d):
    return re.sub(r"youtu\.be/[A-Za-z0-9_-]+","youtu.be/ID",d or "")
c=Counter(norm(e["Archive"].get("desc")) for e in all_arch)
print("\ndesc template variants:",len(c))
for d,n in c.most_common(10): print(n,repr(d)[:220])
print("\ntarget desc normalized count:",c[norm(t.get('desc'))])
# tag variants containing 生物盘点 / 趣味视频
for e in all_arch:
    a=e["Archive"]
    if "生物盘点" in (a.get("tag") or ""):
        print("tag生物盘点:",a["bvid"],a["title"],a.get("tag"),"limit",a.get("limit_state"))
(BASE/"deep_o49.json").write_text(json.dumps({"sibs":out,"total":len(all_arch)},ensure_ascii=False,indent=1))
print("saved deep_o49.json")
