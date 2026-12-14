#!/usr/bin/env python3
"""Fast-track driver: wait download -> mux -> draft -> submit -> finish.
Usage: fasttrack_driver.py <vid> <expected_video_bytes> <duration_sec>
Title/tag/cover from work/<vid>/draft_config.json. No collection (fast-track).
Submit/finish scripts are generated from the proven oPaBkK5F3MI templates with
constants replaced (longest tokens first), then grep-checked for stale IDs."""
import json, os, re, subprocess, sys, time
from pathlib import Path

BASE = Path('/home/hatch/workspace/youtube_to_bilibili/tools')
WORK = BASE.parent / 'work'
VID = sys.argv[1]
EXPECTED = int(sys.argv[2])
DURATION = int(sys.argv[3])
W = WORK / VID
cfg = json.loads((W / 'draft_config.json').read_text())
TITLE = cfg['title']

def log(m):
    print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)

def run(cmd, **kw):
    log('RUN ' + ' '.join(str(c) for c in cmd))
    r = subprocess.run(cmd, **kw)
    log(f"rc={r.returncode}")
    return r.returncode

# 1. wait for segments (seg_dl.py running detached; .bin appear when complete)
deadline = time.time() + 4 * 3600
while True:
    bins = [W / f'seg_{i}.bin' for i in range(1, 9)]
    if all(b.exists() for b in bins) and sum(b.stat().st_size for b in bins) == EXPECTED:
        break
    parts = sum((W / f'seg_{i}.part').stat().st_size for i in range(1, 9)
                if (W / f'seg_{i}.part').exists())
    done = sum(b.stat().st_size for b in bins if b.exists())
    log(f"download progress {(done + parts) / 1e6:.0f}/{EXPECTED / 1e6:.0f} MB")
    if time.time() > deadline:
        log('STUCK download timeout'); sys.exit(7)
    # if seg_dl died with partials and no curl running for this vid, relaunch resume:
    # fold .part -> .bin first (resume trap rule), then re-run seg_dl
    ps = subprocess.run(['pgrep', '-af', f'seg_dl.py {VID}'], capture_output=True, text=True)
    if ps.returncode != 0:
        log('seg_dl not running; folding parts and relaunching')
        for i in range(1, 9):
            part, binf = W / f'seg_{i}.part', W / f'seg_{i}.bin'
            if part.exists() and part.stat().st_size:
                with open(binf, 'ab') as o, open(part, 'rb') as f:
                    while True:
                        b = f.read(1 << 20)
                        if not b: break
                        o.write(b)
                part.unlink()
        with open(W / 'seg_dl_resume.log', 'ab') as lf:
            subprocess.Popen(['python3', str(W / 'seg_dl.py'), VID, str(W),
                              '400' if VID == 'nuWuI4trJAE' else '401'],
                             stdout=lf, stderr=lf, start_new_session=True)
    time.sleep(60)
log('ALL_SEGMENTS_OK verified by size')

# 2. assemble + mux
src = W / 'video_src.mp4'
if not src.exists() or src.stat().st_size != EXPECTED:
    with open(src, 'wb') as o:
        for i in range(1, 9):
            with open(W / f'seg_{i}.bin', 'rb') as f:
                while True:
                    b = f.read(1 << 20)
                    if not b: break
                    o.write(b)
assert src.stat().st_size == EXPECTED
out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries',
                      'stream=codec_name,width,height,r_frame_rate',
                      '-show_entries', 'format=duration,size',
                      '-of', 'default=noprint_wrappers=1', str(src)],
                     capture_output=True, text=True)
log('src probe:\n' + out.stdout)
bili = W / 'video_bilibili.mp4'
if not bili.exists():
    rc = run(['ffmpeg', '-y', '-v', 'error', '-i', str(src), '-i', str(W / 'audio251.webm'),
              '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
              '-movflags', '+faststart', str(bili)])
    assert rc == 0
out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries',
                      'stream=codec_name,width,height', '-show_entries', 'format=duration,size',
                      '-of', 'default=noprint_wrappers=1', str(bili)],
                     capture_output=True, text=True)
log('bili probe:\n' + out.stdout)
for t in (10, DURATION // 2, DURATION - 20):
    rc = run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', str(bili),
              '-frames:v', '1', '-f', 'null', '-'])
    assert rc == 0, f'frame probe {t} failed'
    log(f'frame@{t} OK')
log('MUX_OK')

# 3. draft upload (resumable, chunk concurrency 6 in script)
if not (W / 'draft_id.txt').exists():
    rc = run(['python3', str(W / 'resumable_draft.py'), str(W)])
    if rc != 0:
        log('STUCK draft upload'); sys.exit(7)
DID = int((W / 'draft_id.txt').read_text().strip())
log(f'draft_id={DID}')

# verify draft
import requests
cookies = json.loads((BASE / 'bili_cookies.json').read_text())
s = requests.Session(); s.cookies.update(cookies)
s.headers.update({'User-Agent': 'Mozilla/5.0', 'Referer': 'https://member.bilibili.com/'})
dl = s.get('https://member.bilibili.com/x/vupre/web/draft/list', timeout=30).json().get('data') or []
mine = [d for d in dl if d['id'] == DID]
assert mine and mine[0].get('validate') is True, mine
v = s.get('https://member.bilibili.com/x/vupre/web/draft/view',
          params={'id': DID}, timeout=30).json()['data']
log(f"draft view title={v.get('title')} tid={v.get('tid')} season={v.get('season_id')} "
    f"tag={v.get('tag')} desc_link={(v.get('desc') or '').count(VID)} cover={v.get('cover')}")
assert v.get('title') == TITLE and v.get('tid') == 65 and not v.get('season_id')
assert (v.get('desc') or '').count(VID) == 1
assert 'bfs/article' in (v.get('cover') or '')
CID_DRAFT = (v.get('videos') or [{}])[0].get('cid')
log(f'DRAFT_VERIFIED {DID} cid={CID_DRAFT}')

# 4. generate submit script from template
tpl = (BASE / 'submit_fast_oPaBkK5F3MI_run.py').read_text()
gen = tpl.replace('submit_fast_oPaBkK5F3MI_run.json', f'submit_fast_{VID}_run.json')
gen = gen.replace('4252705', str(DID))
gen = gen.replace('44380784437', str(CID_DRAFT))
gen = gen.replace('方舟生存飞升 龙之国度40个新特性一览', TITLE)
gen = gen.replace('oPaBkK5F3MI', VID)
assert 'oPaBkK5F3MI' not in gen and '4252705' not in gen and 'requestg' not in gen
submit_py = BASE / f'submit_fast_{VID}_run.py'
submit_py.write_text(gen)
rc = run(['python3', str(submit_py)])
if rc != 0:
    log('STUCK submit'); sys.exit(rc)
sub = json.loads((BASE / f'submit_fast_{VID}_run.json').read_text())
AID, BVID, CID = sub['aid'], sub['bvid'], sub['cid']
log(f'SUBMITTED {BVID} aid={AID} cid={CID}')

# 5. generate finish script from template
tpl = (BASE / 'finish_fast_oPaBkK5F3MI_run.py').read_text()
gen = tpl.replace('finish_fast_oPaBkK5F3MI_run.json', f'finish_fast_{VID}_run.json')
gen = gen.replace('117771174216572', str(AID))
gen = gen.replace('BV1PqCfzNEyD', BVID)
gen = gen.replace('44380784437', str(CID))
gen = gen.replace('DURATION = 974', f'DURATION = {DURATION}')
gen = gen.replace('方舟生存飞升 龙之国度40个新特性一览', TITLE)
gen = gen.replace('龙之国度40个新特性一览', TITLE.replace('方舟生存飞升 ', ''))
gen = gen.replace('oPaBkK5F3MI', VID)
# post-flip subtitle check must also accept view endpoint (flicker rule)
gen = gen.replace('if any(str(x).startswith("zh") for x in lans if x):\n        listed_post = True',
                  'if any(str(x).startswith("zh") for x in lans if x) or view_zh_present():\n        listed_post = True')
assert 'oPaBkK5F3MI' not in gen and 'BV1PqCfzNEyD' not in gen and 'requestg' not in gen
finish_py = BASE / f'finish_fast_{VID}_run.py'
finish_py.write_text(gen)
rc = run(['python3', str(finish_py)])
log(f'FINISH rc={rc}')
fin = json.loads((BASE / f'finish_fast_{VID}_run.json').read_text())
print('DRIVER_RESULT ' + json.dumps(
    {'vid': VID, 'title': TITLE, 'bvid': BVID, 'aid': AID, 'finish_rc': rc,
     'ok': fin.get('ok'), 'flipped': fin.get('flipped_public'),
     'pubdate_cst': fin.get('pubdate_cst'),
     'subtitle_cues': fin.get('subtitle_cues'),
     'subtitle_listed_public': fin.get('subtitle_listed_public'),
     'season_final': fin.get('season_final'), 'mods': fin.get('mods_check'),
     'draft_gone': fin.get('draft_gone')}, ensure_ascii=False), flush=True)
sys.exit(0 if fin.get('flipped_public') else 6)
