import whisper, sys
model = whisper.load_model("base")
for v in ["2Iq0B9-JhWU", "m8vlxJQ-GFU"]:
    for pct in [20, 50, 80]:
        p = f"/home/hatch/workspace/youtube_to_bilibili/work/{v}/probe_{pct}.wav"
        r = model.transcribe(p, language="en", fp16=False, verbose=False)
        txt = " ".join(s["text"].strip() for s in r["segments"])[:150]
        print(f"{v} @{pct}%: nseg={len(r['segments'])} | {txt}", flush=True)
print("PROBE DONE", flush=True)
