#!/usr/bin/env python3
"""Inspect / delete a manual subtitle track.
Usage:
  subtitle_track_ops_20261205.py inspect <aid> <cid>
  subtitle_track_ops_20261205.py delete <aid> <bvid> <cid>
Never prints cookie values.
"""
import json, sys, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
                  "Referer": "https://member.bilibili.com/"})


def tracks(aid, cid):
    try:
        rr = s.get("https://api.bilibili.com/x/player/v2", params={"aid": aid, "cid": cid}, timeout=30).json()
        subs = ((rr.get("data") or {}).get("subtitle") or {}).get("subtitles") or []
        return [{"lan": x.get("lan"), "lan_doc": x.get("lan_doc"), "id": x.get("id")} for x in subs]
    except Exception as e:
        return [{"error": type(e).__name__}]


def archive_info(aid):
    for pn in range(1, 9):
        try:
            d = s.get("https://member.bilibili.com/x/web/archives",
                      params={"pn": pn, "ps": 50, "status": "all"}, timeout=30).json().get("data") or {}
        except Exception:
            return None
        for e in d.get("arc_audits") or []:
            a = e.get("Archive") or {}
            if a.get("aid") == aid:
                return {"aid": aid, "bvid": a.get("bvid"), "title": a.get("title"),
                        "state": a.get("state"), "is_only_self": (e.get("Video") or {}).get("is_only_self")
                        if isinstance(e.get("Video"), dict) else a.get("is_only_self"),
                        "raw_state": a.get("state_desc") or a.get("state_desc_v2")}
        if not (d.get("arc_audits")):
            break
    return None


def main():
    mode = sys.argv[1]
    if mode == "inspect":
        aid, cid = int(sys.argv[2]), int(sys.argv[3])
        print(json.dumps({"archive": archive_info(aid), "tracks": tracks(aid, cid)}, ensure_ascii=False, indent=1))
    elif mode == "delete":
        aid, bvid, cid = int(sys.argv[2]), sys.argv[3], int(sys.argv[4])
        print("before:", json.dumps(tracks(aid, cid), ensure_ascii=False))
        attempts = []
        for lan in ("zh-Hans", "zh"):
            form = {"type": "1", "oid": str(cid), "pid": str(aid), "lan": lan, "csrf": CSRF}
            headers = {"Origin": "https://account.bilibili.com",
                       "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={bvid}&cid={cid}"}
            try:
                r = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/delete",
                           data=form, headers=headers, timeout=60)
                try:
                    j = r.json()
                    attempts.append({"lan": lan, "http": r.status_code, "code": j.get("code"), "message": j.get("message")})
                except Exception:
                    attempts.append({"lan": lan, "http": r.status_code, "body": r.text[:200]})
            except Exception as e:
                attempts.append({"lan": lan, "error": type(e).__name__})
            time.sleep(3)
            cur = tracks(aid, cid)
            print(f"after lan={lan}:", json.dumps(cur, ensure_ascii=False))
            if not any(str(t.get("lan", "")).startswith("zh") and not str(t.get("lan", "")).startswith("ai") for t in cur if isinstance(t, dict)):
                break
        print(json.dumps({"attempts": attempts}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
