#!/usr/bin/env python3
"""Batch-submit drafts as SELF-ONLY (is_only_self=1) via POST x/vu/web/add.

Route findings (2026-11-28): x/vupre/web/archive/add is 404 (gone); the live
submit endpoint is x/vu/web/add. It does NOT consume the draft, so after an
item verifies we delete its draft (the consumption step, mirroring the editor).
The add endpoint prepends the `source` URL to desc on storage, so the payload
desc must drop its leading "{source}\n" line or the stored desc shows the
YouTube link twice (same defect seen on the Western Mine archive).

Per item: draft/view -> payload (draft's own fields, id=draft_id,
is_only_self=1, desc first line stripped) -> POST x/vu/web/add -> verify via
x/web/archives arc_audits (is_only_self, state, title, tid, cover, desc,
cid_list) + anonymous public view must NOT return code 0 -> optional subtitle
attach (dm/subtitle draft/save) + verify listing -> delete the draft.
Hard-aborts on: privacy not confirmable, subtitle verify failure, HTTP 429 /
risk-control signals, or any ambiguous submit outcome.
Progress is written to submit_batch_log.json next to this script.
"""
import json, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work"
LOG_PATH = BASE / "submit_batch_log.json"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]

# queue_no -> (draft_id, video_id, has_subtitle)
ITEMS = {
    1: (4156464, "Nf2c7FNOg5M", False), 2: (4156545, "gruqi0XqQLc", False),
    3: (4144742, "2Iq0B9-JhWU", False), 4: (4156716, "2wCD7UXScy0", False),
    5: (4156912, "HDQxQLsNXws", False), 6: (4156950, "R7Mg_MGMraU", False),
    7: (4157077, "86AHY-usjy8", False), 8: (4157210, "2W1Cu9JuZJ8", False),
    9: (4145068, "ENOrcDZWzuw", True), 10: (4157416, "Ai9iKU9FpYI", False),
    11: (4144750, "m8vlxJQ-GFU", False), 12: (4144270, "WPBJocFTGSA", True),
    13: (4157475, "-ZazHiPIQbw", False), 14: (4157629, "YQbfacmepyw", False),
    15: (4159131, "dPYETCDVpV8", True), 16: (4159273, "NCE5K-y7olc", False),
    17: (4159390, "WTBN9a_PEI0", False), 18: (4159678, "VDLAagJI41w", True),
    19: (4159791, "o8ab2LrkMg0", True), 20: (4159836, "SEN04MQFVAY", False),
    21: (4161459, "WxMXwWA5kck", False), 22: (4161785, "vAltX8cjlas", False),
    23: (4161955, "QaFWQCkmv0I", False), 24: (4162276, "wOqyBjAkY3M", False),
    25: (4162686, "zCobea2mB7w", True), 26: (4162911, "eQs2EzWtRWA", True),
    27: (4143948, "Zu2E9kQDFDg", True), 28: (4163016, "_JyPgAUN97I", True),
    29: (4163194, "zO9phrcqzqE", True), 30: (4163687, "DuB5FknPV6g", True),
}

DROP_FIELDS = {"mid"}  # server-owned; everything else mirrors the draft struct


def make_session(with_cookies=True):
    s = requests.Session()
    if with_cookies:
        s.cookies.update(cookies)
    s.headers.update(UA)
    return s


def load_log():
    if LOG_PATH.exists():
        return json.loads(LOG_PATH.read_text())
    return {}


def save_log(log):
    LOG_PATH.write_text(json.dumps(log, ensure_ascii=False, indent=1))


def risk_signal(resp):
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
    for kw in ("频繁", "风控", "风险", "验证码", "too many", "rate"):
        if kw in msg.lower():
            return f"risk keyword in message: {msg}"
    return None


class Abort(Exception):
    pass


def draft_view(s, did):
    r = s.get("https://member.bilibili.com/x/vupre/web/draft/view", params={"id": did}, timeout=30)
    d = r.json().get("data") or {}
    if not d:
        raise Abort(f"draft/view empty for {did}: {r.text[:200]}")
    return d


def draft_ids(s):
    r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
    return {d["id"] for d in (r.json().get("data") or [])}


def find_archive(s, aid, tries=4):
    """Locate the archive record in the upload-manager list (arc_audits)."""
    for attempt in range(tries):
        r = s.get("https://member.bilibili.com/x/web/archives",
                  params={"pn": 1, "ps": 50, "status": "all"}, timeout=30)
        data = r.json().get("data") or {}
        for entry in data.get("arc_audits") or []:
            a = entry.get("Archive") or {}
            if a.get("aid") == aid:
                return a, entry
        time.sleep(4)
    return None, None


def anon_view(bvid):
    s = make_session(with_cookies=False)
    r = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": bvid}, timeout=30)
    try:
        j = r.json()
    except Exception:
        return {"http": r.status_code, "raw": r.text[:200]}
    return {"http": r.status_code, "code": j.get("code"), "message": j.get("message")}


def parse_srt(path):
    import re
    text = Path(path).read_text(encoding="utf-8-sig")
    blocks = re.split(r"\n\s*\n", text.strip())
    body = []
    for b in blocks:
        lines = [l for l in b.strip().splitlines() if l.strip()]
        if len(lines) < 2:
            continue
        m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", lines[1])
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        content = "\n".join(lines[2:])
        body.append({"from": round(start, 3), "to": round(end, 3), "sid": len(body) + 1, "content": content})
    return {"font_size": 0.4, "font_color": "#FFFFFF", "background_alpha": 0.5,
            "background_color": "#000000", "Stroke": "none", "body": body}


def attach_subtitle(s, srt_path, cid):
    payload = parse_srt(srt_path)
    form = {"type": 1, "oid": cid, "lan": "zh-CN",
            "data": json.dumps(payload, ensure_ascii=False),
            "submit": "true", "sign": "false", "csrf": CSRF, "csrf_token": CSRF}
    r = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, timeout=60)
    sig = risk_signal(r)
    if sig:
        raise Abort(f"subtitle save risk signal: {sig}")
    return len(payload["body"]), r.status_code, r.text[:400]


def subtitle_listed(s, aid, cid):
    """Return (listed: bool, evidence: str). Checks draft/list then player v2."""
    ev = []
    try:
        r = s.get("https://api.bilibili.com/x/v2/dm/subtitle/draft/list",
                  params={"oid": cid, "type": 1}, timeout=30)
        j = r.json()
        ev.append(f"draft/list code={j.get('code')} data={json.dumps(j.get('data'), ensure_ascii=False)[:300]}")
        data = j.get("data") or []
        if isinstance(data, dict):
            data = data.get("subtitles") or data.get("list") or []
        for it in data:
            if isinstance(it, dict) and "zh" in str(it.get("lan")):
                return True, " | ".join(ev)
    except Exception as e:
        ev.append(f"draft/list error {type(e).__name__}")
    try:
        r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": aid, "cid": cid}, timeout=30)
        j = r.json()
        subs = ((j.get("data") or {}).get("subtitle") or {}).get("subtitles") or []
        ev.append(f"player/v2 subtitles={json.dumps(subs, ensure_ascii=False)[:300]}")
        for it in subs:
            if it.get("lan") == "zh-CN":
                return True, " | ".join(ev)
    except Exception as e:
        ev.append(f"player/v2 error {type(e).__name__}")
    return False, " | ".join(ev)


def delete_draft(s, did):
    r = s.post("https://member.bilibili.com/x/vupre/web/draft/delete",
               data={"id": did, "csrf": CSRF}, timeout=30)
    try:
        return r.json().get("code") == 0
    except Exception:
        return False


def submit_one(s, qno):
    did, vid, has_sub = ITEMS[qno]
    rec = {"queue": qno, "draft_id": did, "video_id": vid, "has_subtitle": has_sub}
    d = draft_view(s, did)
    rec["draft_title"] = d.get("title")
    rec["draft_cover"] = d.get("cover")
    yt = f"https://youtu.be/{vid}"
    source = d.get("source") or yt
    payload = {k: v for k, v in d.items() if k not in DROP_FIELDS}
    payload["id"] = did
    payload["is_only_self"] = 1
    # add endpoint prepends "{source}\n" to desc on storage; drop our leading copy
    desc = d.get("desc") or ""
    if desc.startswith(source + "\n"):
        payload["desc"] = desc[len(source) + 1:]
    try:
        r = s.post("https://member.bilibili.com/x/vu/web/add",
                   params={"t": int(time.time() * 1000), "csrf": CSRF}, json=payload, timeout=120)
    except requests.RequestException as e:
        time.sleep(5)
        still = did in draft_ids(s)
        raise Abort(f"queue {qno}: archive add raised {type(e).__name__}; draft still present={still}. "
                    "Outcome ambiguous - manual check required, NOT retried.")
    sig = risk_signal(r)
    if sig:
        raise Abort(f"queue {qno}: risk signal on submit: {sig} | body: {r.text[:300]}")
    try:
        j = r.json()
    except Exception:
        raise Abort(f"queue {qno}: add non-JSON response HTTP {r.status_code}: {r.text[:300]}")
    rec["submit_http"] = r.status_code
    rec["submit_code"] = j.get("code")
    rec["submit_message"] = j.get("message")
    if j.get("code") != 0:
        raise Abort(f"queue {qno}: add failed code={j.get('code')} msg={j.get('message')} body={r.text[:400]}")
    data = j.get("data") or {}
    aid = data.get("aid"); bvid = data.get("bvid")
    rec["aid"] = aid; rec["bvid"] = bvid
    print(f"[q{qno}] submitted -> aid={aid} bvid={bvid}", flush=True)
    time.sleep(4)
    a, entry = find_archive(s, aid)
    if not a:
        raise Abort(f"queue {qno}: archive {aid} not found in upload-manager list after submit")
    rec["archive_title"] = a.get("title")
    rec["archive_tid"] = a.get("tid")
    rec["archive_cover"] = a.get("cover")
    rec["archive_is_only_self"] = a.get("is_only_self")
    rec["archive_state"] = a.get("state")
    rec["archive_state_desc"] = a.get("state_desc")
    rec["archive_desc_link_count"] = (a.get("desc") or "").count(yt)
    cid_list = entry.get("cid_list") or []
    rec["archive_cid"] = cid_list[0] if cid_list else None
    if a.get("is_only_self") != 1:
        raise Abort(f"queue {qno}: PRIVACY GATE FAIL - archive is_only_self={a.get('is_only_self')} "
                    f"(aid={aid} bvid={bvid} state={a.get('state')}). STOPPING RUN.")
    anon = anon_view(bvid)
    rec["anon_view"] = anon
    if anon.get("code") == 0:
        raise Abort(f"queue {qno}: PRIVACY GATE FAIL - anonymous public view returned code 0 for {bvid}. STOPPING RUN.")
    rec["private_confirmed"] = True
    print(f"[q{qno}] verified private: is_only_self=1 state={rec['archive_state']} ({rec['archive_state_desc']}) "
          f"anon_code={anon.get('code')} desc_link_count={rec['archive_desc_link_count']} cid={rec['archive_cid']}", flush=True)
    if has_sub:
        srt = WORK / vid / "full_bilingual_bili.srt"
        cues, http, body = attach_subtitle(s, srt, rec["archive_cid"])
        rec["subtitle_cues"] = cues
        rec["subtitle_save_http"] = http
        rec["subtitle_save_body"] = body
        print(f"[q{qno}] subtitle save: cues={cues} http={http} body={body[:160]}", flush=True)
        time.sleep(4)
        listed, ev = subtitle_listed(s, aid, rec["archive_cid"])
        rec["subtitle_listed"] = listed
        rec["subtitle_evidence"] = ev
        if not listed:
            raise Abort(f"queue {qno}: SUBTITLE GATE FAIL - save returned but subtitle not listed. "
                        f"Evidence: {ev} | save body: {body[:300]}. PAUSING BATCH.")
        print(f"[q{qno}] subtitle verified listed", flush=True)
    # consumption step: remove the now-submitted draft (mirrors the editor flow)
    rec["draft_deleted"] = delete_draft(s, did)
    rec["draft_still_present"] = did in draft_ids(s)
    rec["status"] = "ok"
    return rec


def main():
    qnos = [int(x) for x in sys.argv[1:]]
    s = make_session()
    log = load_log()
    for i, qno in enumerate(qnos):
        if str(qno) in log and log[str(qno)].get("status") == "ok":
            print(f"[q{qno}] already done in a previous run, skipping", flush=True)
            continue
        try:
            rec = submit_one(s, qno)
        except Abort as e:
            print("ABORT:", e, flush=True)
            log.setdefault("aborts", []).append({"queue": qno, "reason": str(e), "at": time.strftime("%F %T")})
            save_log(log)
            sys.exit(2)
        log[str(qno)] = rec
        save_log(log)
        if i < len(qnos) - 1:
            print(f"[q{qno}] done; pacing pause 65s", flush=True)
            time.sleep(65)
    print("ALL REQUESTED ITEMS DONE", flush=True)


if __name__ == "__main__":
    main()
