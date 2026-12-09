#!/usr/bin/env python3
"""Native-Chinese Kokoro sample: first 2 cues of the Western Mine SRT.
Writes kokoro_sample_zf.wav (female zf_xiaobei) and kokoro_sample_zm.wav
(male zm_yunjian) + timings to kokoro_sample.log. CPU-only venv."""
import time, sys
from pathlib import Path
sys.path.insert(0, "/home/hatch/workspace/youtube_to_bilibili/tools/kokoro_venv/lib/python3.12/site-packages")
t0 = time.time()
from kokoro import KPipeline
import soundfile as sf
print(f"import done {time.time()-t0:.1f}s", flush=True)
texts = [
    "今天给大家展示怎么在《方舟：生存飞升》里，建造这座灵感来自《荒野大镖客2》的西部矿场。",
    "这座建筑颜值很在线，风格特别搭，很适合当采矿前哨站，在矿场旁边配一个聚落正好。",
]
out = Path("/home/hatch/workspace/youtube_to_bilibili/work/9oPHQyZdDSs")
for voice, tag in [("zf_xiaobei", "zf"), ("zm_yunjian", "zm")]:
    t1 = time.time()
    pipe = KPipeline(lang_code="z")
    print(f"pipeline {tag} ready {time.time()-t1:.1f}s", flush=True)
    t2 = time.time()
    audio = []
    for text in texts:
        gen = pipe(text, voice=voice)
        for _, _, a in gen:
            audio.append(a)
    import numpy as np
    wav = np.concatenate(audio)
    sf.write(out / f"kokoro_sample_{tag}.wav", wav, 24000)
    dur = len(wav) / 24000
    print(f"{tag} voice={voice} synth {time.time()-t2:.1f}s audio {dur:.1f}s "
          f"realtime_factor {(time.time()-t2)/dur:.2f}x", flush=True)
print(f"ALL DONE total {time.time()-t0:.1f}s", flush=True)
