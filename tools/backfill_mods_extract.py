import json, re
from pathlib import Path
BASE = Path(__file__).resolve().parent

LINK = re.compile(r"(steamcommunity\.com|curseforge\.com|ark\.wiki|overwolf\.com)", re.I)
HEAD = re.compile(r"(mod\s*list|mods?\s+used|used\s+mods?|mods?\s*:|skins?\s*:|skin\s*list|workshop|modded|模组|皮肤|mod清单|mod列表)", re.I)

def candidates(text, source):
    if not text: return []
    lines = text.split("\n")
    hits = []
    for i, ln in enumerate(lines):
        if LINK.search(ln) or (HEAD.search(ln) and len(ln) < 120):
            lo = max(0, i-1); hi = min(len(lines), i+14)
            hits.append({"from": source, "line": i, "block": "\n".join(lines[lo:hi])})
    # dedupe overlapping blocks
    out = []
    for h in hits:
        if out and h["from"] == out[-1]["from"] and h["line"] - out[-1]["line"] < 14:
            continue
        out.append(h)
    return out

srcs = json.loads((BASE / "backfill_mods_sources.json").read_text())
report = []
for r in srcs:
    cands = candidates(r.get("description") or "", "desc")
    pc = (r.get("pinned_comment") or {}).get("text") or ""
    cands += candidates(pc, "pinned")
    report.append({"bvid": r["bvid"], "source_id": r["source_id"], "title": r["title"],
                   "fetch_error": r.get("fetch_error"), "n_candidates": len(cands),
                   "candidates": cands})
(BASE / "backfill_mods_candidates.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
with_c = [r for r in report if r["n_candidates"]]
errs = [r for r in report if r.get("fetch_error")]
print(f"total {len(report)} | with candidates {len(with_c)} | fetch errors {len(errs)}")
for r in with_c:
    print("CAND", r["bvid"], r["source_id"], r["title"], "blocks:", r["n_candidates"])
for r in errs:
    print("ERR ", r["bvid"], r["source_id"], (r["fetch_error"] or "")[-120:].replace("\n"," "))
