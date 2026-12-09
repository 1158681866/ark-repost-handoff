import json, subprocess, sys, os, time
env = dict(os.environ, PYTHONPATH='pylib')
src = json.load(open('nontut_sources.json'))
by_chan = {}
for it in src:
    if it.get('channel_url') and it.get('yt'):
        by_chan.setdefault(it['channel_url'], []).append(it['yt'])
def flat(url, tries=4):
    for a in range(tries):
        r = subprocess.run([sys.executable, '-m', 'yt_dlp', '--no-check-certificate', '--flat-playlist', '-J', url],
                           capture_output=True, text=True, env=env, timeout=600)
        try:
            d = json.loads(r.stdout)
            if d and d.get('entries'): return d['entries']
        except Exception: pass
        print('retry', url, a+1, flush=True); time.sleep(8)
    return []
result = {}
for chan, ids in by_chan.items():
    entries = flat(chan + '/videos')
    print(chan, 'entries:', len(entries), flush=True)
    idset = set(ids)
    newer = []
    hit = False
    for e in entries:
        if e.get('id') in idset:
            hit = True; break
        newer.append({"id": e.get('id'), "title": e.get('title'), "duration": e.get('duration')})
    result[chan] = {"known_sources": ids, "cutoff_found": hit, "newer": newer}
    print('  newer than newest known source:', len(newer), 'cutoff_found:', hit, flush=True)
json.dump(result, open('others_scan.json', 'w'), ensure_ascii=False, indent=1)
print('SCAN DONE', flush=True)
