#!/usr/bin/env python3
"""Fix the duplicated YouTube link in queue #1's description (aid 117693361494705,
BV1ZR1TzmEjg, 「方舟生存飞升 孤岛基地建造教程」).

Background (verified, no guessing):
- x/vu/web/add prepends "{source}\\n" to desc on storage. #1 was submitted with
  the pre-fix payload, so its stored desc has the link twice. Submit log
  (submit_batch_log.json, q1) records archive_desc_link_count=2.
- Read-only probe 2026-11-29 09:01 (fix_probe_archives.json) shows the exact
  stored desc:
      "https://youtu.be/Nf2c7FNOg5M\\nhttps://youtu.be/Nf2c7FNOg5M\\n\\n搜YunQ加入服务器，…"
  The correct house desc drops the duplicated first line, matching #9's stored
  shape (link, blank line, YunQ promo):
      "https://youtu.be/Nf2c7FNOg5M\\n\\n搜YunQ加入服务器，开启你的欢乐方舟生存飞升之旅吧！…QQ群：427329537"
- Final verify 2026-11-29 09:07 (fix_20261129_log.json) confirms the duplicate
  is STILL there: "q1_desc_link_count_unchanged": 2. Nothing else about #1
  changed in that fix run (is_only_self still 1, still in season 5279352).

Usage:
  python3 fix_desc_q1.py        -> probe only (read-only): fetch the live
                                   archive record, print current vs corrected
                                   desc, assert the duplicate shape. No writes.
  python3 fix_desc_q1.py edit   -> probe assertions, then POST x/vu/web/edit
                                   with the corrected desc, then re-read and
                                   verify link count == 1 and title/tid/tag/
                                   cover/is_only_self unchanged.

EDIT-ROUTE CAVEAT (read this before running `edit`): x/vu/web/edit is the
route named in published_private_inventory_20261128.md, but no edit has ever
been attempted against it, so the payload shape below is INFERRED from the
verified x/vu/web/add call (same JSON-payload family, csrf as query param,
fields mirrored from the live archive record) — it is NOT yet verified live.
First `edit` run must be watched: if the endpoint rejects the shape (non-0
code), do NOT retry blindly; log the response and fall back to the editor UI,
where LO can paste the corrected desc in ~30 seconds. The re-read verify is
authoritative either way. Privacy guard: the edit must not change
is_only_self (must stay 1) or the cover/title/tid/tag.
"""
import json, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
LOG_PATH = BASE / "fix_desc_q1_log.json"

AID = 117693361494705
BVID = "BV1ZR1TzmEjg"
SOURCE = "https://youtu.be/Nf2c7FNOg5M"

s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)


def risk_signal(resp):
    if resp.status_code == 429:
        return "HTTP 429"
    try:
        j = resp.json()
    except Exception:
        return None
    code = j.get("code")
    msg = str(j.get("message") or j.get("msg") or "")
    if code in (-412, -509, 21070):
        return f"risk code {code}: {msg}"
    for kw in ("频繁", "风控", "风险", "验证码"):
        if kw in msg:
            return f"risk keyword: {msg}"
    return None


def find_archive(aid):
    for pn in range(1, 6):
        r = s.get("https://member.bilibili.com/x/web/archives",
                  params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
        sig = risk_signal(r)
        if sig:
            raise SystemExit(f"RISK STOP on archives read: {sig}")
        j = r.json()
        for entry in (j.get("data") or {}).get("arc_audits") or []:
            a = entry.get("Archive") or {}
            if a.get("aid") == aid:
                return a, entry
    return None, None


def corrected_desc(desc, source):
    """Drop exactly one duplicated leading '{source}\\n' line; nothing else."""
    prefix = source + "\n"
    if not desc.startswith(prefix + prefix):
        return None
    return desc[len(prefix):]


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "probe"
    log = json.loads(LOG_PATH.read_text()) if LOG_PATH.exists() else {}
    a, entry = find_archive(AID)
    if not a:
        print("archive not found in upload-manager list"); return
    desc = a.get("desc") or ""
    print("current desc:", repr(desc))
    print("link count:", desc.count(SOURCE),
          "| title:", a.get("title"), "| tid:", a.get("tid"),
          "| is_only_self:", a.get("is_only_self"), "| state:", a.get("state"))
    fixed = corrected_desc(desc, SOURCE)
    if fixed is None:
        print("NO DUPLICATE SHAPE: desc does not start with two identical source lines — nothing to fix.")
        log["probe"] = {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "desc": desc, "action": "no-op, shape absent"}
        LOG_PATH.write_text(json.dumps(log, ensure_ascii=False, indent=1))
        return
    print("corrected desc:", repr(fixed))
    assert fixed.count(SOURCE) == 1, "corrected desc must contain the link exactly once"
    assert fixed.startswith(SOURCE + "\n\n"), "corrected desc must keep link + blank line + promo shape"
    log["probe"] = {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "before": desc, "after": fixed,
                    "title_before": a.get("title"), "tid_before": a.get("tid"),
                    "tag_before": a.get("tag"), "cover_before": a.get("cover"),
                    "is_only_self_before": a.get("is_only_self")}
    if mode != "edit":
        print("PROBE ONLY — no write made. Run with `edit` to apply.")
        LOG_PATH.write_text(json.dumps(log, ensure_ascii=False, indent=1))
        return
    # Edit payload: fields mirrored from the live archive record (same family
    # as the verified x/vu/web/add JSON payload). Shape UNVERIFIED — see header.
    payload = {"aid": AID, "bvid": BVID, "title": a.get("title"), "tid": a.get("tid"),
               "desc": fixed, "tag": a.get("tag"), "cover": a.get("cover"),
               "copyright": a.get("copyright"), "no_reprint": a.get("no_reprint"),
               "source": a.get("source") or SOURCE}
    r = s.post("https://member.bilibili.com/x/vu/web/edit",
               params={"t": int(time.time() * 1000), "csrf": CSRF},
               json=payload, timeout=60)
    sig = risk_signal(r)
    print("edit resp:", r.status_code, r.text[:400])
    if sig:
        log["edit"] = {"error": f"RISK STOP: {sig}", "body": r.text[:400]}
        LOG_PATH.write_text(json.dumps(log, ensure_ascii=False, indent=1))
        raise SystemExit(f"RISK STOP on edit: {sig}")
    try:
        j = r.json()
    except Exception:
        log["edit"] = {"error": "non-JSON edit response", "body": r.text[:400]}
        LOG_PATH.write_text(json.dumps(log, ensure_ascii=False, indent=1))
        print("Edit returned non-JSON — verify by re-read, do not retry blindly.")
        return
    log["edit"] = {"http": r.status_code, "code": j.get("code"), "message": j.get("message")}
    if j.get("code") != 0:
        LOG_PATH.write_text(json.dumps(log, ensure_ascii=False, indent=1))
        print("Edit rejected (code != 0) — payload shape may be wrong; fall back to editor UI.")
        return
    time.sleep(4)
    a2, _ = find_archive(AID)
    desc2 = (a2 or {}).get("desc") or ""
    ok = (desc2.count(SOURCE) == 1 and desc2 == fixed
          and a2.get("title") == a.get("title") and a2.get("tid") == a.get("tid")
          and a2.get("tag") == a.get("tag") and a2.get("cover") == a.get("cover")
          and a2.get("is_only_self") == 1)
    log["verify"] = {"desc_after": desc2, "link_count": desc2.count(SOURCE),
                     "is_only_self": a2.get("is_only_self"), "verified": ok}
    LOG_PATH.write_text(json.dumps(log, ensure_ascii=False, indent=1))
    print("VERIFY:", "PASS — link appears once, title/tid/tag/cover/privacy unchanged"
          if ok else f"FAIL — re-read desc: {desc2!r}")


if __name__ == "__main__":
    main()
