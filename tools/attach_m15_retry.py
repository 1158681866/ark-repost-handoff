import json, re, sys, time
import requests
from pathlib import Path

BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
s = requests.Session()
s.cookies.update(cookies)
s.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
                  "Referer": "https://member.bilibili.com/platform/upload-manager/article"})

BVID, AID, CID = "BV1HDCMzpEDt", 117738492141554, 44220221503
SRT = "/home/hatch/workspace/youtube_to_bilibili/work/mGRkr-FBOXg/full_bilingual_bili.srt"


def parse_srt_bcc(path):
    text = Path(path).read_text(encoding="utf-8-sig")
    body = []
    for b in re.split(r"\n\s*\n", text.strip()):
        lines = [l for l in b.strip().splitlines() if l.strip()]
        if len(lines) < 2:
            continue
        m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", lines[1])
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        content = "\n".join(lines[2:]).strip() or " "
        body.append({"from": round(start, 3), "to": round(end, 3), "location": 2, "content": content})
    return {"font_size": 0.4, "font_color": "#FFFFFF", "background_alpha": 0.5,
            "background_color": "#000000", "Stroke": "none", "body": body}


def attach():
    payload = parse_srt_bcc(SRT)
    form = {"lan": "zh", "submit": "true", "csrf": CSRF, "sign": "false",
            "bvid": BVID, "type": "1", "oid": str(CID),
            "data": json.dumps(payload, ensure_ascii=False)}
    headers = {"Origin": "https://account.bilibili.com",
               "Referer": f"https://account.bilibili.com/subtitle/edit/#/editor?bvid={BVID}&cid={CID}"}
    r = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, headers=headers, timeout=90)
    return r.json().get("code"), len(payload["body"])


def lans():
    try:
        r = s.get("https://api.bilibili.com/x/player/v2", params={"aid": AID, "cid": CID}, timeout=30)
        subs = ((r.json().get("data") or {}).get("subtitle") or {}).get("subtitles") or []
        return [x.get("lan") for x in subs]
    except Exception as e:
        return [f"ERR {e}"]


for attempt in range(1, 9):
    code, n = attach()
    print(f"[{time.strftime('%H:%M:%S')}] attempt {attempt}: save code={code} cues={n}", flush=True)
    if code == 0:
        for k in range(4):
            time.sleep(20)
            L = lans()
            print(f"    player/v2 read {k+1}: {L}", flush=True)
            if any(x and x.startswith("zh") for x in L if isinstance(x, str)):
                print("SUBTITLE_LISTED_OK", flush=True)
                sys.exit(0)
    time.sleep(75)
print("SUBTITLE_STILL_NOT_ATTACHED", flush=True)
sys.exit(7)
