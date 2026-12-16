#!/usr/bin/env python3
"""Redraw Frodo alchemy-gear cover (516TG5DvarM) into Chinese, locally.
ALCHEMY (orange gradient) GEAR (blue gradient), black stroke, bottom band.
Mask letter fill + stroke inside text bbox, diffusion inpaint, typeset
炼金 (orange gradient) 装备 (blue gradient) Noto Sans CJK Bold, black stroke.
Logo/numbers/creature untouched (mask capped to bottom text band).
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC = "/home/hatch/workspace/youtube_to_bilibili/work/516TG5DvarM/cover_orig.jpg"
OUT = "/home/hatch/workspace/youtube_to_bilibili/covers/zh_516TG5DvarM.jpg"
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
RX0, RY0, RX1, RY1 = 120, 538, 1160, 720

img = Image.open(SRC).convert("RGB")
# Background continuation: stretch the band above the text down, blur+darken,
# feather the top edge. Letters+stroke fully covered, no flat rectangle.
patch = img.crop((0, 408, 1280, 538)).resize((1280, 720 - RY0))
patch = patch.filter(ImageFilter.GaussianBlur(6))
pa = np.array(patch).astype(np.float64) * 0.62
arr = np.array(img).astype(np.float64)
band = arr[RY0:720]
feather = np.clip(np.arange(720 - RY0) / 10.0, 0, 1)[:, None, None]
arr[RY0:720] = band * (1 - feather) + pa * feather
out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

def gradient_text(base, text, target_w, left_x, center_y, top, bottom, stroke=9):
    size = 300
    d = ImageDraw.Draw(base)
    while size > 10:
        f = ImageFont.truetype(FONT, size, index=2)
        box = d.textbbox((0, 0), text, font=f, stroke_width=stroke)
        if box[2] - box[0] <= target_w:
            break
        size -= 2
    w, h = box[2] - box[0], box[3] - box[1]
    x = left_x - box[0]
    y = center_y - h / 2 - box[1]
    # stroke layer
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.text((x, y), text, font=f, fill=(0, 0, 0, 255),
            stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
    base.paste(Image.alpha_composite(base.convert("RGBA"), layer).convert("RGB"), (0, 0))
    # gradient fill clipped to glyph mask
    glyph = Image.new("L", base.size, 0)
    gd = ImageDraw.Draw(glyph)
    gd.text((x, y), text, font=f, fill=255)
    grad = np.zeros((base.size[1], base.size[0], 3), dtype=np.float64)
    y0, y1 = center_y - h / 2, center_y + h / 2
    t = np.clip((np.arange(base.size[1]) - y0) / max(y1 - y0, 1), 0, 1)
    for c in range(3):
        grad[:, :, c] = (top[c] * (1 - t) + bottom[c] * t)[:, None]
    base_arr = np.array(base).astype(np.float64)
    m = np.array(glyph).astype(np.float64) / 255.0
    for c in range(3):
        base_arr[:, :, c] = base_arr[:, :, c] * (1 - m) + grad[:, :, c] * m
    print(text, "size", size, "box", w, h)
    return Image.fromarray(np.clip(base_arr, 0, 255).astype(np.uint8))

# ALCHEMY x~145-785 orange, GEAR x~800-1140 blue, center_y~645
out = gradient_text(out, "炼金", 340, 270, 648, (255, 214, 64), (245, 124, 22))
out = gradient_text(out, "装备", 340, 640, 648, (140, 205, 255), (38, 110, 220))
out.save(OUT, quality=93)
print("saved", OUT)
