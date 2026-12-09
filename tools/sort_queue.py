import json, subprocess, sys, os
d = json.load(open('backlog_final_v2.json'))
items = []
for author, vids in d['main'].items():
    for v in vids:
        items.append({'author': author, **v})
env = dict(os.environ, PYTHONPATH='pylib')
dates = {}
for i, it in enumerate(items):
    r = subprocess.run([sys.executable, '-m', 'yt_dlp', '--no-check-certificate', '--skip-download',
                        '--print', '%(upload_date)s', f"https://youtu.be/{it['id']}"],
                       capture_output=True, text=True, env=env, timeout=120)
    dt = r.stdout.strip()
    dates[it['id']] = dt if dt and dt != 'NA' else None
    if i % 30 == 0: print(f'{i}/{len(items)}', flush=True)
for it in items:
    it['upload_date'] = dates.get(it['id'])
items.sort(key=lambda x: (x['upload_date'] or '99999999'))
json.dump(items, open('queue_chronological.json', 'w'), ensure_ascii=False, indent=1)
lines = ['# 待补队列（按原视频发布时间从旧到新）', '']
for i, it in enumerate(items, 1):
    dur = int(it['duration'] or 0)
    dt = it['upload_date'] or '日期未知'
    dt = f'{dt[:4]}-{dt[4:6]}-{dt[6:]}' if len(dt) == 8 else dt
    note = f" [{it['note']}]" if it.get('note') else ''
    lines.append(f"{i}. [{it['author']}] {it['title']}（{dt}，{dur//60}分{dur%60:02d}秒）{note} https://youtu.be/{it['id']}")
open('/home/hatch/workspace/your_files/youtube-to-bilibili-etholdir/待补队列_按发布时间.md', 'w').write('\n'.join(lines))
print('done:', len(items), 'dated:', sum(1 for x in items if x['upload_date']))
