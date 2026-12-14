#!/usr/bin/env python3
"""BEY 20 Mods pinned comment — split post (single comment hit 12025: >1000 chars).
Original list: work/R7tStYNoze4/mod_comment.txt (1893 chars, 20 mods + links).
Split greedily into parts <=990 chars each, same names+links as the source,
part 1 pinned, part 2 follows. Verify pin via reply/main.
aid 117759648210337, BV1kpCjzCED1."""
import json, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
AID, BVID = 117759648210337, "BV1kpCjzCED1"
OUT = BASE / "bey20_mods_split.json"
LIMIT = 990

cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0", "Referer": "https://www.bilibili.com/"})

text = (BASE.parent / "work" / "R7tStYNoze4" / "mod_comment.txt").read_text(encoding="utf-8").strip()
lines = text.split("\n")
header = lines[0]
entries = [l for l in lines[1:] if l.strip()]

parts = []
cur = []
cur_len = len(header) + len("（共20个，分两条发）")
for e in entries:
    add = len(e) + 1
    if cur and cur_len + add > LIMIT:
        parts.append(cur)
        cur = []
        cur_len = len("（接上条）") + len(header)
    cur.append(e)
    cur_len += add
if cur:
    parts.append(cur)

texts = []
for i, part in enumerate(parts):
    n = len(parts)
    if i == 0:
        h = header + f"（共20个，分{n}条发，{i+1}/{n}）："
    else:
        h = f"（接上条，{i+1}/{n}）" + header + "："
    t = h + "\n\n" + "\n".join(part)
    assert len(t) <= 1000, f"part {i+1} still {len(t)} chars"
    texts.append(t)
    print(f"part {i+1}: {len(part)} mods, {len(t)} chars")

rec = {"aid": AID, "bvid": BVID, "parts": len(texts), "lens": [len(t) for t in texts], "steps": []}


def log_step(name, **kw):
    e = {"step": name}
    e.update(kw)
    rec["steps"].append(e)
    OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    print(json.dumps(e, ensure_ascii=False), flush=True)


def reply_main():
    r = s.get("https://api.bilibili.com/x/v2/reply/main",
              params={"oid": AID, "type": 1, "mode": 3, "ps": 20, "pn": 1}, timeout=30)
    return r.json()


# pre-check: nothing posted yet (the 12025 attempt failed before posting)
j = reply_main()
d = j.get("data") or {}
mine = [rp for rp in (d.get("replies") or []) if rp.get("mid") == 3037486
        and "模组/皮肤清单" in ((rp.get("content") or {}).get("message") or "")]
log_step("precheck", existing_mine=len(mine),
         top_upper=(((d.get("top") or {}).get("upper")) or {}).get("rpid"))
if mine:
    rec["ok"] = False
    rec["error"] = "a mod-list comment already exists — not posting duplicates"
    OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    print(json.dumps({"ok": False, "error": rec["error"]}, ensure_ascii=False), flush=True)
    sys.exit(6)

rpids = []
for i, t in enumerate(texts):
    r = s.post("https://api.bilibili.com/x/v2/reply/add",
               data={"oid": AID, "type": 1, "message": t, "plat": 1, "csrf": CSRF}, timeout=30)
    jj = r.json()
    log_step("post", part=i + 1, code=jj.get("code"), message=jj.get("message"))
    if jj.get("code") in (-412, -509, -503, 12015) or "频繁" in (jj.get("message") or ""):
        rec["ok"] = False
        rec["error"] = f"RISK STOP on post part {i+1}: {jj}"
        OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
        print(json.dumps({"ok": False, "error": rec["error"]}, ensure_ascii=False), flush=True)
        sys.exit(2)
    if jj.get("code") != 0:
        rec["ok"] = False
        rec["error"] = f"post part {i+1} failed code={jj.get('code')} msg={jj.get('message')}"
        OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
        print(json.dumps({"ok": False, "error": rec["error"]}, ensure_ascii=False), flush=True)
        sys.exit(6)
    rpids.append((jj.get("data") or {}).get("rpid"))
    time.sleep(3)

# pin part 1
r = s.post("https://api.bilibili.com/x/v2/reply/top",
           data={"oid": AID, "type": 1, "rpid": rpids[0], "action": 1, "csrf": CSRF}, timeout=30)
pj = r.json()
log_step("pin", rpid=rpids[0], code=pj.get("code"), message=pj.get("message"))
time.sleep(3)
j = reply_main()
d = j.get("data") or {}
tu = ((d.get("top") or {}).get("upper")) or {}
pin_ok = tu.get("rpid") == rpids[0]
part2_seen = any(rp.get("rpid") == rpids[1] for rp in (d.get("replies") or [])) if len(rpids) > 1 else True
log_step("verify", pin_ok=pin_ok, part2_in_list=part2_seen, rpids=rpids)
rec["rpids"] = rpids
rec["pin_verified"] = bool(pin_ok and part2_seen)
rec["ok"] = bool(pin_ok and part2_seen)
OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
print(json.dumps({"ok": rec["ok"], "rpids": rpids, "pin_verified": rec["pin_verified"]}, ensure_ascii=False), flush=True)
sys.exit(0 if rec["ok"] else 6)
