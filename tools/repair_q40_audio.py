#!/usr/bin/env python3
"""Repair tutorial #40 (BV1HikUzwEiZ, ZW16TeTl5HY): the published part carries the
Japanese YouTube auto-dub (bare itag=140 URL resolved to 140-0 Japanese). Replace the
part with a re-mux using the ORIGINAL English audio (251-19 "English (US) original",
verified live 2026-12-08 and by transcription before muxing). Video = itag 308
(VP9 1440p60, 13,040,676,302 bytes — byte-size-identical to the original publish fetch).

Phases (each idempotent, state in repair_q40_log.json):
  mux     -> ffmpeg video308.webm + audio_orig.opus -> video_bilibili_fixed.mp4
  upload  -> resumable ugcfx upload of the fixed file (upload_state_repair.json)
  edit    -> x/vu/web/edit mirrored payload, videos[0] = new filename + biz_id
  attach  -> poll settle, attach bilingual SRT to the NEW cid, spaced verify
  verify  -> season, pinned comment, public view, cover, playurl audio sample dump
"""
import json, re, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests

BASE = Path("/home/hatch/workspace/youtube_to_bilibili/tools")
W = BASE.parent / "work" / "ZW16TeTl5HY"
LOG_PATH = BASE / "repair_q40_log.json"
SEASON_ID = 5279352
AID = 117742602690529
BVID = "BV1HikUzwEiZ"
OLD_CID = 44230511914
PIN_RPID = 322561636305
VIDEO_BYTES = 13040676302
FIXED = W / "video_bilibili_fixed.mp4"
SRT = W / "full_bilingual_bili.srt"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

def log(): return json.loads(LOG_PATH.read_text()) if LOG_PATH.exists() else {}
def save(l): LOG_PATH.write_text(json.dumps(l, ensure_ascii=False, indent=1))
def put(**kw):
    l = log(); l.update(kw); save(l)
def say(m): print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)

def risk(resp, where=""):
    if resp.status_code == 429: raise SystemExit(f"{where}: HTTP 429 STOP")
    try: j = resp.json()
    except Exception: return {}
    if j.get("code") in (-412, -509): raise SystemExit(f"{where}: risk code {j.get('code')} STOP")
    return j

def get_retry(url, **kw):
    last = None
    for attempt in range(4):
        try:
            return s.get(url, **kw)
        except requests.RequestException as e:
            last = e; time.sleep(10)
    raise last

def find_archive():
    for pn in (1, 2, 3):
        r = get_retry("https://member.bilibili.com/x/web/archives", params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
        for e in (r.json().get("data") or {}).get("arc_audits") or []:
            a = e.get("Archive") or {}
            if a.get("bvid") == BVID: return a
    raise SystemExit("archive not found")

def archive_view():
    r = get_retry("https://member.bilibili.com/x/vupre/web/archive/view", params={"aid": AID}, timeout=30)
    return r.json().get("data") or {}

def season_of():
    r = s.get("https://member.bilibili.com/x2/creative/web/season/aid", params={"id": AID}, timeout=30)
    j = r.json()
    if j.get("code") != 0: return None
    d = j.get("data") or {}
    return (d.get("season") or d).get("id")

# ---------------------------------------------------------------- mux
def phase_mux():
    st = json.loads((W / "fetch_state_repair.json").read_text())
    n = (VIDEO_BYTES + st["chunk"] - 1) // st["chunk"]
    assert len(st["done"]) == n, f"video fetch incomplete: {len(st['done'])}/{n}"
    for t in (60, 1800, 3600, 6400):
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(W / "video308.webm"),
                            "-frames:v", "1", "-f", "null", "-"], capture_output=True)
        assert r.returncode == 0, f"frame probe @{t}s failed: {r.stderr[:200]}"
    say("video frame probes ok")
    ast = json.loads((W / "fetch_state_audio_repair.json").read_text())
    an = (123545651 + ast["chunk"] - 1) // ast["chunk"]
    assert len(ast["done"]) == an, f"audio fetch incomplete: {len(ast['done'])}/{an}"
    if not FIXED.exists() or FIXED.stat().st_size < 13_000_000_000:
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(W / "video308.webm"),
                            "-i", str(W / "audio_orig.opus"), "-map", "0:v:0", "-map", "1:a:0",
                            "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
                            str(FIXED)], capture_output=True)
        assert r.returncode == 0, f"mux failed: {r.stderr[:400]}"
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size",
                          "-show_entries", "stream=codec_type,codec_name,width,height",
                          "-of", "json", str(FIXED)], capture_output=True, text=True)
    info = json.loads(out.stdout)
    say(f"mux done: {info}")
    put(mux={"size": FIXED.stat().st_size, "probe": info})

# ---------------------------------------------------------------- upload
USTATE = W / "upload_state_repair.json"
UDONE = W / "upload_done_repair.txt"

def phase_upload():
    path = FIXED; size = path.stat().st_size
    if USTATE.exists():
        st = json.loads(USTATE.read_text())
        assert st["size"] == size, "upload state size mismatch"
        say(f"resuming upload biz_id={st['biz_id']} filename={st['filename']}")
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
        st = {"biz_id": biz_id, "chunk_size": chunk_size, "auth": auth, "url": url,
              "filename": filename, "upload_id": uid, "size": size}
        USTATE.write_text(json.dumps(st))
        say(f"preupload ok biz_id={biz_id} filename={filename} size={size}")
    biz_id, chunk_size, auth, url = st["biz_id"], st["chunk_size"], st["auth"], st["url"]
    filename, uid = st["filename"], st["upload_id"]
    chunks = (size + chunk_size - 1) // chunk_size
    done = {int(x) for x in UDONE.read_text().split()} if UDONE.exists() else set()
    say(f"upload chunks total={chunks} done={len(done)}")
    lock = threading.Lock(); counter = [len(done)]; dead = [False]

    def make():
        ss = requests.Session(); ss.cookies.update(cookies); ss.headers.update(UA); return ss
    def put_chunk(i):
        if dead[0]: return
        start = i * chunk_size
        with open(path, "rb") as f:
            f.seek(start); data = f.read(chunk_size)
        params = {"uploadId": uid, "chunks": chunks, "total": size, "chunk": i,
                  "size": len(data), "partNumber": i + 1, "start": start, "end": start + len(data)}
        ws = make()
        ok = False
        for attempt in range(4):
            try:
                r = ws.put(url, params=params, data=data, headers={"X-Upos-Auth": auth}, timeout=300)
                if r.status_code in (401, 403):
                    dead[0] = True; say(f"chunk {i}: auth rejected {r.status_code}"); return
                r.raise_for_status(); ok = True; break
            except requests.RequestException as e:
                if attempt == 3: say(f"chunk {i} FAILED: {e}")
                time.sleep(3)
        if not ok: return
        with lock:
            done.add(i); counter[0] += 1
            UDONE.write_text(" ".join(str(x) for x in sorted(done)))
            if counter[0] % 25 == 0: say(f"upload {counter[0]}/{chunks}")
    todo = [i for i in range(chunks) if i not in done]
    with ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(put_chunk, todo))
    if dead[0]: raise SystemExit("upload auth dead (401/403) — session rejected")
    done = {int(x) for x in UDONE.read_text().split()} if UDONE.exists() else set()
    assert len(done) == chunks, f"upload incomplete: {len(done)}/{chunks}"
    r = s.post(url, params={"name": path.name, "uploadId": uid, "biz_id": biz_id,
                            "output": "json", "profile": "ugcfx/bup"},
               json={"parts": [{"partNumber": i + 1, "eTag": "etag"} for i in range(chunks)]},
               headers={"X-Upos-Auth": auth}, timeout=60)
    say(f"complete -> {r.status_code} {r.text[:200]}")
    j = r.json() if r.text.startswith("{") else {}
    assert j.get("OK") == 1 or r.status_code == 200, f"complete failed: {r.text[:300]}"
    put(upload={"biz_id": biz_id, "filename": filename, "size": size, "complete": r.text[:200]})

# ---------------------------------------------------------------- edit
def phase_edit():
    l = log(); up = l.get("upload"); assert up, "upload phase first"
    a = find_archive()
    view = archive_view(); vids = view.get("videos") or []
    assert vids, "archive/view no videos"
    before = {k: a.get(k) for k in ("title", "desc", "tag", "tid", "cover", "is_only_self", "state", "copyright", "no_reprint", "source")}
    put(before=before, old_part={"cid": vids[0].get("cid"), "filename": vids[0].get("filename")})
    payload = {"aid": AID, "bvid": BVID, "title": a.get("title"), "tid": a.get("tid"),
               "desc": a.get("desc"), "tag": a.get("tag"), "cover": a.get("cover"),
               "copyright": a.get("copyright"), "no_reprint": a.get("no_reprint"),
               "source": a.get("source"), "is_only_self": 0, "season_id": SEASON_ID,
               "subtitle": {"open": 0},
               "videos": [{"title": a.get("title"), "desc": "", "filename": up["filename"], "cid": up["biz_id"]}]}
    j = {}
    for attempt in (1, 2, 3):
        rr = s.post("https://member.bilibili.com/x/vu/web/edit",
                    params={"t": int(time.time() * 1000), "csrf": CSRF}, json=payload, timeout=60)
        j = risk(rr, "archive edit")
        say(f"edit attempt {attempt}: code={j.get('code')} msg={j.get('message')}")
        if j.get("code") == 0: break
        if j.get("code") == 21070: time.sleep(65); continue
        raise SystemExit(f"edit failed: {j}")
    put(edit_code=j.get("code"), edit_at=time.strftime("%F %T"))

# ---------------------------------------------------------------- attach
def parse_srt_bcc(path):
    text = Path(path).read_text(encoding="utf-8-sig")
    body = []
    for b in re.split(r"\n\s*\n", text.strip()):
        lines = [x for x in b.strip().splitlines() if x.strip()]
        if len(lines) < 2: continue
        m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", lines[1])
        if not m: continue
        g = [int(x) for x in m.groups()]
        body.append({"from": round(g[0]*3600+g[1]*60+g[2]+g[3]/1000, 3),
                     "to": round(g[4]*3600+g[5]*60+g[6]+g[7]/1000, 3),
                     "location": 2, "content": "\n".join(lines[2:]).strip() or " "})
    return {"font_size": 0.4, "font_color": "#FFFFFF", "background_alpha": 0.5,
            "background_color": "#000000", "Stroke": "none", "body": body}

def zh_listed(aid, cid):
    r = get_retry("https://api.bilibili.com/x/player/v2", params={"aid": aid, "cid": cid}, timeout=30)
    subs = ((r.json().get("data") or {}).get("subtitle") or {}).get("subtitles") or []
    slim = [{"lan": x.get("lan"), "lan_doc": x.get("lan_doc")} for x in subs]
    return any(x.get("lan") in ("zh", "zh-Hans") for x in subs), slim

def phase_attach():
    new_cid = None
    for i in range(60):
        a = find_archive(); view = archive_view(); vids = view.get("videos") or []
        fn = (vids[0].get("filename") if vids else None)
        up_fn = log()["upload"]["filename"]
        state = a.get("state")
        say(f"settle poll {i}: state={state} part_filename={fn}")
        if fn == up_fn and state in (-50, 0):
            new_cid = vids[0].get("cid"); break
        time.sleep(60)
    assert new_cid, "new part never settled to an attachable state"
    put(new_cid=new_cid)
    dur = float((archive_view().get("videos") or [{}])[0].get("duration") or 6451)
    payload = parse_srt_bcc(SRT)
    form = {"lan": "zh", "submit": "true", "csrf": CSRF, "sign": "false",
            "bvid": BVID, "type": "1", "oid": str(new_cid),
            "data": json.dumps(payload, ensure_ascii=False)}
    headers = {"Origin": "https://account.bilibili.com",
               "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={BVID}&cid={new_cid}"}
    rr = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, headers=headers, timeout=90)
    j = risk(rr, "subtitle save")
    say(f"subtitle save code={j.get('code')} msg={j.get('message')} cues={len(payload['body'])}")
    if j.get("code") == 79014:
        payload["body"][-1]["to"] = round(dur - 0.05, 3)
        form["data"] = json.dumps(payload, ensure_ascii=False)
        rr = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, headers=headers, timeout=90)
        j = risk(rr, "subtitle save retry")
        say(f"subtitle save retry (clamped) code={j.get('code')}")
        put(subtitle_clamped=True)
    assert j.get("code") == 0, f"subtitle save failed: {j}"
    put(subtitle_save_code=0, subtitle_cues=len(payload["body"]))
    seen = 0
    for i in range(8):
        time.sleep(60)
        listed, subs = zh_listed(AID, new_cid)
        say(f"player/v2 read {i+1}: zh listed={listed} subs={subs}")
        if listed: seen += 1
        if seen >= 2:
            put(subtitle_verified=True, subtitle_evidence=str(subs)); return
    raise SystemExit("subtitle saved but zh never listed in 8 spaced reads")

# ---------------------------------------------------------------- verify
def phase_verify():
    out = {}
    a = find_archive()
    out["archive"] = {k: a.get(k) for k in ("title", "desc", "tag", "tid", "cover", "is_only_self", "state", "pubdate")}
    out["season"] = season_of()
    view = archive_view(); vids = view.get("videos") or []
    out["part"] = {"cid": vids[0].get("cid"), "filename": vids[0].get("filename"), "duration": vids[0].get("duration")} if vids else None
    r = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": BVID}, timeout=30)
    vj = r.json(); vd = vj.get("data") or {}
    out["public_view"] = {"code": vj.get("code"), "pic": vd.get("pic"), "title": vd.get("title"),
                          "desc_link_count": (vd.get("desc") or "").count("youtu.be/ZW16TeTl5HY")}
    r = s.get("https://api.bilibili.com/x/v2/reply/main",
              params={"oid": AID, "type": 1, "mode": 3, "ps": 20}, timeout=30)
    rj = r.json().get("data") or {}
    top = rj.get("top") or {}
    upper_top = (top.get("upper") or {}) if isinstance(top, dict) else {}
    out["pinned"] = {"top_upper_rpid": upper_top.get("rpid"), "expected_rpid": PIN_RPID,
                     "top_upper_content": ((upper_top.get("content") or {}).get("message") or "")[:60]}
    if out["part"]:
        listed, subs = zh_listed(AID, out["part"]["cid"])
        out["zh_listed_now"] = listed; out["subs_now"] = subs
        r = s.get("https://api.bilibili.com/x/player/playurl",
                  params={"bvid": BVID, "cid": out["part"]["cid"], "fnval": 16, "fnver": 0, "fourk": 1}, timeout=30)
        dash = (r.json().get("data") or {}).get("dash") or {}
        au = (dash.get("audio") or [{}])[0]
        url = au.get("baseUrl") or au.get("base_url")
        resp = s.get(url, headers={"Range": "bytes=0-3145727", "Referer": "https://www.bilibili.com"}, timeout=120)
        Path("/tmp/repaired40_audio_head.m4s").write_bytes(resp.content)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "/tmp/repaired40_audio_head.m4s",
                        "-t", "40", "-vn", "-ac", "1", "-ar", "16000", "/tmp/repaired40_audio_40s.wav"], check=True)
        out["audio_sample_wav"] = "/tmp/repaired40_audio_40s.wav"
    put(verify=out)
    print(json.dumps(out, ensure_ascii=False, indent=1), flush=True)

if __name__ == "__main__":
    phase = sys.argv[1]
    {"mux": phase_mux, "upload": phase_upload, "edit": phase_edit,
     "attach": phase_attach, "verify": phase_verify}[phase]()
    say(f"phase {phase} OK")
