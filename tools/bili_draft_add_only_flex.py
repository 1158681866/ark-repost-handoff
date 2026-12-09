#!/usr/bin/env python3
"""Retry draft/add for an already-uploaded file. Usage: bili_draft_add_only.py <config.json> <biz_id> <filename>"""
import json, sys, time
from pathlib import Path
import requests
BASE = Path("/home/hatch/workspace/youtube_to_bilibili/tools")
cfg = json.loads(Path(sys.argv[1]).read_text())
biz_id = int(sys.argv[2]); filename = sys.argv[3]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())
CSRF = cookies["bili_jct"]
DESC = (f"https://youtu.be/{cfg['yt_id']}\n\n"
        "搜YunQ加入服务器，开启你的欢乐方舟生存飞升之旅吧！和志同道合的小伙伴一起，"
        "尽情享受游戏的乐趣。我们的QQ群：427329537")
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)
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
    "ab_cover_info": None, "topic_name": "", "topic_from": "", "season_id": cfg.get("season_id", 5279352),
}
def my_drafts():
    r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
    return [d for d in (r.json().get('data') or []) if d.get('title') == cfg['title']]
for attempt in range(3):
    mine = my_drafts()
    if mine:
        print("already exists:", mine[0]['id']); break
    try:
        r = s.post("https://member.bilibili.com/x/vupre/web/draft/add",
                   params={"t": int(time.time() * 1000), "csrf": CSRF}, json=payload, timeout=120)
        print(f"attempt {attempt+1} draft/add ->", r.status_code, r.text[:300], flush=True)
    except requests.RequestException as e:
        print(f"attempt {attempt+1} error: {type(e).__name__}", flush=True)
    time.sleep(3)
mine = my_drafts()
print("my drafts:", json.dumps(mine, ensure_ascii=False)[:400])
if mine:
    did = mine[0]['id']
    v = s.get("https://member.bilibili.com/x/vupre/web/draft/view", params={"id": did}, timeout=30).json()['data']
    print("VERIFY draft", did, "| validate:", mine[0].get('validate'), "| tid:", v.get('tid'),
          "| season_id:", v.get('season_id'), "| cover:", str(v.get('cover'))[:90])
