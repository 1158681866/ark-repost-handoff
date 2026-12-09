import json, re, sys, requests
from pathlib import Path

def parse_srt(path):
    text = Path(path).read_text(encoding='utf-8-sig')
    blocks = re.split(r'\n\s*\n', text.strip())
    body = []
    for b in blocks:
        lines = [l for l in b.strip().splitlines() if l.strip()]
        if len(lines) < 2: continue
        m = re.match(r'(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)', lines[1])
        if not m: continue
        g = [int(x) for x in m.groups()]
        start = g[0]*3600 + g[1]*60 + g[2] + g[3]/1000
        end = g[4]*3600 + g[5]*60 + g[6] + g[7]/1000
        content = '\n'.join(lines[2:])
        body.append({"from": round(start, 3), "to": round(end, 3), "sid": len(body)+1, "content": content})
    return {"font_size": 0.4, "font_color": "#FFFFFF", "background_alpha": 0.5,
            "background_color": "#000000", "Stroke": "none", "body": body}

def main():
    srt, cid, lan = sys.argv[1], int(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else "zh"
    payload = parse_srt(srt)
    print("cues:", len(payload["body"]))
    cookies = json.loads(Path("bili_cookies.json").read_text())
    s = requests.Session(); s.cookies.update(cookies)
    s.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                      "Referer": "https://member.bilibili.com", "Origin": "https://member.bilibili.com"})
    jct = cookies.get("bili_jct", "")
    form = {"type": 1, "oid": cid, "lan": lan, "data": json.dumps(payload, ensure_ascii=False),
            "submit": "true", "sign": "false", "csrf": jct, "csrf_token": jct}
    r = s.post("https://api.bilibili.com/x/v2/dm/subtitle/draft/save", data=form, timeout=60)
    print("HTTP", r.status_code, r.text[:500])
    if len(sys.argv) > 4:
        aid = int(sys.argv[4])
        v = s.get("https://api.bilibili.com/x/player/v2", params={"aid": aid, "cid": cid}, timeout=30)
        subs = ((v.json().get("data") or {}).get("subtitle") or {}).get("subtitles") or []
        print("player/v2 subtitles:", [(x.get("lan"), x.get("lan_doc")) for x in subs])

if __name__ == "__main__":
    main()
