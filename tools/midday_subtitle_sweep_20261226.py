#!/usr/bin/env python3
import json, re, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
OUT = Path.home() / "workspace/goals/ark-build-tutorial-repost-backlog/hidden_files/midday_subtitle_sweep_20261226.json"
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
                  "Referer": "https://member.bilibili.com/"})

now = int(time.time())
cutoff = now - 7 * 86400
archives = []
pn = 1
while pn <= 8:
    r = s.get("https://member.bilibili.com/x/web/archives",
              params={"pn": pn, "ps": 50, "coop": 1, "interactive": 1}, timeout=30)
    j = r.json()
    assert j.get("code") == 0, j.get("code")
    items = ((j.get("data") or {}).get("arc_audits") or [])
    if not items:
        break
    stop = False
    for it in items:
        a = it.get("Archive") or it
        stamp = a.get("ptime") or a.get("ctime") or 0
        if stamp < cutoff:
            stop = True
            continue
        archives.append(a)
    if stop:
        break
    pn += 1

print(f"archives last7d: {len(archives)}", flush=True)
recs = []
for a in archives:
    m = re.search(r"youtu\.be/([\w-]{6,})|youtube\.com/watch\?v=([\w-]{6,})", a.get("desc") or "")
    yt = (m.group(1) or m.group(2)) if m else None
    wd = ROOT / "work" / yt if yt else None
    srt_files = sorted(p.name for p in wd.glob("*.srt")) if wd and wd.exists() else []
    recs.append({
        "bvid": a.get("bvid"), "aid": a.get("aid"), "state": a.get("state"),
        "is_only_self": a.get("is_only_self"), "title": a.get("title"),
        "ctime": a.get("ctime"), "ptime": a.get("ptime"),
        "stamp_cst": time.strftime("%m-%d %H:%M", time.gmtime((a.get("ptime") or a.get("ctime") or 0) + 8 * 3600)),
        "yt_id": yt, "work_dir": bool(wd and wd.exists()),
        "srt_files": srt_files,
        "has_bili_srt": "full_bilingual_bili.srt" in srt_files,
        "has_bilingual_srt": any("bilingual" in f for f in srt_files),
        "reads": [],
    })

def view(rec):
    r = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": rec["bvid"]}, timeout=30)
    try: j = r.json()
    except Exception: j = {"code": f"http{r.status_code}_nonjson"}
    d = j.get("data") or {}
    subs = ((d.get("subtitle") or {}).get("list")) or []
    rec["view_code"] = j.get("code")
    rec["view_subs"] = [[x.get("lan"), x.get("lan_doc"), x.get("type")] for x in subs]
    rec["view_zh"] = any((x.get("lan") in ("zh", "zh-Hans")) and x.get("type") == 0 for x in subs)
    rec["duration"] = d.get("duration")
    pages = d.get("pages") or []
    rec["cid"] = pages[0].get("cid") if pages else d.get("cid")
    return rec

def player_read(rec):
    if not rec.get("cid"):
        rec["reads"].append(["NO_CID"]); return
    r = s.get("https://api.bilibili.com/x/player/v2",
              params={"aid": rec["aid"], "cid": rec["cid"]}, timeout=30)
    try: j = r.json()
    except Exception:
        rec["reads"].append([f"ERR_http{r.status_code}"]); return
    subs = ((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or []
    rec["reads"].append([x.get("lan") for x in subs])

def player_zh(rec):
    return any(lan in ("zh", "zh-Hans") for rd in rec["reads"] for lan in rd)

def zh_hits(rec):
    return sum(1 for rd in rec["reads"] if any(lan in ("zh", "zh-Hans") for lan in rd))

public = [r for r in recs if r["state"] == 0 and not r["is_only_self"]]
private = [r for r in recs if r not in public]
print(f"public={len(public)} private/other={len(private)}", flush=True)
for r in private:
    print("PRIVATE/SKIP", r["bvid"], r["state"], r["is_only_self"], r["title"], flush=True)

for r in public:
    view(r); player_read(r)
    time.sleep(0.3)

# Spaced re-reads: up to 5 total reads for speech items not yet listing zh;
# music-only get up to 3 reads (phantom check)
for round_no in range(7):
    todo = [r for r in public if (r["has_bilingual_srt"] and not player_zh(r)) or (not r["has_bilingual_srt"] and len(r["reads"]) < 3)]
    if not todo:
        break
    print(f"spaced round {round_no+2}: {len(todo)} not yet listing zh, sleeping 20s", flush=True)
    time.sleep(20)
    for r in todo:
        player_read(r); time.sleep(0.3)

# Extra confirmation for speech items still missing in BOTH lists (view re-read too)
for round_no in range(3):
    todo = [r for r in public if r["has_bilingual_srt"] and not player_zh(r) and not r.get("view_zh")]
    if not todo:
        break
    print(f"confirm round {round_no+1}: {len(todo)} speech items missing both lists, sleeping 30s", flush=True)
    time.sleep(30)
    for r in todo:
        view(r); player_read(r); time.sleep(0.3)

for r in public:
    r["player_zh"] = player_zh(r)
    r["zh_hits"] = zh_hits(r)
    r["zh_present"] = bool(r["player_zh"] or r.get("view_zh"))

missing = [r for r in public if r["has_bilingual_srt"] and not r["zh_present"]]
attached_not_displaying = [r for r in public if r["has_bilingual_srt"] and r.get("view_zh") and not r["player_zh"]]
music_phantom = [r for r in public if not r["has_bilingual_srt"] and r["player_zh"]]
print(f"speech missing both: {len(missing)}; attached-not-displaying: {len(attached_not_displaying)}; music phantom reads: {len(music_phantom)}", flush=True)
for r in missing:
    print("MISSING", r["bvid"], r["title"], r["reads"], r["view_subs"], r["srt_files"], flush=True)
for r in attached_not_displaying:
    print("ATTACHED-NOT-DISPLAYING", r["bvid"], r["title"], r["reads"], flush=True)
for r in music_phantom:
    print("MUSIC-PHANTOM", r["bvid"], r["title"], r["reads"], r.get("view_subs"), flush=True)

CTA = re.compile(r"\b(subscribe|like|comment|share|support|hype|members?|membership|discord|patreon|channel|check out|stream|follow|twitter|instagram|twitch|tiktok)\b", re.I)

def parse_srt_bcc(path, clamp_end=None):
    text = Path(path).read_text(encoding="utf-8-sig")
    body = []; cta_dropped = []
    for cue_no, b in enumerate(re.split(r"\n\s*\n", text.strip()), 1):
        lines = [l for l in b.strip().splitlines() if l.strip()]
        if len(lines) < 2:
            continue
        m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", lines[1])
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        start = g[0]*3600 + g[1]*60 + g[2] + g[3]/1000
        end = g[4]*3600 + g[5]*60 + g[6] + g[7]/1000
        if clamp_end:
            end = min(end, clamp_end)
            start = min(start, max(0, clamp_end - 0.1))
        cue_lines = lines[2:]
        # Prevention rule: drop pure-CTA English line, keep Chinese line
        if len(cue_lines) >= 2 and CTA.search(cue_lines[-1]) and not re.search(r"[\u4e00-\u9fff]", cue_lines[-1]):
            cue_lines = cue_lines[:-1]; cta_dropped.append(cue_no)
        content = "\n".join(cue_lines).strip() or " "
        body.append({"from": round(start, 3), "to": round(end, 3), "location": 2, "content": content})
    return ({"font_size": 0.4, "font_color": "#FFFFFF", "background_alpha": 0.5,
             "background_color": "#000000", "Stroke": "none", "body": body}, cta_dropped)

for r in missing:
    wd = ROOT / "work" / r["yt_id"]
    # Prefer the final attach-ready variant that actually listed (bisect-fixed /
    # v2 / kw-cleaned) over the original bili file, which may be the
    # content-rejected version -- never re-attach a rejected file unchanged.
    cands = [ROOT / "work" / (r["yt_id"] + "_repair") / "full_bilingual_kwclean.srt",
             wd / "full_bilingual_bili_fixed.srt",
             wd / "full_bilingual_bili_v2.srt",
             wd / "full_bilingual_kwclean.srt",
             wd / "full_bilingual_bili_kw.srt",
             wd / "full_bilingual_bili.srt"]
    srt = next((c for c in cands if c.exists()), cands[-1])
    if not srt.exists():
        r["reattach"] = {"code": None, "message": "no full_bilingual_bili.srt", "srt_files": r["srt_files"]}
        print("REATTACH-SKIP-NO-BILI-SRT", r["bvid"], r["srt_files"], flush=True)
        continue
    dur = r.get("duration") or 0
    payload, cta_dropped = parse_srt_bcc(srt, clamp_end=(dur - 0.05) if dur else None)
    form = {"lan": "zh", "submit": "true", "csrf": CSRF, "sign": "false",
            "bvid": r["bvid"], "type": "1", "oid": str(r["cid"]),
            "data": json.dumps(payload, ensure_ascii=False)}
    headers = {"Origin": "https://account.bilibili.com",
               "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={r['bvid']}&cid={r['cid']}"}
    resp = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, headers=headers, timeout=90)
    try:
        rj = resp.json()
    except Exception:
        rj = {"raw": resp.text[:300]}
    r["reattach"] = {"http": resp.status_code, "code": rj.get("code"),
                     "message": rj.get("message"), "cues": len(payload["body"]),
                     "cta_lines_dropped": len(cta_dropped), "cta_dropped_cues": cta_dropped, "srt_used": str(srt)}
    print("REATTACH", r["bvid"], r["reattach"], flush=True)
    time.sleep(2)

pending = [r for r in missing if (r.get("reattach") or {}).get("code") == 0]
for i in range(8):
    if not pending:
        break
    time.sleep(30)
    still = []
    for r in pending:
        view(r); player_read(r)
        r["player_zh"] = player_zh(r); r["zh_hits"] = zh_hits(r)
        r["zh_present"] = bool(r["player_zh"] or r.get("view_zh"))
        print(f"verify {i+1} {r['bvid']} player_zh={r['player_zh']} view_zh={r.get('view_zh')} reads_tail={r['reads'][-1]}", flush=True)
        if not r["player_zh"]:
            still.append(r)
        time.sleep(0.3)
    pending = still

OUT.write_text(json.dumps(recs, ensure_ascii=False, indent=1))
speech = [r for r in public if r["has_bilingual_srt"]]
music = [r for r in public if not r["has_bilingual_srt"]]
summary = {
    "public": len(public), "private_other": len(private),
    "speech": len(speech), "music_only": len(music),
    "speech_zh_present": sum(1 for r in speech if r["zh_present"]),
    "speech_player_zh": sum(1 for r in speech if r["player_zh"]),
    "reattached": [{"bvid": r["bvid"], "title": r["title"], "code": (r.get("reattach") or {}).get("code"),
                    "message": (r.get("reattach") or {}).get("message"),
                    "player_zh_after": r["player_zh"], "view_zh_after": r.get("view_zh"),
                    "reads": r["reads"]} for r in missing],
    "attached_not_displaying": [{"bvid": r["bvid"], "title": r["title"], "reads": r["reads"]} for r in attached_not_displaying],
    "music_phantom": [{"bvid": r["bvid"], "title": r["title"], "reads": r["reads"], "view_subs": r.get("view_subs")} for r in music_phantom],
    "private_other_list": [{"bvid": r["bvid"], "state": r["state"], "is_only_self": r["is_only_self"], "title": r["title"]} for r in private],
}
print("SUMMARY " + json.dumps(summary, ensure_ascii=False), flush=True)
