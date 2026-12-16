#!/usr/bin/env python3
"""Redraw q72 cover (n9w_DZL3gw4) into Chinese, locally.

Image redraw tool refused (integrity_check_failed) on prep and again
2026-12-14. Fallback per covers.md: deviation-mask diffusion inpaint
removes the English lines, then typeset Chinese in Noto Sans CJK SC
Bold with black stroke, same positions/colours. ARK logo untouched.

Measured on 1280x720 original:
  BRONTO yellow y318-381 x92-418 -> 雷龙基地 yellow
  BASE   white  y403-510         -> 建造 white
  GUIDE  yellow y527-616 x92-418 -> 教程 yellow
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC = "/home/hatch/workspace/youtube_to_bilibili/work/n9w_DZL3gw4/cover_orig.jpg"
OUT = "/home/hatch/workspace/youtube_to_bilibili/covers/zh_n9w_DZL3gw4.jpg"
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
RX0, RY0, RX1, RY1 = 70, 300, 445, 635

img = Image.open(SRC).convert("RGB")
arr = np.array(img).astype(np.float64)
lum = arr.mean(axis=2)
blur = np.array(img.filter(ImageFilter.GaussianBlur(7)).convert("L")).astype(np.float64)
region = lum[RY0:RY1, RX0:RX1]
mask = np.abs(region - blur[RY0:RY1, RX0:RX1]) > 22
for _ in range(2):
    dil = mask.copy()
    dil[1:, :] |= mask[:-1, :]; dil[:-1, :] |= mask[1:, :]
    dil[:, 1:] |= mask[:, :-1]; dil[:, :-1] |= mask[:, 1:]
    mask = dil
print("masked pixels:", int(mask.sum()))

work = arr[RY0:RY1, RX0:RX1].copy()
for c in range(3):
    work[:, :, c][mask] = work[:, :, c][~mask].mean()
for _ in range(1200):
    avg = (np.roll(work,1,0)+np.roll(work,-1,0)+np.roll(work,1,1)+np.roll(work,-1,1))/4.0
    for c in range(3):
        work[:, :, c][mask] = avg[:, :, c][mask]
arr[RY0:RY1, RX0:RX1] = work
out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
d = ImageDraw.Draw(out)

YELLOW = (255, 213, 0)
WHITE = (255, 255, 255)

def draw_fit(text, target_w, left_x, center_y, fill, stroke=7):
    size = 200
    while size > 10:
        f = ImageFont.truetype(FONT, size, index=2)
        box = d.textbbox((0, 0), text, font=f, stroke_width=stroke)
        if box[2] - box[0] <= target_w:
            break
        size -= 2
    w, h = box[2] - box[0], box[3] - box[1]
    x = left_x - box[0]
    y = center_y - h / 2 - box[1]
    d.text((x, y), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
    print(text, "size", size, "box", w, h)
    return size

draw_fit("雷龙基地", 326, 92, 350, YELLOW)
draw_fit("建造", 326, 92, 456, WHITE, stroke=8)
draw_fit("教程", 326, 92, 571, YELLOW, stroke=8)

out.save(OUT, quality=93)
print("saved", OUT)
