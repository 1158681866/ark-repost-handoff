#!/usr/bin/env python3
"""Upload the full video via the web (ugcfx) flow and point the draft at it.

Tries draft/update on the existing draft first; falls back to draft/add
(and then deletes the old clip draft). Progress goes to stdout (log file).
"""
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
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
EXISTING_DRAFT_ID = 4139397
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Referer": "https://member.bilibili.com/york/videoup?new",
    "Origin": "https://member.bilibili.com",
}

cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]


def make_session():
    s = requests.Session()
    s.cookies.update(cookies)
    s.headers.update(UA)
    return s


def main():
    path = Path(sys.argv[1])
    size = path.stat().st_size
    s = make_session()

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
    auth = b["auth"]
    url = f"https:{b['endpoint']}/{b['upos_uri'].replace('upos://', '')}"
    filename = b["upos_uri"].rsplit("/", 1)[-1].rsplit(".", 1)[0]
    print(f"[{time.strftime('%H:%M:%S')}] preupload ok biz_id={biz_id} filename={filename} size={size}", flush=True)

    r = s.post(
        f"{url}?uploads&output=json",
        params={"profile": "ugcfx/bup", "filesize": size,
                "partsize": chunk_size, "biz_id": biz_id},
        headers={"X-Upos-Auth": auth}, timeout=60,
    )
    up = r.json()
    uid = up.get("upload_id") or up.get("uploadId")
    assert uid, f"init failed: {up}"
    print(f"[{time.strftime('%H:%M:%S')}] session ok", flush=True)

    chunks = (size + chunk_size - 1) // chunk_size
    done = [0]
    lock = threading.Lock()
    t0 = time.time()

    def put_chunk(i):
        start = i * chunk_size
        length = min(chunk_size, size - start)
        with open(path, "rb") as f:
            f.seek(start)
            data = f.read(length)
        params = {
            "uploadId": uid, "chunks": chunks, "total": size, "chunk": i,
            "size": length, "partNumber": i + 1, "start": start,
            "end": start + length,
        }
        sess = make_session()
        for attempt in range(4):
            try:
                resp = sess.put(url, params=params, data=data,
                                headers={"X-Upos-Auth": auth}, timeout=600)
                resp.raise_for_status()
                break
            except requests.RequestException as e:
                if attempt == 3:
                    raise
                print(f"chunk {i+1} retry {attempt+1}: {e}", flush=True)
                time.sleep(3)
        with lock:
            done[0] += 1
            if done[0] % 10 == 0 or done[0] == chunks:
                el = time.time() - t0
                print(f"[{time.strftime('%H:%M:%S')}] chunks {done[0]}/{chunks} "
                      f"({el:.0f}s elapsed)", flush=True)
        return {"partNumber": i + 1, "eTag": "etag"}

    with ThreadPoolExecutor(max_workers=4) as ex:
        parts = list(ex.map(put_chunk, range(chunks)))
    print(f"[{time.strftime('%H:%M:%S')}] all chunks done in {time.time()-t0:.0f}s", flush=True)

    r = s.post(
        url,
        params={"name": path.name, "uploadId": uid, "biz_id": biz_id,
                "output": "json", "profile": "ugcfx/bup"},
        json={"parts": parts}, headers={"X-Upos-Auth": auth}, timeout=120,
    )
    print("complete ->", r.status_code, r.text[:250], flush=True)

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

    # try updating the existing clip draft first
    upd = dict(payload)
    upd["id"] = EXISTING_DRAFT_ID
    r = s.post(
        "https://member.bilibili.com/x/vupre/web/draft/update",
        params={"t": int(time.time() * 1000), "csrf": CSRF},
        json=upd, timeout=60,
    )
    print("draft/update ->", r.status_code, r.text[:250], flush=True)
    ok = False
    try:
        ok = r.json().get("code") == 0
    except ValueError:
        pass

    if not ok:
        r = s.post(
            "https://member.bilibili.com/x/vupre/web/draft/add",
            params={"t": int(time.time() * 1000), "csrf": CSRF},
            json=payload, timeout=60,
        )
        print("draft/add ->", r.status_code, r.text[:250], flush=True)
        r = s.post(
            "https://member.bilibili.com/x/vupre/web/draft/delete",
            data={"id": EXISTING_DRAFT_ID, "csrf": CSRF}, timeout=30,
        )
        print("old draft delete ->", r.text[:150], flush=True)

    r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
    print("draft/list ->", r.text[:700], flush=True)
    (BASE / "full_upload_result.json").write_text(r.text)


if __name__ == "__main__":
    main()
