import json, time, requests
from pathlib import Path
BASE = Path('.')
cookies = json.loads((BASE / "bili_cookies.json").read_text())
MY_MID = 3037486
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0", "Referer": "https://www.bilibili.com/"})
items = json.loads((BASE / "audit_items.json").read_text())
out = {}
for it in items:
    aid = it["aid"]; bv = it["bvid"]
    rec = {"label": it["label"], "bvid": bv, "aid": aid}
    try:
        r = s.get("https://api.bilibili.com/x/v2/reply/main",
                  params={"oid": aid, "type": 1, "mode": 3, "ps": 20, "pn": 1}, timeout=30)
        j = r.json()
        d = j.get("data") or {}
        tu = ((d.get("top") or {}).get("upper")) or None
        rec["top_upper"] = None
        if tu:
            rec["top_upper"] = {"rpid": tu.get("rpid"), "mid": tu.get("mid"),
                                "msg": ((tu.get("content") or {}).get("message") or "")[:120]}
        mine = []
        for rp in (d.get("replies") or []):
            if rp.get("mid") == MY_MID:
                mine.append({"rpid": rp.get("rpid"),
                             "msg": ((rp.get("content") or {}).get("message") or "")[:120]})
        rec["my_replies"] = mine
        rec["count"] = (d.get("page") or {}).get("count")
        rec["api_code"] = j.get("code")
    except Exception as e:
        rec["error"] = f"{type(e).__name__}: {e}"
    out[bv] = rec
    print(it["label"], bv, "pin:", bool(rec.get("top_upper")), "mine:", len(rec.get("my_replies", [])),
          ("ERR:"+str(rec.get("error",""))[:60] if rec.get("error") else ""), flush=True)
    time.sleep(1.5)
Path('audit_replies.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
print("done")
