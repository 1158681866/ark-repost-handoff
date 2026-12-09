#!/usr/bin/env python3
"""Re-attach bilingual subtitles for the 11 videos whose attach failed with
79022 while in review (now public). Uses the proven difyz9 shape from
publish_one_20261204.attach_subtitle: form includes bvid, BCC items carry
location: 2, lan "zh".

Usage: subtitle_reattach_20261204.py <video_id:bvid> [<video_id:bvid> ...]
Appends per-item records to subtitle_reattach_20261204_log.json.
Exit codes: 0 all verified, 2 an item failed (79022 / not listed),
3 risk signal (stop everything).
"""
import json, re, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work"
LOG_PATH = BASE / "subtitle_reattach_20261204_log.json"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]

s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)


def load_log():
    if LOG_PATH.exists():
        try:
            return json.loads(LOG_PATH.read_text())
        except Exception:
            pass
    return {"items": []}


def save_log(log):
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


def parse_srt_bcc(path):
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
    return {"font_size": 0.4, "font_color": "#FFFFFF", "background_alpha": 0.5,
            "background_color": "#000000", "Stroke": "none", "body": body}


def resolve_aid_cid(bvid):
    r = s.get("https://api.bilibili.com/x/player/v2", params={"bvid": bvid}, timeout=30)
    sig = risk_of(r)
    if sig:
        raise RuntimeError(f"RISK resolving {bvid}: {sig}")
    d = r.json().get("data") or {}
    aid, cid = d.get("aid"), d.get("cid")
    if not aid or not cid:
        r2 = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": bvid}, timeout=30)
        sig = risk_of(r2)
        if sig:
            raise RuntimeError(f"RISK resolving {bvid} (view): {sig}")
        d2 = r2.json().get("data") or {}
        aid, cid = d2.get("aid"), d2.get("cid")
    return aid, cid


def subtitle_lans(aid, cid):
    try:
        r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": aid, "cid": cid}, timeout=30)
        j = r.json()
    except Exception:
        return []
    subs = ((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or []
    return [{"lan": x.get("lan"), "lan_doc": x.get("lan_doc")} for x in subs]


def attach(bvid, cid, srt_path):
    payload = parse_srt_bcc(srt_path)
    form = {"lan": "zh", "submit": "true", "csrf": CSRF, "sign": "false",
            "bvid": bvid, "type": "1", "oid": str(cid),
            "data": json.dumps(payload, ensure_ascii=False)}
    headers = {"Origin": "https://account.bilibili.com",
               "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={bvid}&cid={cid}"}
    r = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, headers=headers, timeout=90)
    sig = risk_of(r)
    if sig:
        raise RuntimeError(f"RISK on subtitle save {bvid}: {sig}")
    try:
        code = r.json().get("code")
    except Exception:
        code = None
    return len(payload["body"]), code, r.text[:300]


def main():
    pairs = []
    for a in sys.argv[1:]:
        vid, bvid = a.rsplit(":", 1)
        pairs.append((vid, bvid))
    log = load_log()
    exit_code = 0
    for idx, (vid, bvid) in enumerate(pairs):
        if idx:
            time.sleep(6)
        rec = {"video_id": vid, "bvid": bvid, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
        try:
            aid, cid = resolve_aid_cid(bvid)
            rec["aid"], rec["cid"] = aid, cid
            if not aid or not cid:
                rec["error"] = "could not resolve aid/cid"
                log["items"].append(rec); save_log(log)
                print(json.dumps(rec, ensure_ascii=False), flush=True)
                exit_code = 2
                continue
            srt = WORK / vid / "full_bilingual_bili.srt"
            cues, code, body = attach(bvid, cid, srt)
            rec["cues"] = cues
            rec["save_code"] = code
            rec["save_body"] = body
            reads = []
            verified = False
            for i in range(2):
                if i:
                    time.sleep(4)
                lans = subtitle_lans(aid, cid)
                reads.append(lans)
                if any((x.get("lan") or "").startswith("zh") for x in lans):
                    verified = True
            rec["verify_reads"] = reads
            rec["verified"] = verified
            if code != 0 or not verified:
                exit_code = 2
        except RuntimeError as e:
            rec["error"] = str(e)
            log["items"].append(rec); save_log(log)
            print(json.dumps(rec, ensure_ascii=False), flush=True)
            if "RISK" in str(e):
                sys.exit(3)
            exit_code = 2
            continue
        log["items"].append(rec); save_log(log)
        print(json.dumps(rec, ensure_ascii=False), flush=True)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
