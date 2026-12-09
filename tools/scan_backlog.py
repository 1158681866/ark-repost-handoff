import json, subprocess, sys, os
posted = set(json.load(open('roster_video_ids.json')))
authors = {
    'Etholdir': '@Etholdir', 'Chasun_': '@chasun_', 'LolsAtLance': '@LolsAtLance',
    'Savkyn': '@savkyn', 'HigginsEvolved': '@HigginsEvolved',
    'Willow': '@Willow-Playsgames', 'Ralkius': '@Ralkius',
}
env = dict(os.environ, PYTHONPATH='pylib')
result = {}
for name, handle in authors.items():
    r = subprocess.run([sys.executable, '-m', 'yt_dlp', '--no-check-certificate', '--flat-playlist',
                        '--playlist-end', '250', '--print', '%(id)s\t%(duration)s\t%(title)s',
                        f'https://www.youtube.com/{handle}/videos'],
                       capture_output=True, text=True, env=env, timeout=600)
    backlog, hit = [], False
    for line in r.stdout.splitlines():
        parts = line.split('\t')
        if len(parts) < 3: continue
        vid, dur, title = parts[0], parts[1], '\t'.join(parts[2:])
        if vid in posted:
            hit = True
            break
        backlog.append({'id': vid, 'duration': dur, 'title': title})
    result[name] = {'backlog': backlog, 'reached_posted': hit, 'scanned': len(backlog)}
    print(f'{name}: backlog={len(backlog)} reached_posted={hit}', flush=True)
json.dump(result, open('backlog_scan.json', 'w'), ensure_ascii=False, indent=1)
