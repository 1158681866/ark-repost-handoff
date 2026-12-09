#!/usr/bin/env python3
"""Dub the first N seconds of the video with a built-in TTS voice.

Per-cue synthesis -> tempo-fit into each cue's window -> absolute-timeline
mix -> mux onto the video segment (original audio replaced).
Usage: make_dub_demo.py <voice_id> <tag> [seconds]
"""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

WORK = Path.home() / "workspace/youtube_to_bilibili/work/9oPHQyZdDSs"
TTS = "/opt/hatch/bin/tts"


def parse_srt(path):
    raw = path.read_text(encoding="utf-8")
    cues = []
    for m in re.finditer(
        r"(\d\d):(\d\d):(\d\d),(\d+) --> (\d\d):(\d\d):(\d\d),(\d+)\n(.+?)(?=\n\n|\Z)",
        raw, re.S,
    ):
        g = m.groups()
        start = int(g[0]) * 3600 + int(g[1]) * 60 + int(g[2]) + int(g[3]) / 1000
        end = int(g[4]) * 3600 + int(g[5]) * 60 + int(g[6]) + int(g[7]) / 1000
        cues.append((start, end, " ".join(g[8].split())))
    return cues


def dur(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True,
    )
    return float(out.stdout.strip())


def main():
    voice, tag = sys.argv[1], sys.argv[2]
    total = float(sys.argv[3]) if len(sys.argv) > 3 else 185.0
    out_dir = WORK / f"dub_demo_{tag}"
    out_dir.mkdir(exist_ok=True)
    cues = [c for c in parse_srt(WORK / "full_zh_fixed.srt") if c[0] < total - 2]
    print(f"{tag}: {len(cues)} cues, voice {voice}", flush=True)

    fitted = []
    for i, (start, end, text) in enumerate(cues):
        raw_mp3 = out_dir / f"cue_{i:03d}_raw.mp3"
        if not raw_mp3.exists():
            r = subprocess.run(
                [TTS, "speak", "--output", str(raw_mp3), "--language", "zh-CN",
                 "--voice", voice, "--text-stdin"],
                input=text, capture_output=True, text=True, timeout=180,
            )
            if r.returncode != 0:
                print(f"cue {i} TTS failed: {r.stdout[-200:]} {r.stderr[-200:]}", flush=True)
                continue
        window = end - start
        d = dur(raw_mp3)
        tempo = min(max(d / window, 0.9), 1.35) if d > window else 1.0
        fit_wav = out_dir / f"cue_{i:03d}_fit.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(raw_mp3),
             "-af", f"atempo={tempo:.3f}", "-ar", "44100", str(fit_wav)],
            check=True,
        )
        fitted.append((start, fit_wav))
        print(f"cue {i}: win {window:.1f}s raw {d:.1f}s tempo {tempo:.2f}", flush=True)

    # absolute-timeline mix over silence
    inputs = ["-f", "lavfi", "-t", str(total), "-i", "anullsrc=r=44100:cl=stereo"]
    for _, w in fitted:
        inputs += ["-i", str(w)]
    fc = ["[0:a]volume=0[base]"]
    labels = ["[base]"]
    for j, (start, _) in enumerate(fitted):
        ms = int(start * 1000)
        fc.append(f"[{j+1}:a]adelay={ms}|{ms}[c{j}]")
        labels.append(f"[c{j}]")
    fc.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0[aout]")
    track = out_dir / "track.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex",
         ";".join(fc), "-map", "[aout]", "-t", str(total), str(track)],
        check=True,
    )

    out_mp4 = WORK / f"dub_demo_{tag}.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(WORK / "video_bilibili_720p.mp4"),
         "-i", str(track), "-map", "0:v", "-map", "1:a", "-t", str(total),
         "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", str(out_mp4)],
        check=True,
    )
    print(f"{tag}: DONE -> {out_mp4} ({out_mp4.stat().st_size/1e6:.1f} MB)", flush=True)


if __name__ == "__main__":
    main()
