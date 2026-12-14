import json, sys, time
import requests
from pathlib import Path

BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
MY_MID = 3037486
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0", "Referer": "https://www.bilibili.com/"})

LOG = BASE / "chapter_backfill_2026-12-13.json"
log = json.loads(LOG.read_text())
trans = {}
for i in range(1, 7):
    trans.update(json.loads((BASE / f"chapter_translations_part{i}.json").read_text()))
trans.update({
    "Ocean Pyramid Base": "海洋金字塔基地", "Wizard Tower": "巫师塔",
    "Modern Beach Base": "现代海滩基地", "Airship": "飞艇",
    "Elven Sanctuary": "精灵圣殿", "Steampunk Town": "蒸汽朋克小镇",
    "Lake Temple": "湖畔神庙", "Shadow Laboratory": "暗影实验室",
    "Acro Breeding Castle": "南方巨兽龙繁育城堡", "Frozen Holiday": "冰雪假日",
    "Hermit Falls": "隐士瀑布", "Doru Areaba": "Doru Areaba",
})
RISK_CODES = {-412, -509, -503, 12015}
MOD_HEADER = "原视频使用的模组/皮肤清单"

def save():
    LOG.write_text(json.dumps(log, ensure_ascii=False, indent=1))

def fmt(sec):
    sec = int(sec)
    h, m, ss = sec // 3600, (sec % 3600) // 60, sec % 60
    return f"{h:02d}:{m:02d}:{ss:02d}" if h else f"{m:02d}:{ss:02d}"

def chapter_block(rec):
    lines = ["章节跳转："]
    for c in rec["chapters"]:
        lines.append(f"{fmt(c['start'])} {trans.get(c['title'], c['title'])}")
    return "\n".join(lines)

def reply_main(aid):
    r = s.get("https://api.bilibili.com/x/v2/reply/main",
              params={"oid": aid, "type": 1, "mode": 3, "ps": 20, "pn": 1}, timeout=30)
    return r.json()

def post_comment(aid, text):
    r = s.post("https://api.bilibili.com/x/v2/reply/add",
               data={"oid": aid, "type": 1, "message": text, "plat": 1, "csrf": CSRF},
               timeout=30)
    return r.json()

def pin(aid, rpid):
    r = s.post("https://api.bilibili.com/x/v2/reply/top",
               data={"oid": aid, "type": 1, "rpid": rpid, "action": 1, "csrf": CSRF},
               timeout=30)
    return r.json()

def split_text(text, limit=990):
    parts, cur = [], ""
    for line in text.split("\n"):
        if cur and len(cur) + 1 + len(line) > limit:
            parts.append(cur); cur = line
        else:
            cur = cur + "\n" + line if cur else line
    if cur:
        parts.append(cur)
    return parts

only = sys.argv[1:] or None
items = [r for r in sorted(log.values(), key=lambda r: r["pubdate"]) if r.get("chapters")]
for rec in items:
    bv = rec["bvid"]
    if only and bv not in only:
        continue
    if rec.get("pin_verified"):
        continue
    aid = rec["aid"]
    block = chapter_block(rec)
    # pre-check existing pin / chapter comment
    j = reply_main(aid)
    if j.get("code") in RISK_CODES:
        rec["risk_stop"] = j; save(); print("RISK STOP precheck", bv, j); sys.exit(2)
    d = j.get("data") or {}
    top = ((d.get("top") or {}).get("upper")) or None
    top_msg = ((top or {}).get("content") or {}).get("message") or ""
    if top and "章节跳转" in top_msg:
        rec.update({"skipped": "already_has_chapter_pin", "pin_verified": True,
                    "existing_pin_rpid": top.get("rpid")})
        save(); print("SKIP chapter-pin-exists", bv); continue
    mine_ch = [rp for rp in (d.get("replies") or []) if rp.get("mid") == MY_MID
               and "章节跳转" in ((rp.get("content") or {}).get("message") or "")]
    if mine_ch and not top:
        # chapter comment exists unpinned: just pin it
        rpid = mine_ch[0]["rpid"]
        pj = pin(aid, rpid)
        time.sleep(3)
        tu = (((reply_main(aid).get("data") or {}).get("top") or {}).get("upper")) or {}
        rec.update({"action": "pinned_existing_chapter_comment", "rpid": rpid,
                    "pin_response": {"code": pj.get("code")},
                    "pin_verified": tu.get("rpid") == rpid})
        save(); print("PIN-EXISTING", bv, rec["pin_verified"]); time.sleep(15); continue
    # build full text: chapters first, then existing mod list if pinned
    full = block
    merged = False
    if top and (MOD_HEADER in top_msg or "模组/皮肤" in top_msg or "Mods used" in top_msg):
        full = block + "\n\n" + top_msg.strip()
        merged = True
    elif top:
        rec.update({"skipped": "pinned_comment_not_mod_list",
                    "existing_pin_rpid": top.get("rpid"),
                    "existing_pin_mid": top.get("mid"),
                    "existing_pin_msg_head": top_msg[:80]})
        save(); print("SKIP unknown-pin", bv, top_msg[:40]); continue
    parts = split_text(full)
    rpids = []
    failed = None
    for idx, part in enumerate(parts):
        j = post_comment(aid, part)
        if j.get("code") in RISK_CODES or "频繁" in (j.get("message") or "") or "过快" in (j.get("message") or ""):
            rec.update({"risk_stop": j, "posted_rpids": rpids}); save()
            print("RISK STOP post", bv, j); sys.exit(2)
        if j.get("code") != 0:
            failed = {"code": j.get("code"), "message": j.get("message"), "part": idx}
            break
        rpids.append((j.get("data") or {}).get("rpid"))
        time.sleep(4)
    if failed:
        rec.update({"post_error": failed, "posted_rpids": rpids}); save()
        print("POST FAIL", bv, failed); continue
    time.sleep(2)
    pj = pin(aid, rpids[0])
    time.sleep(3)
    tu = (((reply_main(aid).get("data") or {}).get("top") or {}).get("upper")) or {}
    ok = tu.get("rpid") == rpids[0]
    rec.update({"action": "merged_with_mod_pin" if merged else "chapter_pin_added",
                "parts": len(parts), "posted_rpids": rpids,
                "pin_response": {"code": pj.get("code"), "message": pj.get("message")},
                "pin_verified": bool(ok),
                "comment_text_head": full[:120]})
    save()
    print(("OK  " if ok else "PIN-UNVERIFIED "), bv, rec["action"], "parts", len(parts), flush=True)
    time.sleep(15)
print("done")
