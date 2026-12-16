#!/usr/bin/env python3
"""Redraw q79 outpost cover (ozbxaZ98k0A) into Chinese, locally.
BUILD TUTORIALS (white/black box) -> 建造教程 white;
OUTPOST BUILD (yellow/black box) -> 前哨站建造 yellow.
Black box interiors refilled, yellow frames + ARK logo untouched."""
from PIL import Image, ImageDraw, ImageFont

SRC = "/home/hatch/workspace/youtube_to_bilibili/work/ozbxaZ98k0A/cover_orig.jpg"
OUT = "/home/hatch/workspace/youtube_to_bilibili/covers/zh_ozbxaZ98k0A.jpg"
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"

img = Image.open(SRC).convert("RGB")
d = ImageDraw.Draw(img)
# refill black interiors (inset inside yellow frames)
d.rectangle([14, 11, 461, 68], fill=(0, 0, 0))
d.rectangle([14, 74, 619, 188], fill=(0, 0, 0))

def typeset(text, left_x, center_y, target_h, max_w, color):
    size = 300
    while size > 10:
        f = ImageFont.truetype(FONT, size, index=2)
        box = d.textbbox((0, 0), text, font=f)
        if box[3] - box[1] <= target_h and box[2] - box[0] <= max_w:
            break
        size -= 2
    x = left_x - box[0]
    y = center_y - (box[3] - box[1]) / 2 - box[1]
    d.text((x, y), text, font=f, fill=color)
    print(text, "size", size, "box", box)

typeset("建造教程", 22, 40, 48, 430, (255, 255, 255))
typeset("前哨站建造", 22, 131, 100, 585, (255, 235, 0))
img.save(OUT, quality=93)
print("saved", OUT)
