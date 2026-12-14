#!/usr/bin/env python3
"""Parallel range download of format 401 for a video, from byte 0.
Usage: seg_dl.py <video_id> <workdir>
8 segments -> seg_1..seg_8.bin in the workdir; each verified by exact size.
State is fully recoverable from segment file sizes (segments tile [0,total));
a partial seg_i.part is the downloaded prefix of seg_i's remainder: rename it
to seg_i.bin before re-running to resume from it."""
import os, subprocess, sys
from pathlib import Path

VID = sys.argv[1]
W = Path(sys.argv[2])
TOOLS = Path('/home/hatch/workspace/youtube_to_bilibili/tools')

env = dict(os.environ); env['PYTHONPATH'] = 'pylib'
url = None
for attempt in range(3):
    out = subprocess.run(['python3', '-m', 'yt_dlp', '--no-check-certificate', '-g', '-f', sys.argv[3],
                          f'https://youtu.be/{VID}'],
                         capture_output=True, text=True, cwd=TOOLS, env=env, timeout=120)
    lines = [l for l in out.stdout.strip().splitlines() if 'googlevideo' in l]
    if lines:
        url = lines[0]; break
    print(f'-g attempt {attempt+1} failed, retrying', flush=True)
assert url, 'could not get signed url after 3 attempts'
(W / f'f{sys.argv[3]}_url.txt').write_text(url)

h = subprocess.run(['curl', '-sIL', '-r', '0-0', url], capture_output=True, text=True, timeout=60)
total = None
for line in h.stdout.splitlines():
    if line.lower().startswith('content-range:'):
        total = int(line.rsplit('/', 1)[1])
assert total, f'no content-range: {h.stdout[:400]}'
print(f'total={total}', flush=True)

N = 8
step = total // N
procs = []
for i in range(N):
    s_ = i * step
    e_ = total - 1 if i == N - 1 else (i + 1) * step - 1
    seg = W / f'seg_{i+1}.bin'
    expected = e_ - s_ + 1
    if seg.exists() and seg.stat().st_size == expected:
        print(f'seg {i+1} already complete', flush=True)
        continue
    have = seg.stat().st_size if seg.exists() else 0
    assert have < expected
    tmp = W / f'seg_{i+1}.part'
    p = subprocess.Popen(['curl', '-s', '-L', '--retry', '5', '--retry-delay', '3',
                          '-r', f'{s_+have}-{e_}', '-o', str(tmp), url])
    procs.append((i + 1, p, seg, tmp, expected, have))
    print(f'seg {i+1} launched {s_+have}-{e_} (need {expected-have} more)', flush=True)

ok = True
for i, p, seg, tmp, expected, have in procs:
    rc = p.wait()
    got = tmp.stat().st_size if tmp.exists() else -1
    if got == expected - have:
        with open(seg, 'ab') as out_f, open(tmp, 'rb') as in_f:
            while True:
                b = in_f.read(1 << 20)
                if not b:
                    break
                out_f.write(b)
        tmp.unlink()
        final = seg.stat().st_size
        print(f'seg {i} assembled size={final} {"OK" if final == expected else "MISMATCH"}', flush=True)
        ok = ok and final == expected
    else:
        print(f'seg {i} FAILED rc={rc} got={got} expected={expected-have}', flush=True)
        ok = False
print('ALL_SEGMENTS_OK' if ok else 'SEGMENT_FAILURE', flush=True)
sys.exit(0 if ok else 1)
