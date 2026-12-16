#!/usr/bin/env python3
"""Midday subtitle sweep 2026-12-15: archives published in last 7 days (state 0,
public), both lines. Spaced player/v2 reads (3 rounds) + view-endpoint check;
re-attach genuinely missing manual zh tracks from work/<yt_id>/full_bilingual_bili.srt.
Music-only (no bili SRT) items are never attached. 79022 -> note, retry next run."""
import json, re, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work"
OUT = Path.home() / "workspace/goals/ark-build-tutorial-repost-backlog/hidden_files/midday_subtitle_sweep_20261215.json"
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

def risk(resp):
    if resp.status_code == 429:
        return "HTTP 429"
    try:
        j = resp.json()
    except Exception:
        return None
    code = j.get("code"); msg = str(j.get("message") or j.get("msg") or "")
    if code in (-412, -509):
        return f"code {code}: {msg}"
    for kw in ("验证码", "风控", "频繁"):
        if kw in msg:
            return f"risk keyword: {msg}"
    return None

def get(url, params=None):
    r = s.get(url, params=params, timeout=30)
    sig = risk(r)
    if sig:
        print(f"RISK STOP {url}: {sig}", flush=True); sys.exit(3)
    return r

def player_lans(aid, cid):
    if not cid:
        return None
    try:
        j = get("https://api.bilibili.com/x/player/v2", {"aid": aid, "cid": cid}).json()
    except Exception as e:
        return f"ERR {e}"
    return [x.get("lan") for x in (((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or [])]

def view_info(bvid):
    try:
        j = get("https://api.bilibili.com/x/web-interface/view", {"bvid": bvid}).json()
    except Exception:
        return [], None, None
    d = j.get("data") or {}
    subs = ((d.get("subtitle") or {}).get("list")) or []
    return [(x.get("lan"), x.get("lan_doc"), x.get("type")) for x in subs], d.get("duration"), d.get("cid")

def parse_srt_bcc(path, clamp_end=None):
    text = Path(path).read_text(encoding="utf-8-sig")
    body = []
    for b in re.split(r"\n\s*\n", text.strip()):
        lines = [l for l in b.strip().splitlines() if l.strip()]
        if len(lines) < 2:
            continue
        m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", lines[1])
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        start = g[0]*3600 + g[1]*60 + g[2] + g[3]/1000
        end = g[4]*3600 + g[5]*60 + g[6] + g[7]/1000
        body.append({"from": round(start,3), "to": round(end,3), "location": 2,
                     "content": "\n".join(lines[2:]).strip() or " "})
    if clamp_end is not None and body and body[-1]["to"] > clamp_end:
        body[-1]["to"] = round(clamp_end, 3)
    return {"font_size": 0.4, "font_color": "#FFFFFF", "background_alpha": 0.5,
            "background_color": "#000000", "Stroke": "none", "body": body}

def attach(bvid, cid, srt, duration):
    payload = parse_srt_bcc(srt, clamp_end=(duration - 0.05) if duration else None)
    form = {"lan": "zh", "submit": "true", "csrf": CSRF, "sign": "false",
            "bvid": bvid, "type": "1", "oid": str(cid),
            "data": json.dumps(payload, ensure_ascii=False)}
    headers = {"Origin": "https://account.bilibili.com",
               "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={bvid}&cid={cid}"}
    r = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, headers=headers, timeout=90)
    sig = risk(r)
    if sig:
        print(f"RISK STOP subtitle save: {sig}", flush=True); sys.exit(3)
    return len(payload["body"]), r.json().get("code"), r.text[:300]

# ---- collect archives published in last 7 days ----
cutoff = time.time() - 7*86400
items, seen = [], set()
for pn in range(1, 6):
    j = get("https://member.bilibili.com/x/web/archives",
            {"pn": pn, "ps": 50, "status": "all"}).json()
    entries = (j.get("data") or {}).get("arc_audits") or []
    if not entries:
        break
    for e in entries:
        a = e.get("Archive") or {}
        aid = a.get("aid")
        if aid in seen:
            continue
        seen.add(aid)
        ctime = a.get("ctime") or 0
        pubdate = a.get("pubdate") or 0
        stamp = max(ctime, pubdate)
        if stamp < cutoff:
            continue
        desc = a.get("desc") or ""
        m = re.search(r"(?:youtu\.be/|youtube\.com/watch\?v=)([A-Za-z0-9_-]{11})", desc)
        yt = m.group(1) if m else None
        wd = WORK / yt if yt else None
        items.append({
            "bvid": a.get("bvid"), "aid": aid, "state": a.get("state"),
            "is_only_self": a.get("is_only_self"), "title": a.get("title"),
            "ctime": ctime, "pubdate": pubdate,
            "stamp_cst": time.strftime("%m-%d %H:%M", time.gmtime(stamp+8*3600)),
            "cid_list": e.get("cid_list"), "yt_id": yt,
            "has_bili_srt": bool(wd and (wd / "full_bilingual_bili.srt").exists()),
            "has_srt": bool(wd and (wd / "full_bilingual.srt").exists()),
            "work_dir": bool(wd and wd.exists()),
            "srt_files": sorted(x.name for x in wd.glob("*.srt")) if wd and wd.exists() else [],
            "reads": [],
        })
    time.sleep(1)
items.sort(key=lambda x: -max(x["ctime"], x["pubdate"]))
print(f"archives in 7d window: {len(items)}", flush=True)
for it in items:
    print(it["stamp_cst"], it["state"], it["is_only_self"], it["bvid"], it["yt_id"],
          "srt" if it["has_bili_srt"] else ("srt-raw" if it["has_srt"] else "no-srt"), it["title"], flush=True)

public = [it for it in items if it["state"] == 0 and it["is_only_self"] == 0]
print(f"public to sweep: {len(public)}", flush=True)

# ---- view endpoint + cid/duration ----
for it in public:
    subs, dur, cid = view_info(it["bvid"])
    it["view_subs"] = subs; it["duration"] = dur
    it["cid"] = cid or (it["cid_list"][0] if it["cid_list"] else None)
    it["view_zh"] = any(lan == "zh" and typ == 0 for lan, _, typ in subs)
    time.sleep(0.3)

# ---- 3 spaced player/v2 rounds ----
for rnd in range(3):
    for it in public:
        it["reads"].append(player_lans(it["aid"], it["cid"]))
        time.sleep(0.3)
    OUT.write_text(json.dumps(items, ensure_ascii=False, indent=1))
    print(f"round {rnd+1} done", flush=True)
    if rnd < 2:
        time.sleep(20)

def player_zh(it):
    return any(isinstance(r, list) and any(l in ("zh", "zh-Hans") for l in r) for r in it["reads"])

for it in public:
    it["zh_present"] = bool(it["view_zh"] or player_zh(it))

candidates = [it for it in public if (it["has_bili_srt"] or it["has_srt"]) and not it["zh_present"]]
print(f"missing-track candidates after 3 rounds: {[c['bvid'] for c in candidates]}", flush=True)

# ---- extra spaced follow-up reads before any re-attach (flicker guard) ----
for it in candidates:
    it["followup_reads"] = []
for rnd in range(5):
    for it in candidates:
        it["followup_reads"].append(player_lans(it["aid"], it["cid"]))
        subs, _, _ = view_info(it["bvid"])
        it["view_subs_followup"] = subs
        if any(lan == "zh" and typ == 0 for lan, _, typ in subs):
            it["view_zh"] = True
        time.sleep(0.3)
    if rnd < 4:
        time.sleep(15)
for it in candidates:
    it["reads"].extend(it["followup_reads"])
    it["zh_present"] = bool(it["view_zh"] or player_zh(it))
    print("followup", it["bvid"], it["title"], it["followup_reads"], "view_zh", it["view_zh"], flush=True)
OUT.write_text(json.dumps(items, ensure_ascii=False, indent=1))

# ---- re-attach genuinely missing ----
for it in candidates:
    if it["zh_present"]:
        it["action"] = "none-present-on-followup"
        continue
    srt = WORK / it["yt_id"] / "full_bilingual_bili.srt"
    if not srt.exists():
        import subprocess
        subprocess.run([sys.executable, str(BASE / "fix_subtitle_lengths.py"),
                        str(WORK / it["yt_id"] / "full_bilingual.srt"), str(srt)], check=True)
    # subtitle content check: refuse all-placeholder/music-hallucination tracks
    txt = srt.read_text(encoding="utf-8-sig", errors="ignore")
    cue_texts = [l.strip() for l in txt.splitlines() if l.strip() and "-->" not in l and not l.strip().isdigit()]
    real = [l for l in cue_texts if l not in ("（音乐）","(音乐)","[音乐]","[Music]","（掌声）") and len(l) > 3]
    it["srt_cue_lines"] = len(cue_texts); it["srt_real_lines"] = len(real)
    if len(real) < 5:
        it["action"] = "skipped-srt-no-real-speech"
        print("skip no-real-speech", it["bvid"], len(cue_texts), len(real), flush=True)
        continue
    cues, code, body = attach(it["bvid"], it["cid"], srt, it["duration"])
    it["reattach"] = {"cues": cues, "code": code, "body": body}
    print("reattach", it["bvid"], it["title"], cues, code, body[:200], flush=True)
    if code == 79022:
        it["action"] = "reattach-79022-retry-next-run"
        continue
    if code != 0:
        it["action"] = f"reattach-failed-{code}"
        continue
    verified = False; vreads = []
    for i in range(8):
        time.sleep(20)
        lans = player_lans(it["aid"], it["cid"])
        vreads.append(lans)
        subs, _, _ = view_info(it["bvid"])
        if (isinstance(lans, list) and any(l in ("zh", "zh-Hans") for l in lans)) or \
           any(lan == "zh" and typ == 0 for lan, _, typ in subs):
            verified = True
            it["view_subs_after"] = subs
            break
    it["verify_reads"] = vreads
    it["action"] = "reattached-verified" if verified else "reattached-unverified"
    print("verify", it["bvid"], verified, vreads, flush=True)

OUT.write_text(json.dumps(items, ensure_ascii=False, indent=1))

# ---- summary ----
should = [it for it in public if it["has_bili_srt"] or it["has_srt"]]
music = [it for it in public if not (it["has_bili_srt"] or it["has_srt"])]
print(json.dumps({
    "window_archives": len(items), "public": len(public),
    "should_carry": len(should), "music_only_or_no_srt": len(music),
    "present": sum(1 for it in should if it["zh_present"]),
    "actions": {it["bvid"]: it.get("action") for it in candidates},
    "non_public_recent": [(it["bvid"], it["state"], it["is_only_self"], it["title"])
                          for it in items if not (it["state"] == 0 and it["is_only_self"] == 0)],
    "missing_should_carry": [(it["bvid"], it["title"], it.get("action")) for it in should if not it["zh_present"]],
    "music_phantom_reads": {it["bvid"]: it["reads"] for it in music
                            if any(isinstance(r, list) and any(l and not l.startswith("ai-") for l in r)
                                   for r in it["reads"])},
}, ensure_ascii=False, indent=1), flush=True)
