#!/usr/bin/env python3
"""Upload a video to Bilibili via the web (upos) API and save it as a DRAFT.

Usage: bili_upload_draft.py <video_path>
Reads cookies from bili_cookies.json (see bili_login.py).
Never submits: the only write calls are preupload/chunk/complete and
POST /x/vupre/web/draft/add. Verification via GET /x/vupre/web/draft/list.
"""
import json
import os
import sys
import time
from pathlib import Path

import requests

BASE = Path(__file__).resolve().parent
LOG = BASE / "upload_log.json"

TITLE = "方舟生存飞升 西部矿场建造教程"
DESC = (
    "https://youtu.be/9oPHQyZdDSs\n\n"
    "搜YunQ加入服务器，开启你的欢乐方舟生存飞升之旅吧！和志同道合的小伙伴一起，"
    "尽情享受游戏的乐趣。我们的QQ群：427329537"
)
TAGS = "建筑,教程,方舟生存飞升,飞升,方舟"
SOURCE = "https://youtu.be/9oPHQyZdDSs"
TID = 65  # 游戏 > 网络游戏

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Referer": "https://member.bilibili.com/platform/upload/video/frame",
}

log = {}


def save_log():
    LOG.write_text(json.dumps(log, ensure_ascii=False, indent=1))


def main():
    path = Path(sys.argv[1])
    size = path.stat().st_size
    cookies = json.loads((BASE / "bili_cookies.json").read_text())
    csrf = cookies["bili_jct"]
    s = requests.Session()
    s.cookies.update(cookies)
    s.headers.update(UA)

    # 1) preupload
    r = s.get(
        "https://member.bilibili.com/preupload",
        params={
            "name": path.name,
            "r": "upos",
            "profile": "ugcupos/bup",
            "ssl": 0,
            "version": "2.14.0",
            "build": 2140000,
            "size": size,
        },
        timeout=60,
    )
    bucket = r.json()
    log["preupload"] = bucket
    save_log()
    assert bucket.get("OK") == 1, f"preupload failed: {bucket}"
    endpoint = bucket["endpoint"]
    auth = bucket["auth"]
    upos_uri = bucket["upos_uri"]
    biz_id = bucket["biz_id"]
    chunk_size = int(bucket["chunk_size"])
    url = f"https:{endpoint}/{upos_uri.replace('upos://', '')}"
    print("preupload ok, endpoint:", endpoint, "chunk_size:", chunk_size)

    # 2) get upload id
    r = s.post(f"{url}?uploads&output=json", headers={"X-Upos-Auth": auth}, timeout=60)
    up = r.json()
    upload_id = up.get("upload_id") or up.get("uploadId")
    log["upload_id_resp"] = up
    save_log()
    assert upload_id, f"no upload id: {up}"
    print("upload_id ok")

    # 3) upload chunks
    chunks = (size + chunk_size - 1) // chunk_size
    parts = []
    with open(path, "rb") as f:
        for i in range(chunks):
            data = f.read(chunk_size)
            start = i * chunk_size
            params = {
                "uploadId": upload_id,
                "chunks": chunks,
                "total": size,
                "chunk": i,
                "size": len(data),
                "partNumber": i + 1,
                "start": start,
                "end": start + len(data),
            }
            for attempt in range(3):
                try:
                    r = s.put(url, params=params, data=data,
                              headers={"X-Upos-Auth": auth}, timeout=300)
                    r.raise_for_status()
                    break
                except requests.RequestException as e:
                    if attempt == 2:
                        raise
                    print(f"chunk {i+1} retry after {e}")
                    time.sleep(3)
            parts.append({"partNumber": i + 1, "eTag": "etag"})
            print(f"chunk {i+1}/{chunks} ok")
    log["chunks"] = chunks
    save_log()

    # 4) complete
    r = s.post(
        url,
        params={
            "name": path.name,
            "uploadId": upload_id,
            "biz_id": biz_id,
            "output": "json",
            "profile": "ugcupos/bup",
        },
        json={"parts": parts},
        headers={"X-Upos-Auth": auth},
        timeout=60,
    )
    comp = r.json()
    log["complete"] = comp
    save_log()
    assert comp.get("OK") == 1, f"complete failed: {comp}"
    filename = os.path.splitext(upos_uri.rsplit("/", 1)[-1])[0]
    print("complete ok, video filename:", filename)

    # 5) save draft
    studio = {
        "copyright": 2,
        "source": SOURCE,
        "tid": TID,
        "cover": "",
        "title": TITLE,
        "desc_format_id": 0,
        "desc": DESC,
        "dynamic": "",
        "subtitle": {"open": 0, "lan": ""},
        "tag": TAGS,
        "videos": [{"title": None, "filename": filename, "desc": ""}],
        "interactive": 0,
        "dolby": 0,
        "lossless_music": 0,
        "no_reprint": 0,
        "charging_pay": 0,
        "open_subtitle": False,
    }
    ts = int(time.time() * 1000)
    r = s.post(
        "https://member.bilibili.com/x/vupre/web/draft/add",
        params={"t": ts, "csrf": csrf},
        json=studio,
        timeout=60,
    )
    try:
        draft_resp = r.json()
    except ValueError:
        draft_resp = {"http_status": r.status_code, "text": r.text[:500]}
    log["draft_add"] = draft_resp
    save_log()
    print("draft/add ->", json.dumps(draft_resp, ensure_ascii=False)[:500])

    # 6) verify draft box
    r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=60)
    dl = r.json()
    log["draft_list_after"] = dl
    save_log()
    print("draft/list ->", json.dumps(dl, ensure_ascii=False)[:800])


if __name__ == "__main__":
    main()
