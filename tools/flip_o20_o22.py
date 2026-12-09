#!/usr/bin/env python3
"""Flip other-type #20 -> #21 -> #22 public in strict order (LO approved
2026-12-08). Each flip: POST x/vu/web/edit with full mirrored payload +
videos array (cid+filename), is_only_self 1->0, season_id kept. Full public
verify after each flip (state/is_only_self, season via season/aid, subtitle
track on spaced player/v2 reads, desc link count, anon page visibility,
pubdate). STOP the chain at the first failure. Logs to flip_o20_o22_log.json.
"""
import json, re, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
OUT = BASE / "flip_o20_o22_log.json"

ITEMS = [
    {"n": 20, "aid": 117744162832646, "bvid": "BV1LbkSzREK8", "cid": 44235623931,
     "season": 9747550, "title": "方舟生存飞升 每个玩家都会经历的10个肾上腺素时刻",
     "yt": "https://youtu.be/fDz-u5Ve1R0"},
    {"n": 21, "aid": 117743743538457, "bvid": "BV1xakDzkEaF", "cid": 44245648735,
     "season": 9718492, "title": "方舟生存飞升 Etholdir组织了建造挑战赛",
     "yt": "https://youtu.be/2byYn7NdBTE"},
    {"n": 22, "aid": 117743995062660, "bvid": "BV1ZAkDzhEzi", "cid": 44248270385,
     "season": 9718493, "title": "方舟生存飞升 创世纪20个最佳建家点",
     "yt": "https://youtu.be/Z-oeQBR8afI"},
]

cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/platform/upload-manager/article",
      "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)
anon = requests.Session(); anon.headers.update({"User-Agent": UA["User-Agent"]})

log = {"items": {}, "started": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())}


def save():
    OUT.write_text(json.dumps(log, ensure_ascii=False, indent=1))


def risk(resp):
    if resp.status_code == 429:
        return "HTTP 429"
    try:
        j = resp.json()
    except Exception:
        return None
    code = j.get("code")
    msg = str(j.get("message") or j.get("msg") or "")
    if code in (-412, -509):
        return f"code {code}: {msg}"
    for kw in ("验证码", "风控", "风险", "频繁"):
        if kw in msg:
            return f"risk keyword: {msg}"
    return None


def fetch_archives():
    out = {}
    for pn in range(1, 6):
        r = s.get("https://member.bilibili.com/x/web/archives",
                  params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
        sig = risk(r)
        if sig:
            raise SystemExit(f"RISK STOP on archives read: {sig}")
        for entry in (r.json().get("data") or {}).get("arc_audits") or []:
            a = entry.get("Archive") or {}
            if a.get("aid"):
                out[a["aid"]] = (a, entry)
    return out


def archive_view(aid):
    r = s.get("https://member.bilibili.com/x/vupre/web/archive/view",
              params={"aid": aid}, timeout=30)
    sig = risk(r)
    if sig:
        raise SystemExit(f"RISK STOP on archive/view: {sig}")
    return r.json().get("data") or {}


def season_of(aid):
    r = s.get("https://member.bilibili.com/x2/creative/web/season/aid",
              params={"id": aid}, timeout=30)
    d = r.json().get("data") or {}
    return d.get("id") if isinstance(d, dict) else None


def tracks(aid, cid):
    try:
        r = s.get("https://api.bilibili.com/x/player/v2",
                  params={"aid": aid, "cid": cid}, timeout=30)
        j = r.json()
    except Exception:
        return []
    return [x.get("lan") for x in (((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or [])]


def zh_listed(aid, cid, reads=3, gap=20):
    seen = []
    for i in range(reads):
        lans = tracks(aid, cid)
        seen.append(lans)
        if any(str(x).startswith("zh") for x in lans if x):
            return True, seen
        if i < reads - 1:
            time.sleep(gap)
    return False, seen


def anon_page_visible(bvid, title):
    r = anon.get(f"https://www.bilibili.com/video/{bvid}", timeout=30)
    m = re.search(r"<title[^>]*>(.*?)</title>", r.text)
    page_title = m.group(1) if m else ""
    return r.status_code, page_title, (title in page_title)


def fmt_ts(ts):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts)) if ts else None


# ---------- pre-checks ----------
arch = fetch_archives()
for it in ITEMS:
    got = arch.get(it["aid"])
    if not got:
        print(f"PRECHECK FAIL #{it['n']}: archive not found"); sys.exit(7)
    a, entry = got
    sid = season_of(it["aid"])
    zh, seen = zh_listed(it["aid"], it["cid"], reads=6, gap=20)
    pre = {"state": a.get("state"), "is_only_self": a.get("is_only_self"),
           "title_ok": a.get("title") == it["title"],
           "season": sid, "season_ok": sid == it["season"],
           "desc_link_count": (a.get("desc") or "").count(it["yt"]),
           "zh_listed": zh, "zh_reads": seen,
           "cid_list": entry.get("cid_list")}
    log["items"][str(it["n"])] = {"precheck": pre}
    save()
    print(f"precheck #{it['n']}: {json.dumps(pre, ensure_ascii=False)}", flush=True)
    if not (a.get("is_only_self") == 1 and a.get("state") == -50
            and pre["title_ok"] and pre["season_ok"]
            and pre["desc_link_count"] == 1 and zh):
        print(f"PRECHECK FAIL #{it['n']} — chain not started"); sys.exit(7)

# ---------- flips ----------
last_edit = 0.0
for it in ITEMS:
    rec = log["items"][str(it["n"])]
    arch = fetch_archives()
    a, entry = arch[it["aid"]]
    view = archive_view(it["aid"])
    vids = view.get("videos") or []
    if not vids:
        rec["error"] = "archive/view returned no videos"; save()
        print(f"FLIP FAIL #{it['n']}: no videos in view — STOP"); sys.exit(7)
    v0 = vids[0]
    if v0.get("cid") != it["cid"]:
        rec["error"] = f"cid mismatch view={v0.get('cid')} expected={it['cid']}"; save()
        print(f"FLIP FAIL #{it['n']}: cid mismatch — STOP"); sys.exit(7)
    # >=65s spacing between edits
    wait = 70 - (time.time() - last_edit)
    if last_edit and wait > 0:
        print(f"spacing wait {wait:.0f}s before #{it['n']} edit", flush=True)
        time.sleep(wait)
    payload = {"aid": it["aid"], "bvid": it["bvid"], "title": a.get("title"),
               "tid": a.get("tid"), "desc": a.get("desc"), "tag": a.get("tag"),
               "cover": a.get("cover"), "copyright": a.get("copyright"),
               "no_reprint": a.get("no_reprint"), "source": a.get("source"),
               "is_only_self": 0, "season_id": it["season"],
               "subtitle": {"open": 0},
               "videos": [{"title": a.get("title"), "desc": "",
                           "filename": v0.get("filename"), "cid": v0.get("cid")}]}
    edit_code = None
    for attempt in (1, 2):
        r = s.post("https://member.bilibili.com/x/vu/web/edit",
                   params={"t": int(time.time() * 1000), "csrf": CSRF},
                   json=payload, timeout=60)
        sig = risk(r)
        if sig:
            rec["error"] = f"RISK STOP on edit: {sig}"; rec["edit_body"] = r.text[:300]
            save(); print(f"FLIP FAIL #{it['n']}: RISK {sig} — STOP"); sys.exit(3)
        j = r.json()
        edit_code = j.get("code")
        rec["edit_code"] = edit_code
        rec["edit_message"] = j.get("message")
        last_edit = time.time()
        if edit_code == 21070 and attempt == 1:
            print(f"#{it['n']} hit 21070, pausing 70s and retrying once", flush=True)
            time.sleep(70)
            continue
        break
    save()
    if edit_code != 0:
        rec["error"] = f"edit code {edit_code}: {rec.get('edit_message')}"
        save(); print(f"FLIP FAIL #{it['n']}: edit code {edit_code} — STOP"); sys.exit(6)
    time.sleep(6)
    # ---------- full public verify ----------
    arch = fetch_archives()
    a2, _ = arch.get(it["aid"], (None, None))
    if not a2:
        rec["error"] = "archive not found on post-flip re-read"; save()
        print(f"VERIFY FAIL #{it['n']}: archive vanished — STOP"); sys.exit(6)
    sid = season_of(it["aid"])
    zh, seen = zh_listed(it["aid"], it["cid"], reads=3, gap=20)
    p_http, p_title, p_match = anon_page_visible(it["bvid"], it["title"])
    ver = {"is_only_self": a2.get("is_only_self"), "state": a2.get("state"),
           "pubdate": a2.get("pubdate"), "pubdate_str": fmt_ts(a2.get("pubdate")),
           "title_ok": a2.get("title") == it["title"],
           "desc_link_count": (a2.get("desc") or "").count(it["yt"]),
           "season": sid, "season_ok": sid == it["season"],
           "zh_listed": zh, "zh_reads": seen,
           "anon_page_http": p_http, "anon_page_title": p_title[:80],
           "public_visible": p_match}
    rec["verify"] = ver
    rec["ok"] = bool(a2.get("is_only_self") == 0 and p_match and ver["title_ok"]
                     and ver["desc_link_count"] == 1 and ver["season_ok"] and zh)
    save()
    print(f"flip #{it['n']} verify: {json.dumps(ver, ensure_ascii=False)}", flush=True)
    if not rec["ok"]:
        print(f"VERIFY FAIL #{it['n']} — STOP chain"); sys.exit(7)
    print(f"#{it['n']} PUBLIC OK: {it['title']} {it['bvid']} pubdate={ver['pubdate_str']}", flush=True)

log["done"] = True
save()
print("ALL THREE FLIPPED AND VERIFIED")
