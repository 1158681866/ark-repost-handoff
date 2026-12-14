import json, time, sys
import requests
from pathlib import Path

BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
MY_MID = 3037486
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0", "Referer": "https://www.bilibili.com/"})
RISK = {-412, -509, -503, 12015}
log = json.loads((BASE / "chapter_backfill_2026-12-13.json").read_text())
OUT = BASE / "chapter_dup_cleanup_2026-12-13.json"
results = json.loads(OUT.read_text()) if OUT.exists() else {}

def save():
    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1))

def get(url, params):
    r = s.get(url, params=params, timeout=30)
    if r.status_code == 429:
        raise SystemExit("HTTP 429 STOP")
    j = r.json()
    if j.get("code") in RISK:
        raise SystemExit(f"RISK STOP {j}")
    return j

def list_replies(aid):
    replies, pn, count = [], 1, None
    while True:
        j = get("https://api.bilibili.com/x/v2/reply",
                {"oid": aid, "type": 1, "pn": pn, "ps": 20, "sort": 0})
        d = j.get("data") or {}
        page = d.get("page") or {}
        count = page.get("count", 0)
        batch = d.get("replies") or []
        replies.extend(batch)
        if not batch or pn * 20 >= count or pn >= 50:
            break
        pn += 1
        time.sleep(1.5)
    return replies, count

def top_pin(aid):
    j = get("https://api.bilibili.com/x/v2/reply/main",
            {"oid": aid, "type": 1, "mode": 3, "ps": 20, "pn": 1})
    d = j.get("data") or {}
    return ((d.get("top") or {}).get("upper")) or None

def msg(rp):
    return ((rp.get("content") or {}).get("message") or "").strip()

def norm(t):
    return "\n".join(line.strip() for line in t.strip().splitlines() if line.strip())

mode = sys.argv[1] if len(sys.argv) > 1 else "scan"
items = [r for r in sorted(log.values(), key=lambda r: r["pubdate"]) if r.get("action")]
print(f"{len(items)} acted items, mode={mode}", flush=True)

for rec in items:
    bv, aid = rec["bvid"], rec["aid"]
    if mode == "delete" and (results.get(bv, {}).get("done")
                             or not results.get(bv, {}).get("candidates")):
        continue
    replies, count = list_replies(aid)
    time.sleep(1.5)
    top = top_pin(aid)
    top_rpid = top.get("rpid") if top else None
    keep = set(rec.get("posted_rpids") or [])
    if top_rpid:
        keep.add(top_rpid)
    kept_texts = [norm(msg(rp)) for rp in replies if rp["rpid"] in keep]
    if top:
        kept_texts.append(norm(msg(top)))
    kept_blob = "\n".join(kept_texts)
    mine = [rp for rp in replies if rp.get("mid") == MY_MID]
    candidates = []
    for rp in mine:
        if rp["rpid"] in keep:
            continue
        t = norm(msg(rp))
        if not t:
            continue
        contained = t in kept_blob
        # duplicate chapter/mod block: shares header and most lines with kept
        lines = [l for l in t.splitlines() if len(l) > 3]
        overlap = sum(1 for l in lines if l in kept_blob) / max(len(lines), 1)
        is_dup = contained or (overlap >= 0.9 and ("章节跳转" in t or "模组/皮肤" in t or "Mods used" in t))
        if is_dup:
            candidates.append({"rpid": rp["rpid"], "ctime": rp.get("ctime"),
                               "contained": contained, "overlap": round(overlap, 3),
                               "head": t[:80]})
    entry = {"bvid": bv, "title": rec["title"], "action": rec["action"],
             "comment_count": count, "top_rpid": top_rpid,
             "posted_rpids": rec.get("posted_rpids"),
             "my_top_level": [{"rpid": rp["rpid"], "head": norm(msg(rp))[:60]} for rp in mine],
             "candidates": candidates}
    if mode == "scan":
        results[bv] = entry
        save()
        print(bv, rec["action"], "count", count, "mine", len(mine),
              "cand", [c["rpid"] for c in candidates], rec["title"], flush=True)
    else:  # delete
        deleted, failed = [], []
        for c in candidates:
            r = s.post("https://api.bilibili.com/x/v2/reply/del",
                       data={"oid": aid, "type": 1, "rpid": c["rpid"], "csrf": CSRF},
                       timeout=30)
            if r.status_code == 429:
                raise SystemExit("HTTP 429 STOP on delete")
            j = r.json()
            if j.get("code") in RISK:
                raise SystemExit(f"RISK STOP delete {bv} {j}")
            print("DEL", bv, c["rpid"], j.get("code"), j.get("message"), flush=True)
            (deleted if j.get("code") == 0 else failed).append(
                {"rpid": c["rpid"], "code": j.get("code"), "message": j.get("message")})
            time.sleep(4)
        # verify re-list
        time.sleep(2)
        replies2, _ = list_replies(aid)
        remaining = [rp["rpid"] for rp in replies2 if rp.get("mid") == MY_MID]
        top2 = top_pin(aid)
        entry.update({"deleted": deleted, "failed": failed,
                      "remaining_my_rpids": remaining,
                      "top_rpid_after": top2.get("rpid") if top2 else None,
                      "done": not failed and all(d["rpid"] not in remaining for d in deleted)})
        results[bv] = entry
        save()
        print("VERIFY", bv, "remaining mine", remaining,
              "top", entry["top_rpid_after"], "done", entry["done"], flush=True)
    time.sleep(2)
print("done")
