#!/usr/bin/env python3
"""Redraw Frodo Zuffin cover (ivnpWEybK1g) into Chinese, locally.

Image redraw tool refused 2026-12-14. Fallback per covers.md:
mask yellow letters + black stroke, diffusion inpaint, typeset
Chinese in Noto Sans CJK SC Bold, yellow with black stroke,
same position/size. Zuffin (white) and ARK DRAGONTOPIA logo untouched.

Measured on 1280x720 original:
  EASY yellow y51-223  x31-543 -> 轻松 yellow
  TAME yellow y262-427 x26-558 -> 驯服 yellow
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SRC = "/home/hatch/workspace/youtube_to_bilibili/work/ivnpWEybK1g/cover_orig.jpg"
OUT = "/home/hatch/workspace/youtube_to_bilibili/covers/zh_ivnpWEybK1g.jpg"
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
RX0, RY0, RX1, RY1 = 0, 30, 580, 450

img = Image.open(SRC).convert("RGB")
arr = np.array(img).astype(np.float64)
reg = arr[RY0:RY1, RX0:RX1]
yellow = (reg[:, :, 0] > 200) & (reg[:, :, 1] > 160) & (reg[:, :, 2] < 100)
dark = reg.max(axis=2) < 70  # black letter stroke
mask = yellow | dark
for _ in range(3):
    dil = mask.copy()
    dil[1:, :] |= mask[:-1, :]; dil[:-1, :] |= mask[1:, :]
    dil[:, 1:] |= mask[:, :-1]; dil[:, :-1] |= mask[:, 1:]
    mask = dil
print("masked pixels:", int(mask.sum()))

work = reg.copy()
for c in range(3):
    work[:, :, c][mask] = work[:, :, c][~mask].mean()
for _ in range(1500):
    avg = (np.roll(work, 1, 0) + np.roll(work, -1, 0) +
           np.roll(work, 1, 1) + np.roll(work, -1, 1)) / 4.0
    for c in range(3):
        work[:, :, c][mask] = avg[:, :, c][mask]
arr[RY0:RY1, RX0:RX1] = work
out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
d = ImageDraw.Draw(out)

YELLOW = (255, 213, 0)

def draw_fit(text, target_w, left_x, center_y, fill, stroke=10):
    size = 280
    while size > 10:
        f = ImageFont.truetype(FONT, size, index=2)
        box = d.textbbox((0, 0), text, font=f, stroke_width=stroke)
        if box[2] - box[0] <= target_w:
            break
        size -= 2
    w, h = box[2] - box[0], box[3] - box[1]
    x = left_x - box[0]
    y = center_y - h / 2 - box[1]
    d.text((x, y), text, font=f, fill=fill, stroke_width=stroke,
           stroke_fill=(0, 0, 0))
    print(text, "size", size, "box", w, h)

draw_fit("轻松", 512, 26, 137, YELLOW)
draw_fit("驯服", 532, 21, 344, YELLOW)

out.save(OUT, quality=93)
print("saved", OUT)
