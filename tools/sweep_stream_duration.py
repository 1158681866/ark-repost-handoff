#!/usr/bin/env python3
"""Sweep all public archives of UID 3037486 for truncated DASH streams.

For each archive: metadata duration (view) vs sidx-summed stream duration
of dash.video[0] and dash.audio[0]. Flag |stream - meta| > 5s.
Read-only. Incremental checkpoint to OUT json; resumes by skipping done bvids.
Stops on 429 / -412 / -509 and reports partial coverage.
"""
import json, time, hashlib, urllib.parse, struct, sys
from pathlib import Path
import requests

TOOLS = Path.home() / "workspace/youtube_to_bilibili/tools"
OUT = Path.home() / "workspace/goals/ark-build-tutorial-repost-backlog/hidden_files/stream_duration_sweep_20261220.json"
SKIP = {"BV1V4C9ziEnb"}  # o52, only-self-visible, ordered down
MID = 3037486

cookies = json.loads((TOOLS / "bili_cookies.json").read_text())
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Referer": "https://www.bilibili.com/",
})

MIXIN_TAB = [46,47,18,2,53,8,23,32,15,50,10,31,58,3,45,35,27,43,5,49,33,9,42,19,29,28,14,39,12,38,41,13,37,48,7,16,24,55,40,61,26,17,0,1,60,51,30,4,22,25,54,21,56,59,6,63,57,62,11,36,20,34,44,52]

def make_signer():
    nav = s.get("https://api.bilibili.com/x/web-interface/nav", timeout=30).json()
    wbi = nav["data"]["wbi_img"]
    raw = (wbi["img_url"].rsplit("/", 1)[-1].split(".")[0]
           + wbi["sub_url"].rsplit("/", 1)[-1].split(".")[0])
    mixin = "".join(raw[i] for i in MIXIN_TAB)[:32]
    def sign(params):
        params = dict(params); params["wts"] = int(time.time())
        q = urllib.parse.urlencode(sorted(params.items()))
        params["w_rid"] = hashlib.md5((q + mixin).encode()).hexdigest()
        return params
    return sign

class RateLimited(Exception):
    pass

def api_get(url, params):
    r = s.get(url, params=params, timeout=30)
    if r.status_code == 429:
        raise RateLimited(f"HTTP 429 on {url}")
    try:
        d = r.json()
    except Exception:
        raise RuntimeError(f"non-JSON from {url}: HTTP {r.status_code}")
    if d.get("code") in (-412, -509):
        raise RateLimited(f"code {d.get('code')} on {url}: {d.get('message')}")
    return d

def list_archives(sign):
    vids, pn = [], 1
    while True:
        p = sign({"mid": MID, "pn": pn, "ps": 50, "order": "pubdate"})
        d = api_get("https://api.bilibili.com/x/space/wbi/arc/search", p)
        if d.get("code") != 0:
            raise RuntimeError(f"arc/search code {d.get('code')}: {d.get('message')}")
        lst = d["data"]["list"]["vlist"]
        vids += lst
        total = d["data"]["page"]["count"]
        print(f"arc/search page {pn}: +{len(lst)} total {len(vids)}/{total}", flush=True)
        if len(vids) >= total or not lst:
            break
        pn += 1
        time.sleep(0.8)
    return vids

def sidx_seconds(stream):
    """Range-fetch index range of a DASH stream, sum sidx subsegment durations."""
    base = stream.get("base_url") or stream.get("baseUrl")
    seg = stream.get("segment_base") or stream.get("SegmentBase") or {}
    idx_range = seg.get("index_range") or seg.get("indexRange") or "0-65535"
    end = int(str(idx_range).split("-")[-1])
    r = s.get(base, headers={"Range": f"bytes=0-{end}"}, timeout=60)
    if r.status_code not in (200, 206):
        raise RuntimeError(f"range fetch HTTP {r.status_code}")
    data = r.content
    i = data.find(b"sidx")
    if i < 4:
        raise RuntimeError("no sidx box in index range")
    box = i - 4
    version = data[box + 8]
    timescale = struct.unpack(">I", data[box + 16:box + 20])[0]
    pos = box + (36 if version == 1 else 28)
    count = struct.unpack(">H", data[pos + 2:pos + 4])[0]
    total = 0
    p = pos + 4
    for _ in range(count):
        if p + 12 > len(data):
            raise RuntimeError("sidx refs truncated in fetched range")
        total += struct.unpack(">I", data[p + 4:p + 8])[0]
        p += 12
    return total / timescale

def check_one(bvid, title):
    d = api_get("https://api.bilibili.com/x/web-interface/view", {"bvid": bvid})
    if d.get("code") != 0:
        return {"bvid": bvid, "title": title, "error": f"view code {d.get('code')}: {d.get('message')}"}
    v = d["data"]
    aid, meta_dur = v["aid"], v["duration"]
    cid = (v.get("pages") or [{}])[0].get("cid")
    time.sleep(0.7)
    d2 = api_get("https://api.bilibili.com/x/player/playurl",
                 {"avid": aid, "cid": cid, "qn": 64, "fnval": 4048, "fourk": 1})
    if d2.get("code") != 0:
        return {"bvid": bvid, "title": title, "meta_dur": meta_dur,
                "error": f"playurl code {d2.get('code')}: {d2.get('message')}"}
    dash = (d2.get("data") or {}).get("dash") or {}
    vids, auds = dash.get("video") or [], dash.get("audio") or []
    if not vids or not auds:
        return {"bvid": bvid, "title": title, "meta_dur": meta_dur,
                "error": f"no dash streams (video={len(vids)} audio={len(auds)})"}
    vs = sidx_seconds(vids[0])
    as_ = sidx_seconds(auds[0])
    ok = abs(vs - meta_dur) <= 5 and abs(as_ - meta_dur) <= 5
    return {"bvid": bvid, "title": title, "meta_dur": meta_dur,
            "video_stream_s": round(vs, 1), "audio_stream_s": round(as_, 1), "ok": ok}

def main():
    test_only = "--test" in sys.argv
    sign = make_signer()
    if test_only:
        for bvid, title in [("BV1jZUjzEE5g", "q121 全能石质出生点基地 (known truncated)"),
                            ("BV14AUnzrEzs", "q123 星耀植物园隐居地 (expected ok)")]:
            print(check_one(bvid, title), flush=True)
            time.sleep(0.8)
        return

    archives = list_archives(sign)
    results = []
    done = set()
    if OUT.exists():
        try:
            prev = json.loads(OUT.read_text())
            results = prev.get("results", [])
            done = {r["bvid"] for r in results if "ok" in r}
            print(f"resume: {len(done)} already checked", flush=True)
        except Exception as e:
            print(f"resume load failed ({e}); starting fresh", flush=True)
            results, done = [], set()
    results = [r for r in results if "ok" in r]  # retry errored ones

    todo = [a for a in archives if a["bvid"] not in SKIP and a["bvid"] not in done]
    print(f"archives listed {len(archives)}, skipped {len(SKIP & {a['bvid'] for a in archives})}, "
          f"done {len(done)}, todo {len(todo)}", flush=True)

    stopped = None
    for n, a in enumerate(todo, 1):
        try:
            r = check_one(a["bvid"], a.get("title", ""))
        except RateLimited as e:
            stopped = str(e)
            print(f"RATE LIMITED after {n-1} this run: {e}", flush=True)
            break
        except Exception as e:
            r = {"bvid": a["bvid"], "title": a.get("title", ""), "error": str(e)}
        results.append(r)
        flag = "" if r.get("ok") else "  <<< CHECK"
        print(f"[{len(done)+n}/{len(archives)-len(SKIP & {x['bvid'] for x in archives})}] {r['bvid']} "
              f"meta={r.get('meta_dur')} v={r.get('video_stream_s')} a={r.get('audio_stream_s')} "
              f"ok={r.get('ok')} {r.get('error','')}{flag} {r['title'][:30]}", flush=True)
        if n % 20 == 0:
            save(results, archives, stopped)
        time.sleep(0.8)

    save(results, archives, stopped)
    mism = [r for r in results if r.get("ok") is False]
    errs = [r for r in results if "error" in r]
    print(f"\nDONE checked={len([r for r in results if 'ok' in r])} mismatches={len(mism)} errors={len(errs)} stopped={stopped}")
    for r in mism:
        print(f"MISMATCH {r['bvid']} meta={r['meta_dur']} v={r['video_stream_s']} a={r['audio_stream_s']} {r['title']}")
    for r in errs:
        print(f"ERROR {r['bvid']} {r['error']} {r['title']}")

def save(results, archives, stopped):
    payload = {
        "swept_at_cst": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
        "uid": MID,
        "archives_listed": len(archives),
        "skipped": sorted(SKIP),
        "stopped_early": stopped,
        "results": results,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
