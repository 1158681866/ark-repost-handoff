#!/usr/bin/env python3
"""Audit subtitle tracks of all 29 published videos (2026-12-05).

For each BV: resolve aid/cid, then read x/player/v2 subtitle listings in
3 rounds spaced ~30s apart (the manual zh listing is known to flicker).
A video HAS its manual subtitle if a zh / zh-Hans track (not ai-zh) appears
in at least one read. Expected-subtitle videos with no manual track in any
read get re-attached from their local SRT (proven difyz9 shape) and
re-verified with spaced reads.

Log: tools/subtitle_audit_20261205.json (written incrementally).
Exit codes: 0 clean, 2 discrepancies remain, 3 risk signal (stopped).
"""
import json, re, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work"
LOG_PATH = BASE / "subtitle_audit_20261205.json"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]

s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

# bvid -> (expected_subtitle: bool, video_id or None)
EXPECTED_SUB = {
    "BV1ax1TzBEJp": "D9qqIWggnvM",
    "BV1oEkpz2ECH": "iwYkyHZApoU",
    "BV1jEkpzmETp": "k-I47guHOOQ",
    "BV1c3kpzpEn6": "aoshqxSGUlk",
    "BV1n3kpzpE8S": "ud7O62MtKhk",
    "BV1F3kpzpEY7": "nfyUOZX3eGw",
    "BV1cukpzRE6B": "-gC_DY1FAFs",
    "BV1Fukpz9E4v": "lqH2r682-ow",
    "BV1f3kpzHED4": "IODQGmArnGQ",
    "BV1Hukpz9EhN": "AOi8-Ebzl94",
    "BV1nukpz9EU5": "IByUIw6NKyM",
    "BV1E5kpznEkx": "X4ooqaA_u6c",
}
EXPECTED_NONE = ["BV1ZR1TzmEjg", "BV19p1TzzEMa", "BV1Yp1Tz6EeX", "BV19H1TzgEWC",
                 "BV15H1Tz3EN2", "BV19H1TzgEUD", "BV1Qx1TzqEEB", "BV1Qx1TzqEMq",
                 "BV1Gs1TzuEVz", "BV1jj1TzyEKL", "BV1dj1TzCEqg", "BV1oj1TzCEjB",
                 "BV1oj1TzCEL7", "BV1oL1Tz5Eks", "BV1dEkpz2EdA", "BV1jEkpzmER1",
                 "BV1B5kpznEoF"]
ALL = {bv: True for bv in EXPECTED_SUB}
ALL.update({bv: False for bv in EXPECTED_NONE})

log = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "items": {}}
for bv in ALL:
    log["items"][bv] = {"bvid": bv, "expected_subtitle": ALL[bv],
                        "video_id": EXPECTED_SUB.get(bv), "reads": []}


def save_log():
    LOG_PATH.write_text(json.dumps(log, ensure_ascii=False, indent=1))


def risk_of(resp):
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


class RiskStop(Exception):
    pass


def get_json(url, params):
    r = s.get(url, params=params, timeout=30)
    sig = risk_of(r)
    if sig:
        raise RiskStop(f"{sig} on {url} {params}")
    try:
        return r.json()
    except Exception:
        return {}


def resolve(bvid):
    j = get_json("https://api.bilibili.com/x/player/v2", {"bvid": bvid})
    d = j.get("data") or {}
    aid, cid = d.get("aid"), d.get("cid")
    duration = None
    if not aid or not cid:
        j2 = get_json("https://api.bilibili.com/x/web-interface/view", {"bvid": bvid})
        d2 = j2.get("data") or {}
        aid, cid = d2.get("aid"), d2.get("cid")
        duration = d2.get("duration")
    if duration is None:
        j2 = get_json("https://api.bilibili.com/x/web-interface/view", {"bvid": bvid})
        duration = (j2.get("data") or {}).get("duration")
    return aid, cid, duration


def read_lans(aid, cid):
    j = get_json("https://api.bilibili.com/x/player/v2", {"aid": aid, "cid": cid})
    subs = ((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or []
    return [x.get("lan") for x in subs]


def is_manual(lans):
    return any(l and l.startswith("zh") for l in lans)


def parse_srt_bcc(path, clamp_to=None):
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
        start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        content = "\n".join(lines[2:]).strip() or " "
        body.append({"from": round(start, 3), "to": round(end, 3), "location": 2, "content": content})
    if clamp_to is not None and body:
        last = body[-1]
        if last["to"] > clamp_to:
            last["to"] = round(clamp_to, 3)
            if last["from"] >= last["to"]:
                last["from"] = round(max(0.0, last["to"] - 0.4), 3)
    return {"font_size": 0.4, "font_color": "#FFFFFF", "background_alpha": 0.5,
            "background_color": "#000000", "Stroke": "none", "body": body}


def attach(bvid, cid, srt_path, clamp_to=None):
    payload = parse_srt_bcc(srt_path, clamp_to=clamp_to)
    form = {"lan": "zh", "submit": "true", "csrf": CSRF, "sign": "false",
            "bvid": bvid, "type": "1", "oid": str(cid),
            "data": json.dumps(payload, ensure_ascii=False)}
    headers = {"Origin": "https://account.bilibili.com",
               "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={bvid}&cid={cid}"}
    r = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, headers=headers, timeout=90)
    sig = risk_of(r)
    if sig:
        raise RiskStop(f"RISK on subtitle save {bvid}: {sig}")
    try:
        code = r.json().get("code")
    except Exception:
        code = None
    return len(payload["body"]), code, r.text[:300]


def main():
    exit_code = 0
    try:
        # Phase 1: resolve all
        for bv in ALL:
            aid, cid, dur = resolve(bv)
            it = log["items"][bv]
            it["aid"], it["cid"], it["duration"] = aid, cid, dur
            if not aid or not cid:
                it["error"] = "could not resolve aid/cid"
                exit_code = 2
            time.sleep(0.6)
        save_log()
        print("resolved all", flush=True)

        # Phase 2: 3 rounds of reads, ~30s apart
        for rnd in range(3):
            if rnd:
                time.sleep(30)
            for bv in ALL:
                it = log["items"][bv]
                if not it.get("aid"):
                    it["reads"].append(None)
                    continue
                lans = read_lans(it["aid"], it["cid"])
                it["reads"].append(lans)
                time.sleep(0.6)
            save_log()
            print(f"round {rnd+1} done", flush=True)

        for bv in ALL:
            it = log["items"][bv]
            it["manual_found"] = any(r and is_manual(r) for r in it["reads"])
        save_log()

        # Phase 3: re-attach expected-subtitle videos with no manual track
        for bv, vid in EXPECTED_SUB.items():
            it = log["items"][bv]
            if it["manual_found"]:
                it["action"] = "none (already listed)"
                continue
            srt = WORK / vid / "full_bilingual_bili.srt"
            act = {"srt": str(srt), "srt_exists": srt.exists()}
            if not srt.exists():
                act["error"] = "local SRT missing"
                it["action"] = act
                exit_code = 2
                save_log()
                continue
            cues, code, body = attach(bv, it["cid"], srt)
            act.update({"cues": cues, "save_code": code, "save_body": body})
            if code == 79014:
                dur = it.get("duration")
                cues, code, body = attach(bv, it["cid"], srt, clamp_to=(dur - 0.05) if dur else None)
                act.update({"clamped_retry": True, "cues": cues, "save_code": code, "save_body": body})
            # re-verify: spaced reads, up to ~5 min (listing lag)
            vreads = []
            found = False
            for i in range(6):
                if i:
                    time.sleep(30)
                lans = read_lans(it["aid"], it["cid"])
                vreads.append(lans)
                if is_manual(lans):
                    found = True
                    break
            act["verify_reads"] = vreads
            act["verified_after"] = found
            it["action"] = act
            it["manual_found_after"] = found
            if not found:
                exit_code = 2
            save_log()
            print(f"re-attach {bv}: code={act.get('save_code')} verified={found}", flush=True)
            time.sleep(6)

        for bv in EXPECTED_NONE:
            it = log["items"][bv]
            it["action"] = "none (audit only)"
        save_log()
    except RiskStop as e:
        log["risk_stop"] = str(e)
        save_log()
        print(f"RISK STOP: {e}", flush=True)
        sys.exit(3)
    log["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    save_log()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
