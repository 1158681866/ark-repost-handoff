#!/usr/bin/env python3
import json, time
from pathlib import Path
import requests

BASE = Path(__file__).resolve().parent
cookies = json.loads((BASE / "bili_cookies.json").read_text())
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
      "Referer": "https://member.bilibili.com/york/videoup?new", "Origin": "https://member.bilibili.com"}
s = requests.Session(); s.cookies.update(cookies); s.headers.update(UA)

TARGET = "BV1EVCQzqE3s"
all_arch = []
for pn in range(1, 15):
    r = s.get("https://member.bilibili.com/x/web/archives",
              params={"pn": pn, "ps": 50, "status": "all"}, timeout=30)
    j = r.json()
    if j.get("code") != 0:
        print("archives page", pn, "code", j.get("code"), j.get("message")); break
    audits = (j.get("data") or {}).get("arc_audits") or []
    for e in audits:
        all_arch.append(e)
    print(f"page {pn}: {len(audits)} entries, total so far {len(all_arch)}")
    if len(audits) < 50:
        break
    time.sleep(2)

out = {"total": len(all_arch)}
target = None
for e in all_arch:
    a = e.get("Archive") or {}
    if a.get("bvid") == TARGET:
        target = e
        break

if target:
    a = target.get("Archive") or {}
    print("\n=== TARGET entry keys (outer):", list(target.keys()))
    print("=== TARGET Archive full:")
    print(json.dumps(a, ensure_ascii=False, indent=1))
    for k, v in target.items():
        if k != "Archive":
            print(f"--- outer[{k}]:", json.dumps(v, ensure_ascii=False)[:2000])
    out["target"] = target
else:
    print("TARGET NOT FOUND in", len(all_arch))

# scan for flag-ish fields across all
print("\n=== FIELD SCAN across", len(all_arch), "archives ===")
interesting = ["state", "reject_reason", "reject_reason2", "is_only_self", "copyright",
               "no_reprint", "mission_id", "order_id", "is_360", "up_from", "desc"]
from collections import Counter
state_counter = Counter()
flagged = []
for e in all_arch:
    a = e.get("Archive") or {}
    state_counter[a.get("state")] += 1
    # any non-empty reject/flag fields anywhere in entry
    hits = {}
    def walk(obj, path=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                lk = k.lower()
                if any(t in lk for t in ["reject", "audit", "punish", "limit", "traffic", "risk", "violat", "flow", "desc_v2"]):
                    if v not in (None, "", 0, [], {}):
                        hits[path + k] = v
                walk(v, path + k + ".")
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                walk(v, f"{path}[{i}].")
    walk(e)
    # Archive.state != 0 and != -50 also interesting
    if hits or a.get("state") not in (0, -50, None):
        flagged.append({"bvid": a.get("bvid"), "title": a.get("title"),
                        "pubdate": a.get("pubdate"), "state": a.get("state"),
                        "is_only_self": a.get("is_only_self"), "hits": hits})
print("state distribution:", dict(state_counter))
print("flagged/odd entries:", len(flagged))
for f in flagged:
    print(json.dumps(f, ensure_ascii=False)[:1500])
out["state_dist"] = {str(k): v for k, v in state_counter.items()}
out["flagged"] = flagged

# desc comparison: how many share QQ group / youtube link template
qq = sum(1 for e in all_arch if "427329537" in ((e.get("Archive") or {}).get("desc") or ""))
yt = sum(1 for e in all_arch if "youtube" in ((e.get("Archive") or {}).get("desc") or "").lower())
print(f"\ndesc contains QQ 427329537: {qq}/{len(all_arch)}; contains youtube: {yt}/{len(all_arch)}")
out["desc_qq"] = qq; out["desc_yt"] = yt

# sample descs: target + 2 neighbors by pubdate
archs = [(e.get("Archive") or {}) for e in all_arch]
archs_sorted = sorted(archs, key=lambda a: a.get("pubdate") or 0, reverse=True)
print("\n=== recent 5 descs ===")
for a in archs_sorted[:5]:
    print(a.get("bvid"), a.get("title"), "| state", a.get("state"))
    print(repr(a.get("desc"))[:600])

(BASE / "investigate_o49_flag.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print("\nsaved investigate_o49_flag.json")
