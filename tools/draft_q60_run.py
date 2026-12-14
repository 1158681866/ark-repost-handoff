#!/usr/bin/env python3
"""Tutorial #60 rcpc_6uozIM draft-only prep: fresh ugcfx upload -> draft/add -> verify.
Config-driven (tag/season from draft_config.json). Never submits."""
import json, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
WORK = BASE.parent / "work" / "rcpc_6uozIM"
cfg = json.loads((WORK / "draft_config.json").read_text())
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
DESC = (f"https://youtu.be/{cfg['yt_id']}\n\n"
        "搜YunQ加入服务器，开启你的欢乐方舟生存飞升之旅吧！和志同道合的小伙伴一起，"
        "尽情享受游戏的乐趣。我们的QQ群：427329537")
assert DESC.count(cfg['yt_id']) == 1

def make_session():
    s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA); return s

def main():
    path = Path(cfg['path']); size = path.stat().st_size
    s = make_session()
    # draft box guard
    dl = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30).json()
    drafts = dl.get('data') or []
    print(f"draft box: {len(drafts)}", flush=True)
    mine = [d for d in drafts if d.get('title') == cfg['title']]
    if mine:
        print("EXISTING draft for title:", json.dumps(mine, ensure_ascii=False)[:500], flush=True)
        return
    r = s.get("https://member.bilibili.com/preupload",
              params={"name": path.name, "r": "upos", "profile": "ugcfx/bup", "ssl": 0,
                      "version": "2.14.0.0", "build": 2140000, "size": size, "webVersion": "2.14.0"}, timeout=60)
    b = r.json(); assert b.get("OK") == 1, f"preupload failed: {b}"
    biz_id = b["biz_id"]; chunk_size = int(b["chunk_size"]); auth = b["auth"]
    url = f"https:{b['endpoint']}/{b['upos_uri'].replace('upos://', '')}"
    filename = b["upos_uri"].rsplit("/", 1)[-1].rsplit(".", 1)[0]
    print(f"[{time.strftime('%H:%M:%S')}] preupload ok biz_id={biz_id} filename={filename} size={size}", flush=True)
    r = s.post(f"{url}?uploads&output=json",
               params={"profile": "ugcfx/bup", "filesize": size, "partsize": chunk_size, "biz_id": biz_id},
               headers={"X-Upos-Auth": auth}, timeout=60)
    up = r.json(); uid = up.get("upload_id") or up.get("uploadId"); assert uid, f"init failed: {up}"
    print(f"[{time.strftime('%H:%M:%S')}] session ok", flush=True)
    chunks = (size + chunk_size - 1) // chunk_size
    done = [0]; lock = threading.Lock(); t0 = time.time()
    def put_chunk(i):
        start = i * chunk_size
        with open(path, "rb") as f:
            f.seek(start); data = f.read(chunk_size)
        params = {"uploadId": uid, "chunks": chunks, "total": size, "chunk": i,
                  "size": len(data), "partNumber": i + 1, "start": start, "end": start + len(data)}
        ws = make_session()
        for attempt in range(4):
            try:
                r = ws.put(url, params=params, data=data, headers={"X-Upos-Auth": auth}, timeout=300)
                r.raise_for_status(); break
            except requests.RequestException as e:
                if attempt == 3: raise
                print("chunk retry", i, e, flush=True); time.sleep(3)
        with lock:
            done[0] += 1
            if done[0] % 25 == 0 or done[0] == chunks:
                print(f"[{time.strftime('%H:%M:%S')}] chunk {done[0]}/{chunks} ({time.time()-t0:.0f}s)", flush=True)
        return {"partNumber": i + 1, "eTag": "etag"}
    with ThreadPoolExecutor(max_workers=6) as ex:
        parts = list(ex.map(put_chunk, range(chunks)))
    r = s.post(url, params={"name": path.name, "uploadId": uid, "biz_id": biz_id, "output": "json", "profile": "ugcfx/bup"},
               json={"parts": parts}, headers={"X-Upos-Auth": auth}, timeout=60)
    print("complete ->", r.status_code, r.text[:300], flush=True)
    (WORK / "upload_result.json").write_text(json.dumps(
        {"biz_id": biz_id, "filename": filename, "size": size,
         "complete_status": r.status_code, "complete_text": r.text[:500]}, ensure_ascii=False))
    payload = {
        "title": cfg['title'], "copyright": 2, "source": f"https://youtu.be/{cfg['yt_id']}",
        "tid": 65, "tag": cfg['tag'], "desc": DESC,
        "dynamic": "", "recreate": -1,
        "videos": [{"filename": filename, "title": cfg['title'], "desc": "", "cid": biz_id,
                    "is_4k": False, "is_8k": False, "is_hdr": False}],
        "act_reserve_create": 0, "act_reserve_create_title": "", "no_disturbance": 0,
        "is_only_self": 0, "space_hidden": 2, "watermark": {"state": 0},
        "subtitle": {"open": 0, "lan": ""}, "no_reprint": 0,
        "cover": cfg['cover'], "cover43": cfg['cover'], "ai_cover": 0, "is_ab_cover": 0,
        "ab_cover_info": None, "topic_name": "", "topic_from": "", "season_id": cfg['season_id'],
    }
    r = s.post("https://member.bilibili.com/x/vupre/web/draft/add",
               params={"t": int(time.time() * 1000), "csrf": CSRF}, json=payload, timeout=60)
    print("draft/add ->", r.status_code, r.text[:400], flush=True)
    time.sleep(3)
    dl = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30).json().get('data') or []
    mine = [d for d in dl if d.get('title') == cfg['title']]
    print("my drafts:", json.dumps(mine, ensure_ascii=False)[:600], flush=True)
    if mine:
        did = mine[0]['id']
        v = s.get("https://member.bilibili.com/x/vupre/web/draft/view", params={"id": did}, timeout=30).json()['data']
        print("VERIFY draft", did, "| title:", v.get('title'), "| tid:", v.get('tid'),
              "| season_id:", v.get('season_id'), "| tag:", v.get('tag'),
              "| cover:", str(v.get('cover'))[:100], "| validate:", mine[0].get('validate'), flush=True)
        print("desc:", repr(v.get('desc')), flush=True)
        if mine[0].get('validate') and v.get('tid') == 65 and v.get('season_id') == cfg['season_id']:
            (WORK / "draft_id.txt").write_text(str(did) + "\n")
            print("DRAFT_OK", did, flush=True)
        else:
            print("DRAFT_VERIFY_FAIL", flush=True)

if __name__ == "__main__":
    main()
