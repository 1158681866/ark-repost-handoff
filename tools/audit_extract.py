import json, re
from pathlib import Path
BASE = Path('.')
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
    out = []
    for h in hits:
        if out and h["from"] == out[-1]["from"] and h["line"] - out[-1]["line"] < 14:
            continue
        out.append(h)
    return out
srcs = json.loads((BASE / "audit_sources.json").read_text())
for r in srcs:
    cands = candidates(r.get("description") or "", "desc")
    pc = (r.get("pinned_comment") or {}).get("text") or ""
    cands += candidates(pc, "pinned")
    print("="*20, r["label"], r["source_id"], "cands:", len(cands), "pinned_by:", (r.get("pinned_comment") or {}).get("author"))
    for c in cands:
        print("--- from", c["from"], "line", c["line"])
        print(c["block"])
