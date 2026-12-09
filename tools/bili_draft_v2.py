#!/usr/bin/env python3
"""Draft-save attempt v2: web ticket + real covers + frontend-shaped payload.

Steps: GenWebTicket -> cover/up x2 -> POST /x/vupre/web/draft/add -> draft/list.
"""
import hashlib
import hmac as hmac_mod
import json
import time
from pathlib import Path

import requests

BASE = Path(__file__).resolve().parent
FILENAME = "n261118ad164j6uimecew7i5m09s3z6v"
TITLE = "方舟生存飞升 西部矿场建造教程"
DESC = (
    "https://youtu.be/9oPHQyZdDSs\n\n"
    "搜YunQ加入服务器，开启你的欢乐方舟生存飞升之旅吧！和志同道合的小伙伴一起，"
    "尽情享受游戏的乐趣。我们的QQ群：427329537"
)
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Referer": "https://member.bilibili.com/york/videoup?new",
    "Origin": "https://member.bilibili.com",
}

cookies = json.loads((BASE / "bili_cookies.json").read_text())
csrf = cookies["bili_jct"]
s = requests.Session()
s.cookies.update(cookies)
s.headers.update(UA)

# 1) GenWebTicket
ts = int(time.time())
hexsign = hmac_mod.new(
    b"XgwSnGZ1p", f"ts{ts}".encode(), hashlib.sha256
).hexdigest()
r = s.post(
    "https://api.bilibili.com/bapis/bilibili.api.ticket.v1.Ticket/GenWebTicket",
    params={
        "key_id": "ec02",
        "hexsign": hexsign,
        "context[ts]": ts,
        "csrf": csrf,
    },
    timeout=30,
)
tj = r.json()
print("GenWebTicket ->", json.dumps(tj, ensure_ascii=False)[:300])
ticket = tj.get("data", {}).get("ticket")
if ticket:
    s.cookies.set("bili_ticket", ticket, domain=".bilibili.com")
    exp = tj["data"]["created_at"] + tj["data"]["ttl"]
    s.cookies.set("bili_ticket_expires", str(exp), domain=".bilibili.com")
    # persist for later runs
    cookies["bili_ticket"] = ticket
    cookies["bili_ticket_expires"] = str(exp)
    (BASE / "bili_cookies.json").write_text(json.dumps(cookies))
    print("ticket saved")

# 2) cover uploads
def up_cover(path):
    with open(path, "rb") as f:
        r = s.post(
            "https://member.bilibili.com/x/vu/web/cover/up",
            data={"csrf": csrf},
            files={"cover": (Path(path).name, f, "image/jpeg")},
            timeout=60,
        )
    print("cover/up", path, "->", r.status_code, r.text[:250])
    try:
        return r.json().get("data")
    except ValueError:
        return None

cover = up_cover("/tmp/cover169.jpg")
cover43 = up_cover("/tmp/cover43.jpg")
print("cover:", cover)
print("cover43:", cover43)
if not cover:
    raise SystemExit("cover upload still failing, stop")

# 3) draft/add with frontend-shaped payload
payload = {
    "title": TITLE,
    "copyright": 2,
    "source": "https://youtu.be/9oPHQyZdDSs",
    "tid": 65,
    "tag": "建筑,教程,方舟生存飞升,飞升,方舟",
    "desc": DESC,
    "dynamic": "",
    "recreate": -1,
    "interactive": 0,
    "videos": [{
        "filename": FILENAME,
        "title": TITLE,
        "desc": "",
        "cid": 0,
        "is_4k": False,
        "is_8k": False,
        "is_hdr": False,
    }],
    "act_reserve_create": 0,
    "act_reserve_create_title": "",
    "no_disturbance": 0,
    "is_only_self": 0,
    "space_hidden": 2,
    "watermark": {"state": 0},
    "subtitle": {"open": 0, "lan": ""},
    "no_reprint": 0,
    "cover": cover,
    "cover43": cover43 or cover,
    "ai_cover": 0,
    "is_ab_cover": 0,
    "ab_cover_info": None,
    "csrf": csrf,
}
r = s.post(
    "https://member.bilibili.com/x/vupre/web/draft/add",
    params={"t": int(time.time() * 1000)},
    json=payload,
    timeout=60,
)
print("draft/add ->", r.status_code, r.text[:400])

r = s.get("https://member.bilibili.com/x/vupre/web/draft/list", timeout=30)
print("draft/list ->", r.text[:600])
