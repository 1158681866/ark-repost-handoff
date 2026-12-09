#!/usr/bin/env python3
"""Try payload variants against POST /x/vupre/web/draft/add.

Reuses the already-uploaded test video key; stops at the first variant
that returns code 0, then lists the draft box.
"""
import copy
import json
import time
from pathlib import Path

import requests

BASE = Path(__file__).resolve().parent
FILENAME = "n261118ad164j6uimecew7i5m09s3z6v"  # uploaded draft_test_clip.mp4

TITLE = "方舟生存飞升 西部矿场建造教程"
DESC = (
    "https://youtu.be/9oPHQyZdDSs\n\n"
    "搜YunQ加入服务器，开启你的欢乐方舟生存飞升之旅吧！和志同道合的小伙伴一起，"
    "尽情享受游戏的乐趣。我们的QQ群：427329537"
)

cookies = json.loads((BASE / "bili_cookies.json").read_text())
csrf = cookies["bili_jct"]
s = requests.Session()
s.cookies.update(cookies)
s.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Referer": "https://member.bilibili.com/platform/upload/video/frame",
})

# biliup Studio serialization, exactly as the Rust struct would emit it
V1 = {
    "copyright": 2,
    "source": "https://youtu.be/9oPHQyZdDSs",
    "tid": 65,
    "cover": "",
    "title": TITLE,
    "desc_format_id": 0,
    "desc": DESC,
    "desc_v2": None,
    "dynamic": "",
    "subtitle": {"open": 0, "lan": ""},
    "tag": "建筑,教程,方舟生存飞升,飞升,方舟",
    "videos": [{"title": None, "filename": FILENAME, "desc": ""}],
    "dtime": None,
    "open_subtitle": False,
    "interactive": 0,
    "mission_id": None,
    "dolby": 0,
    "lossless_music": 0,
    "no_reprint": 0,
    "is_only_self": None,
    "charging_pay": 0,
    "aid": None,
    "up_selection_reply": False,
    "up_close_reply": False,
    "up_close_danmu": False,
}

variants = {}

v = copy.deepcopy(V1)
variants["V1 biliup-exact"] = v

v = copy.deepcopy(V1)
v["desc_v2"] = [{"type": 1, "raw_text": line, "biz_id": None} for line in DESC.split("\n")]
variants["V2 desc_v2 lines"] = v

v = copy.deepcopy(V1)
del v["cover"]
variants["V3 no cover key"] = v

v = copy.deepcopy(V1)
v["videos"] = [{"title": TITLE, "filename": FILENAME, "desc": ""}]
variants["V4 video title set"] = v

v = copy.deepcopy(V1)
v["videos"] = [{"title": None, "filename": FILENAME + ".mp4", "desc": ""}]
variants["V5 filename with ext"] = v


def draft_list():
    r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
    return r.json()


for name, payload in variants.items():
    ts = int(time.time() * 1000)
    r = s.post(
        "https://member.bilibili.com/x/vupre/web/draft/add",
        params={"t": ts, "csrf": csrf},
        json=payload,
        timeout=60,
    )
    try:
        resp = r.json()
    except ValueError:
        resp = {"http": r.status_code, "text": r.text[:200]}
    print(name, "->", json.dumps(resp, ensure_ascii=False)[:300])
    if isinstance(resp, dict) and resp.get("code") == 0:
        print("SUCCESS:", name)
        print("draft/list:", json.dumps(draft_list(), ensure_ascii=False)[:600])
        break
    time.sleep(1)
else:
    print("no variant succeeded; draft/list:", json.dumps(draft_list(), ensure_ascii=False)[:300])
