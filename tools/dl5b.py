import json, subprocess, sys, os, time
env = dict(os.environ, PYTHONPATH='pylib')
PICKS = ['Zu2E9kQDFDg', '2Iq0B9-JhWU', 'm8vlxJQ-GFU', 'WPBJocFTGSA', 'ENOrcDZWzuw']
CAP = 8_000_000_000
def get_meta(vid):
    for attempt in range(3):
        r = subprocess.run([sys.executable, '-m', 'yt_dlp', '--no-check-certificate', '-J', f'https://youtu.be/{vid}'],
                           capture_output=True, text=True, env=env, timeout=300)
        try:
            m = json.loads(r.stdout)
            if m and m.get('formats'): return m
        except Exception: pass
        print(f'{vid}: meta attempt {attempt+1} failed, retrying', flush=True)
        time.sleep(5)
    return None
for vid in PICKS:
    wd = f'/home/hatch/workspace/youtube_to_bilibili/work/{vid}'
    os.makedirs(wd, exist_ok=True)
    meta = get_meta(vid)
    if not meta:
        print(f'{vid}: META FAILED, skipping', flush=True); continue
    json.dump(meta, open(f'{wd}/meta.json', 'w'), ensure_ascii=False)
    vids = [f for f in meta['formats'] if f.get('vcodec') not in (None, 'none')]
    def sz(f): return f.get('filesize') or f.get('filesize_approx') or 0
    vids.sort(key=lambda f: (f.get('height') or 0, f.get('fps') or 0, f.get('tbr') or 0), reverse=True)
    chosen = next((f for f in vids if 0 < sz(f) <= CAP), None)
    if chosen is None:
        at1080 = [f for f in vids if (f.get('height') or 0) <= 1080]
        chosen = at1080[0] if at1080 else vids[-1]
    print(f"{vid}: {meta['title'][:50]} | fmt {chosen['format_id']} {chosen.get('width')}x{chosen.get('height')} {chosen.get('vcodec')} ~{sz(chosen)/1e9:.2f}GB", flush=True)
    subprocess.run([sys.executable, '-m', 'yt_dlp', '--no-check-certificate',
                    '--write-auto-subs', '--sub-langs', 'en.*', '--sub-format', 'vtt', '--skip-download',
                    '-o', f'{wd}/subs', f'https://youtu.be/{vid}'], env=env, timeout=600, capture_output=True)
    r = subprocess.run([sys.executable, '-m', 'yt_dlp', '--no-check-certificate',
                        '-f', f"{chosen['format_id']}+ba/b", '--merge-output-format', 'mp4',
                        '-o', f'{wd}/video.%(ext)s', f'https://youtu.be/{vid}'],
                       env=env, timeout=7200, capture_output=True, text=True)
    print(f'{vid}: download rc={r.returncode}', flush=True)
    if r.returncode != 0: print(r.stderr[-400:], flush=True)
print('ALL DONE', flush=True)
