#!/usr/bin/env python3
"""Read-only probe: dump full x/web/archives records for the 15 target aids."""
import json
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
cookies = json.loads((BASE / "bili_cookies.json").read_text())

TARGETS = {
    117693361494705: 1, 117693378204980: 2, 117693378338782: 3, 117693394984747: 4,
    117693395049076: 5, 117693394982332: 6, 117693411760138: 7, 117693411761751: 8,
    117693411891619: 9, 117693428604363: 10, 117693445380120: 11, 117693445314657: 13,
    117693445312938: 14, 117693445313016: 16, 117693462091077: 17,
}

s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)
found = {}
for pn in range(1, 6):
    r = s.get("https://member.bilibili.com/x/web/archives",
              params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
    j = r.json()
    data = j.get("data") or {}
    audits = data.get("arc_audits") or []
    print(f"page {pn}: code={j.get('code')} count={len(audits)}")
    for entry in audits:
        a = entry.get("Archive") or {}
        if a.get("aid") in TARGETS:
            found[a["aid"]] = entry
    if len(found) == len(TARGETS):
        break

print("found:", len(found), "of", len(TARGETS))
(BASE / "fix_probe_archives.json").write_text(json.dumps(found, ensure_ascii=False, indent=1))
for aid, q in sorted(TARGETS.items(), key=lambda kv: kv[1]):
    e = found.get(aid)
    if not e:
        print(f"q{q} aid={aid}: NOT FOUND")
        continue
    a = e.get("Archive") or {}
    print(f"q{q} aid={aid} keys={sorted(a.keys())}")
    print(f"   is_only_self={a.get('is_only_self')} state={a.get('state')} tid={a.get('tid')} "
          f"title={a.get('title')!r} entry_keys={sorted(e.keys())} cid_list={e.get('cid_list')}")
