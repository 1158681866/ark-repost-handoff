#!/usr/bin/env python3
"""Full web-flow attempt: ugcfx upload (with proper uploadsQuery) -> draft/add.

Usage: bili_ugcfx_draft.py <video_path>
Draft payload mirrors the videoup app: videos[0].cid = biz_id from preupload.
"""
import json
import sys
import time
from pathlib import Path

import requests

BASE = Path(__file__).resolve().parent
TITLE = "方舟生存飞升 西部矿场建造教程"
DESC = (
    "https://youtu.be/9oPHQyZdDSs\n\n"
    "搜YunQ加入服务器，开启你的欢乐方舟生存飞升之旅吧！和志同道合的小伙伴一起，"
    "尽情享受游戏的乐趣。我们的QQ群：427329537"
)
COVER = "http://i2.hdslb.com/bfs/archive/9b81247cccc92eeeb85c46df311dd016520f82bf.jpg"
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Referer": "https://member.bilibili.com/york/videoup?new",
    "Origin": "https://member.bilibili.com",
}


def main():
    path = Path(sys.argv[1])
    size = path.stat().st_size
    cookies = json.loads((BASE / "bili_cookies.json").read_text())
    csrf = cookies["bili_jct"]
    s = requests.Session()
    s.cookies.update(cookies)
    s.headers.update(UA)

    # 1) preupload (web profile)
    r = s.get(
        "https://member.bilibili.com/preupload",
        params={
            "name": path.name, "r": "upos", "profile": "ugcfx/bup", "ssl": 0,
            "version": "2.14.0.0", "build": 2140000, "size": size,
            "webVersion": "2.14.0",
        },
        timeout=60,
    )
    b = r.json()
    assert b.get("OK") == 1, f"preupload failed: {b}"
    biz_id = b["biz_id"]
    chunk_size = int(b["chunk_size"])
    url = f"https:{b['endpoint']}/{b['upos_uri'].replace('upos://', '')}"
    filename = b["upos_uri"].rsplit("/", 1)[-1].rsplit(".", 1)[0]
    print("preupload ok biz_id:", biz_id, "filename:", filename)

    # 2) init session with the app's uploadsQuery
    r = s.post(
        f"{url}?uploads&output=json",
        params={
            "profile": "ugcfx/bup",
            "filesize": size,
            "partsize": chunk_size,
            "biz_id": biz_id,
        },
        headers={"X-Upos-Auth": b["auth"]},
        timeout=60,
    )
    up = r.json()
    print("init ->", json.dumps(up)[:300])
    uid = up.get("upload_id") or up.get("uploadId")
    assert uid, "no upload id"

    # 3) chunks
    chunks = (size + chunk_size - 1) // chunk_size
    parts = []
    with open(path, "rb") as f:
        for i in range(chunks):
            data = f.read(chunk_size)
            start = i * chunk_size
            params = {
                "uploadId": uid, "chunks": chunks, "total": size, "chunk": i,
                "size": len(data), "partNumber": i + 1,
                "start": start, "end": start + len(data),
            }
            for attempt in range(3):
                try:
                    r = s.put(url, params=params, data=data,
                              headers={"X-Upos-Auth": b["auth"]}, timeout=300)
                    r.raise_for_status()
                    break
                except requests.RequestException as e:
                    if attempt == 2:
                        raise
                    print("chunk retry:", e)
                    time.sleep(3)
            parts.append({"partNumber": i + 1, "eTag": "etag"})
            print(f"chunk {i+1}/{chunks} ok")

    # 4) complete
    r = s.post(
        url,
        params={
            "name": path.name, "uploadId": uid, "biz_id": biz_id,
            "output": "json", "profile": "ugcfx/bup",
        },
        json={"parts": parts},
        headers={"X-Upos-Auth": b["auth"]},
        timeout=60,
    )
    print("complete ->", r.status_code, r.text[:300])

    # 5) draft/add (cid = biz_id, as the app has it at this stage)
    payload = {
        "title": TITLE, "copyright": 2, "source": "https://youtu.be/9oPHQyZdDSs",
        "tid": 65, "tag": "建筑,教程,方舟生存飞升,飞升,方舟", "desc": DESC,
        "dynamic": "", "recreate": -1,
        "videos": [{
            "filename": filename, "title": TITLE, "desc": "", "cid": biz_id,
            "is_4k": False, "is_8k": False, "is_hdr": False,
        }],
        "act_reserve_create": 0, "act_reserve_create_title": "", "no_disturbance": 0,
        "is_only_self": 0, "space_hidden": 2, "watermark": {"state": 0},
        "subtitle": {"open": 0, "lan": ""}, "no_reprint": 0,
        "cover": COVER, "cover43": COVER, "ai_cover": 0, "is_ab_cover": 0,
        "ab_cover_info": None, "topic_name": "", "topic_from": "",
    }
    r = s.post(
        "https://member.bilibili.com/x/vupre/web/draft/add",
        params={"t": int(time.time() * 1000), "csrf": csrf},
        json=payload, timeout=60,
    )
    print("draft/add ->", r.status_code, r.text[:400])

    r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
    print("draft/list ->", r.text[:800])


if __name__ == "__main__":
    main()
