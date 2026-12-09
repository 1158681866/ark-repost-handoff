#!/usr/bin/env python3
"""Resumable draft upload (restart-safe).
Usage: resumable_draft.py <workdir>
Reads <workdir>/draft_config.json {path,title,yt_id,cover,season_id,tag}.
State (biz_id, upload_id, auth, url, chunk_size, filename) persists to
<workdir>/upload_state.json; completed chunk indices to <workdir>/upload_done.txt.
Re-running resumes remaining chunks with the same session; if the session is
rejected (401/403), exits code 9 so the caller can wipe state and start fresh.
On completion saves the draft and writes <workdir>/draft_id.txt."""
import json, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
W = Path(sys.argv[1])
cfg = json.loads((W / 'draft_config.json').read_text())
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
DESC = (f"https://youtu.be/{cfg['yt_id']}\n\n"
        "搜YunQ加入服务器，开启你的欢乐方舟生存飞升之旅吧！和志同道合的小伙伴一起，"
        "尽情享受游戏的乐趣。我们的QQ群：427329537")
STATE = W / 'upload_state.json'
DONE = W / 'upload_done.txt'

def make_session():
    s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA); return s

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

path = Path(cfg['path']); size = path.stat().st_size
s = make_session()

if STATE.exists():
    st = json.loads(STATE.read_text())
    if st.get('size') != size:
        log('state size mismatch; refusing'); sys.exit(9)
    log(f"resuming biz_id={st['biz_id']} filename={st['filename']}")
else:
    r = s.get("https://member.bilibili.com/preupload",
              params={"name": path.name, "r": "upos", "profile": "ugcfx/bup", "ssl": 0,
                      "version": "2.14.0.0", "build": 2140000, "size": size, "webVersion": "2.14.0"}, timeout=60)
    b = r.json(); assert b.get("OK") == 1, f"preupload failed: {b}"
    biz_id = b["biz_id"]; chunk_size = int(b["chunk_size"]); auth = b["auth"]
    url = f"https:{b['endpoint']}/{b['upos_uri'].replace('upos://', '')}"
    filename = b["upos_uri"].rsplit("/", 1)[-1].rsplit(".", 1)[0]
    r = s.post(f"{url}?uploads&output=json",
               params={"profile": "ugcfx/bup", "filesize": size, "partsize": chunk_size, "biz_id": biz_id},
               headers={"X-Upos-Auth": auth}, timeout=60)
    up = r.json(); uid = up.get("upload_id") or up.get("uploadId"); assert uid, f"init failed: {up}"
    st = {'biz_id': biz_id, 'chunk_size': chunk_size, 'auth': auth, 'url': url,
          'filename': filename, 'upload_id': uid, 'size': size}
    STATE.write_text(json.dumps(st))
    log(f"preupload ok biz_id={biz_id} filename={filename} size={size}; session ok")

biz_id, chunk_size, auth, url = st['biz_id'], st['chunk_size'], st['auth'], st['url']
filename, uid = st['filename'], st['upload_id']
chunks = (size + chunk_size - 1) // chunk_size
done_set = set()
if DONE.exists():
    done_set = {int(x) for x in DONE.read_text().split() if x.strip()}
log(f"chunks total={chunks} already_done={len(done_set)}")
lock = threading.Lock(); counter = [len(done_set)]; t0 = time.time()
auth_dead = [False]

def put_chunk(i):
    if auth_dead[0]:
        return
    start = i * chunk_size
    with open(path, "rb") as f:
        f.seek(start); data = f.read(chunk_size)
    params = {"uploadId": uid, "chunks": chunks, "total": size, "chunk": i,
              "size": len(data), "partNumber": i + 1, "start": start, "end": start + len(data)}
    ws = make_session()
    for attempt in range(4):
        try:
            r = ws.put(url, params=params, data=data, headers={"X-Upos-Auth": auth}, timeout=300)
            if r.status_code in (401, 403):
                auth_dead[0] = True
                log(f"chunk {i}: HTTP {r.status_code} - session rejected")
                return
            r.raise_for_status(); break
        except requests.RequestException:
            if attempt == 3: raise
            time.sleep(3)
    with lock:
        with open(DONE, 'a') as fh:
            fh.write(f"{i}\n"); fh.flush()
        counter[0] += 1
        if counter[0] % 50 == 0 or counter[0] == chunks:
            log(f"chunk {counter[0]}/{chunks} ({time.time()-t0:.0f}s)")

todo = [i for i in range(chunks) if i not in done_set]
with ThreadPoolExecutor(max_workers=4) as ex:
    list(ex.map(put_chunk, todo))
if auth_dead[0]:
    log('SESSION_DEAD'); sys.exit(9)
done_set = {int(x) for x in DONE.read_text().split() if x.strip()}
assert len(done_set) == chunks, f"only {len(done_set)}/{chunks} chunks done"
parts = [{"partNumber": i + 1, "eTag": "etag"} for i in range(chunks)]
r = s.post(url, params={"name": path.name, "uploadId": uid, "biz_id": biz_id, "output": "json", "profile": "ugcfx/bup"},
           json={"parts": parts}, headers={"X-Upos-Auth": auth}, timeout=60)
log(f"complete -> {r.status_code} {r.text[:200]}")
payload = {
    "title": cfg['title'], "copyright": 2, "source": f"https://youtu.be/{cfg['yt_id']}",
    "tid": 65, "tag": cfg.get("tag", "建筑,教程,方舟生存飞升,飞升,方舟"), "desc": DESC,
    "dynamic": "", "recreate": -1,
    "videos": [{"filename": filename, "title": cfg['title'], "desc": "", "cid": biz_id,
                "is_4k": False, "is_8k": False, "is_hdr": False}],
    "act_reserve_create": 0, "act_reserve_create_title": "", "no_disturbance": 0,
    "is_only_self": 0, "space_hidden": 2, "watermark": {"state": 0},
    "subtitle": {"open": 0, "lan": ""}, "no_reprint": 0,
    "cover": cfg['cover'], "cover43": cfg['cover'], "ai_cover": 0, "is_ab_cover": 0,
    "ab_cover_info": None, "topic_name": "", "topic_from": "",
}
if cfg.get("season_id"):
    payload["season_id"] = cfg["season_id"]
r = s.post("https://member.bilibili.com/x/vupre/web/draft/add",
           params={"t": int(time.time() * 1000), "csrf": CSRF}, json=payload, timeout=60)
log(f"draft/add -> {r.status_code} {r.text[:400]}")
r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
dl = r.json().get('data') or []
mine = [d for d in dl if d.get('title') == cfg['title']]
log(f"my drafts: {json.dumps(mine, ensure_ascii=False)[:500]}")
if mine:
    did = mine[0]['id']
    v = s.get("https://member.bilibili.com/x/vupre/web/draft/view", params={"id": did}, timeout=30).json()['data']
    log(f"VERIFY draft {did} | tid: {v.get('tid')} | season_id: {v.get('season_id')} | cover: {str(v.get('cover'))[:80]}")
    (W / 'draft_id.txt').write_text(str(did))
