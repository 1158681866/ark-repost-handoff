#!/usr/bin/env python3
"""Bilibili QR login for the local upload script.

Usage:
  bili_login.py gen   -> create QR code PNG + state file
  bili_login.py poll  -> poll until scanned/expired, save cookies
"""
import json
import sys
import time
from pathlib import Path

import requests

BASE = Path(__file__).resolve().parent
STATE = BASE / "qr_state.json"
COOKIES = BASE / "bili_cookies.json"
STATUS = BASE / "login_status.json"
QR_PNG = BASE.parent / "work" / "9oPHQyZdDSs" / "qr_login.png"

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Referer": "https://www.bilibili.com/",
}

GEN_URL = "https://passport.bilibili.com/x/passport-login/web/qrcode/generate"
POLL_URL = "https://passport.bilibili.com/x/passport-login/web/qrcode/poll"


def gen():
    r = requests.get(GEN_URL, headers=UA, timeout=20)
    data = r.json()["data"]
    STATE.write_text(json.dumps({"qrcode_key": data["qrcode_key"], "url": data["url"]}))
    import qrcode

    img = qrcode.make(data["url"])
    img = img.resize((480, 480))
    QR_PNG.parent.mkdir(parents=True, exist_ok=True)
    img.save(QR_PNG)
    print(f"QR saved: {QR_PNG}")


def poll():
    state = json.loads(STATE.read_text())
    key = state["qrcode_key"]
    s = requests.Session()
    deadline = time.time() + 170
    while time.time() < deadline:
        r = s.get(POLL_URL, params={"qrcode_key": key}, headers=UA, timeout=20)
        data = r.json()["data"]
        code = data["code"]
        if code == 0:
            # follow the cross-domain url to collect any remaining cookies
            try:
                s.get(data["url"], headers=UA, timeout=20)
            except requests.RequestException:
                pass
            cookies = {c.name: c.value for c in s.cookies}
            COOKIES.write_text(json.dumps(cookies, ensure_ascii=False, indent=1))
            STATUS.write_text(json.dumps({"status": "success", "mid": data.get("mid")}))
            print("login success, mid:", data.get("mid"))
            return
        if code == 86038:  # expired
            STATUS.write_text(json.dumps({"status": "expired"}))
            print("qr expired")
            return
        time.sleep(2)
    STATUS.write_text(json.dumps({"status": "timeout"}))
    print("poll timeout")


if __name__ == "__main__":
    {"gen": gen, "poll": poll}[sys.argv[1]]()
