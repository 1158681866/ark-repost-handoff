import re, sys, math
from pathlib import Path

CAP = 90  # max total chars (zh + en) per cue

def parse(path):
    text = Path(path).read_text(encoding='utf-8-sig')
    cues = []
    for b in re.split(r'\n\s*\n', text.strip()):
        lines = [l for l in b.strip().splitlines() if l.strip()]
        if len(lines) < 2: continue
        m = re.match(r'(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)', lines[1])
        if not m: continue
        g = [int(x) for x in m.groups()]
        cues.append((g[0]*3600+g[1]*60+g[2]+g[3]/1000, g[4]*3600+g[5]*60+g[6]+g[7]/1000, lines[2:]))
    return cues

def split_en(s, n):
    words = s.split(' ')
    target = len(s) / n
    chunks, cur = [], ''
    for w in words:
        if cur and len(cur) + 1 + len(w) > target and len(chunks) < n - 1:
            chunks.append(cur); cur = w
        else:
            cur = (cur + ' ' + w) if cur else w
    if cur: chunks.append(cur)
    return chunks

def split_zh(s, n):
    if n == 1 or not s: return [s]
    target = len(s) / n
    chunks, i = [], 0
    for k in range(n - 1):
        want = int(round(target * (k + 1)))
        best = want
        for j in range(max(i + 1, want - 8), min(len(s) - 1, want + 8)):
            if s[j] in '，。、；：？！,. ':
                best = j + 1; break
        chunks.append(s[i:best]); i = best
    chunks.append(s[i:])
    return [c for c in chunks if c != ''] or [s]

def fmt(t):
    ms = int(round(t * 1000))
    return f"{ms//3600000:02d}:{(ms//60000)%60:02d}:{(ms//1000)%60:02d},{ms%1000:03d}"

def main():
    src = Path(sys.argv[1]); dst = Path(sys.argv[2])
    cues = parse(src)
    out, split_count = [], 0
    for start, end, lines in cues:
        zh = lines[0] if lines else ''
        en = lines[1] if len(lines) > 1 else ''
        total = len(zh) + len(en)
        if total <= CAP:
            out.append((start, end, lines)); continue
        n0 = math.ceil(total / CAP)
        zc = ec = None
        for n in range(n0, n0 + 8):
            a = split_zh(zh, n) if zh else []
            b = split_en(en, n) if en else []
            if len(a) != len(b): continue
            if all(len(x) + len(y) <= CAP for x, y in zip(a, b)):
                zc, ec = a, b; break
        if zc is None:
            n = n0 + 8
            a = split_zh(zh, n) if zh else []
            b = split_en(en, n) if en else []
            m2 = max(len(a), len(b))
            a += [''] * (m2 - len(a)); b += [''] * (m2 - len(b))
            zc, ec = a, b
        split_count += 1
        m = len(zc)
        weights = [max(len(e), 1) for e in ec]
        wsum = sum(weights); dur = end - start; t = start
        for k in range(m):
            t2 = end if k == m - 1 else t + dur * weights[k] / wsum
            new_lines = [x for x in (zc[k], ec[k]) if x]
            out.append((t, t2, new_lines)); t = t2
    blocks = []
    for i, (s, e, lines) in enumerate(out, 1):
        blocks.append(f"{i}\n{fmt(s)} --> {fmt(e)}\n" + "\n".join(lines))
    dst.write_text("\n\n".join(blocks) + "\n", encoding='utf-8')
    mx = max(len(''.join(l)) for _, _, l in out)
    print(f"{src.name}: {len(cues)} cues -> {len(out)} cues ({split_count} split), max cue chars {mx}")

if __name__ == "__main__":
    main()
