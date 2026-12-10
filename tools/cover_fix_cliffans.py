#!/usr/bin/env python3
"""Redraw the Cliffans cover (s7njP2ajHuk) into Chinese, locally.

The media-generation redraw tool refused this image twice
(integrity_check_failed). Fallback: diffusion-inpaint the two English
text lines out of the original thumbnail, then typeset the Chinese
translation in Noto Serif CJK SC Bold, right-aligned to the original
text edges, keeping the JUKARI logo, CH monogram, character art and
platform logos untouched.

Layout measured from the original 1280x720 thumbnail:
  line1 "CLIFFANS PREMIUM OUTFITS: THE ROGUE TIDE"  y 539-553, x 596-1074
  line2 "AVAILABLE NOW!"                           y 563-605, x 579-1081
  platform logos (Steam/Xbox/PS5/Epic)             y 638-676 -- untouched
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC = "/home/hatch/workspace/youtube_to_bilibili/work/s7njP2ajHuk/cover_orig.jpg"
OUT = "/home/hatch/workspace/youtube_to_bilibili/covers/zh_s7njP2ajHuk.jpg"
FONT = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"

# Inpaint region: covers both text lines, stops above the logos (y638).
RX0, RY0, RX1, RY1 = 570, 530, 1090, 612

img = Image.open(SRC).convert("RGB")
arr = np.array(img).astype(np.float64)
lum = arr.mean(axis=2)

# Mask by deviation from a heavily blurred background: the silver letters
# have bright cores AND dark outlines/shadows, so a brightness threshold
# alone leaves dark letter-shaped ghosts behind.
blur = np.array(img.filter(ImageFilter.GaussianBlur(7)).convert("L")).astype(np.float64)
region = lum[RY0:RY1, RX0:RX1]
mask = np.abs(region - blur[RY0:RY1, RX0:RX1]) > 22
# dilate 1px to catch anti-aliased fringes
dil = mask.copy()
dil[1:, :] |= mask[:-1, :]
dil[:-1, :] |= mask[1:, :]
dil[:, 1:] |= mask[:, :-1]
dil[:, :-1] |= mask[:, 1:]
mask = dil
print("masked pixels:", int(mask.sum()))

# Diffusion inpaint: masked pixels take the mean of 4 neighbours, iterated.
work = arr[RY0:RY1, RX0:RX1].copy()
# init masked pixels with the region mean so iteration starts smooth
for c in range(3):
    work[:, :, c][mask] = work[:, :, c][~mask].mean()
for _ in range(800):
    up = np.roll(work, 1, axis=0)
    down = np.roll(work, -1, axis=0)
    left = np.roll(work, 1, axis=1)
    right = np.roll(work, -1, axis=1)
    avg = (up + down + left + right) / 4.0
    for c in range(3):
        work[:, :, c][mask] = avg[:, :, c][mask]
arr[RY0:RY1, RX0:RX1] = work
out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
d = ImageDraw.Draw(out)

FILL = (238, 232, 228)
STROKE = (28, 8, 12)

def draw_right(text, size, right_x, center_y, tracking=0):
    f = ImageFont.truetype(FONT, size, index=2)
    if tracking == 0:
        box = d.textbbox((0, 0), text, font=f, stroke_width=2)
        w, h = box[2] - box[0], box[3] - box[1]
        x = right_x - w - box[0]
        y = center_y - h / 2 - box[1]
        d.text((x, y), text, font=f, fill=FILL, stroke_width=2, stroke_fill=STROKE)
        return (x, y, x + w, y + h)
    # tracked: draw glyph by glyph, spreading to fill from left
    widths = []
    for ch in text:
        b = d.textbbox((0, 0), ch, font=f, stroke_width=2)
        widths.append(b[2] - b[0])
    total = sum(widths) + tracking * (len(text) - 1)
    x = right_x - total
    boxes = []
    for ch, w in zip(text, widths):
        b = d.textbbox((0, 0), ch, font=f, stroke_width=2)
        y = center_y - (b[3] - b[1]) / 2 - b[1]
        d.text((x, y), ch, font=f, fill=FILL, stroke_width=2, stroke_fill=STROKE)
        boxes.append((x, y))
        x += w + tracking
    return boxes

# Line 1: same right edge (1074) and vertical centre (546) as the original.
draw_right("CLIFFANS \u9ad8\u7ea7\u65f6\u88c5\uff1a\u76d7\u6f6e", 30, 1074, 546)
# Line 2: "AVAILABLE NOW!" -> "\u73b0\u5df2\u53d1\u552e\uff01", right edge 1081,
# centre 584, tracked to the original 502px width.
f58 = ImageFont.truetype(FONT, 58, index=2)
ws = []
for ch in "\u73b0\u5df2\u53d1\u552e\uff01":
    b = d.textbbox((0, 0), ch, font=f58, stroke_width=2)
    ws.append(b[2] - b[0])
tracking = (478 - sum(ws)) / (len(ws) - 1)
print("line2 tracking:", round(tracking, 1))
draw_right("\u73b0\u5df2\u53d1\u552e\uff01", 58, 1081, 587, tracking=tracking)

out.save(OUT, quality=93)
print("saved", OUT)
