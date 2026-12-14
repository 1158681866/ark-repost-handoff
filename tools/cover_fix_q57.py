#!/usr/bin/env python3
"""Redraw the #57 cover (M0uUIDyv9aA) into Chinese, locally.

The media-generation redraw tool refused this image (integrity_check_failed).
Local fallback (skill-prescribed, proven on Cliffans s7njP2ajHuk):
surgically mask only the English letter pixels + dark outlines in the
left title block, diffusion-inpaint them out, then typeset the Chinese
translation in Noto Sans CJK SC Bold, left-aligned to the original text
edges, keeping the ARK Astraeos logo, castle art and background untouched.

Original 1280x720 thumbnail, measured:
  line1 "ADOBE"  x 64-390, y 314-388, yellow (249,206,7), black outline
  line2 "CASTLE" x 63-477, y 408-481, white, black outline
  line3 "BASE"   x 64-390, y 500-607, yellow, black outline
  ARK Astraeos logo occupies y < ~300 -- the inpaint region starts at y 300.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC = "/home/hatch/workspace/youtube_to_bilibili/work/M0uUIDyv9aA/cover_orig.jpg"
OUT = "/home/hatch/workspace/youtube_to_bilibili/covers/zh_M0uUIDyv9aA.jpg"
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"

RX0, RY0, RX1, RY1 = 40, 300, 500, 620

img = Image.open(SRC).convert("RGB")
arr = np.array(img).astype(np.float64)
R, G, B = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
lum = arr.mean(axis=2)

yellow = (R > 180) & (G > 140) & (B < 120)
white = (R > 190) & (G > 190) & (B > 170)
letters = yellow | white
# The letters carry a thick black offset drop-shadow (~10-15px down-right)
# plus black diagonal hatching inside the yellow fill: the fill mask alone
# leaves the whole letter shape behind as a black ghost. Dilate the letter
# mask generously, then keep only pixels that are dark, letter-coloured, or
# deviate from the blurred background (so natural background edges survive).
blur = np.array(Image.open(SRC).convert("RGB").filter(ImageFilter.GaussianBlur(7)).convert("L")).astype(np.float64)
dil = letters.copy()
for _ in range(12):
    nxt = dil.copy()
    nxt[1:, :] |= dil[:-1, :]
    nxt[:-1, :] |= dil[1:, :]
    nxt[:, 1:] |= dil[:, :-1]
    nxt[:, :-1] |= dil[:, 1:]
    dil = nxt
mask_full = np.zeros_like(letters)
region = np.zeros_like(letters)
region[RY0:RY1, RX0:RX1] = True
dev = np.abs(lum - blur) > 25
mask_full = region & dil & ((lum < 110) | yellow | white | dev)
# dilate 2px to catch anti-aliased fringes
for _ in range(2):
    d2 = mask_full.copy()
    d2[1:, :] |= mask_full[:-1, :]
    d2[:-1, :] |= mask_full[1:, :]
    d2[:, 1:] |= mask_full[:, :-1]
    d2[:, :-1] |= mask_full[:, 1:]
    mask_full = d2
mask = mask_full[RY0:RY1, RX0:RX1]
print("masked pixels:", int(mask.sum()))

work = arr[RY0:RY1, RX0:RX1].copy()
for c in range(3):
    work[:, :, c][mask] = work[:, :, c][~mask].mean()
for _ in range(1200):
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

YELLOW = (249, 206, 7)
WHITE = (255, 255, 255)
BLACK = (10, 10, 10)

def draw_left(text, size, x, center_y, fill):
    f = ImageFont.truetype(FONT, size, index=2)
    # drop shadow: black copy offset +3,+3 first
    box = d.textbbox((0, 0), text, font=f, stroke_width=6)
    h = box[3] - box[1]
    y = center_y - h / 2 - box[1]
    d.text((x + 2, y + 2), text, font=f, fill=BLACK, stroke_width=6, stroke_fill=BLACK)
    d.text((x, y), text, font=f, fill=fill, stroke_width=6, stroke_fill=BLACK)
    return (x, y, x + (box[2] - box[0]), y + h)

# Line 1: "ADOBE" -> "土坯", yellow, centre y 351, glyph height ~74px
print("line1:", draw_left("土坯", 88, 64, 358, YELLOW))
# Line 2: "CASTLE" -> "城堡", white, centre y 444
print("line2:", draw_left("城堡", 88, 64, 450, WHITE))
# Line 3: "BASE" -> "基地", yellow, centre y 553, glyph height ~107px
print("line3:", draw_left("基地", 118, 64, 558, YELLOW))

out.save(OUT, quality=93)
print("saved", OUT)
