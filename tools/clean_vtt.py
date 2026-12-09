import re, sys, json

def ts2s(t):
    h, m, s = t.split(':')
    return int(h)*3600 + int(m)*60 + float(s)

def clean(vtt_path):
    txt = open(vtt_path, encoding='utf-8', errors='ignore').read()
    cues = []
    for block in txt.split('\n\n'):
        m = re.search(r'(\d\d:\d\d:\d\d\.\d+) --> (\d\d:\d\d:\d\d\.\d+)', block)
        if not m: continue
        lines = [re.sub(r'<[^>]+>', '', l).strip() for l in block.splitlines() if l.strip() and '-->' not in l and not l.startswith(('WEBVTT','Kind:','Language:'))]
        text = ' '.join(lines).strip()
        if text: cues.append((ts2s(m.group(1)), ts2s(m.group(2)), text))
    # dedupe rolling captions: keep the longest version of each repeated prefix chain
    words = []
    for start, end, text in cues:
        ws = text.split()
        # drop words already emitted that match the tail of the stream
        tail = [w for _, w in words[-len(ws):]] if words else []
        k = 0
        for i in range(1, len(ws)+1):
            if [w for _, w in words[-i:]] == ws[:i]: k = i
        for w in ws[k:]:
            words.append((start, w))
    # sentence split
    sentences = []
    cur = []
    for t, w in words:
        cur.append((t, w))
        if re.search(r'[.!?]["\']?$', w) and len(cur) >= 2:
            sentences.append(cur); cur = []
    if cur: sentences.append(cur)
    out = []
    for s in sentences:
        text = ' '.join(w for _, w in s)
        out.append({'start': round(s[0][0], 2), 'text': text})
    for i, s in enumerate(out):
        s['end'] = round(out[i+1]['start'] if i+1 < len(out) else s['start'] + 3.0, 2)
    return out

if __name__ == '__main__':
    sents = clean(sys.argv[1])
    json.dump(sents, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
    print(f'{len(sents)} sentences, {sum(len(s["text"].split()) for s in sents)} words')
