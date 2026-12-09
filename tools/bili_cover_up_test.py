#!/usr/bin/env python3
"""Test: upload one redrawn cover via /x/vu/web/cover/up, print the response."""
import json, sys
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/platform/upload/video/frame", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

path = Path(sys.argv[1])
data = path.read_bytes()
r = s.post("https://member.bilibili.com/x/vu/web/cover/up",
           files={"file": (path.name, data, "image/jpeg")},
           data={"csrf": cookies["bili_jct"]}, timeout=60)
print(r.status_code, r.text[:600])
