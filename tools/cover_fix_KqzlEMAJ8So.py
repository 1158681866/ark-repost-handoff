#!/usr/bin/env python3
"""Local Chinese redraw of KqzlEMAJ8So cover (image tool refused).
Inpaint TOP 10 DRAGONTOPIA / BASE LOCATIONS out, typeset
龙之国度TOP10 / 建家点推荐 in red-orange gradient, black outline.
ARK DRAGONTOPIA logo, pin and artwork untouched."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC = "/home/hatch/workspace/youtube_to_bilibili/work/KqzlEMAJ8So/cover_orig.jpg"
OUT = "/home/hatch/workspace/youtube_to_bilibili/covers/zh_KqzlEMAJ8So.jpg"
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
SC = 2

img = Image.open(SRC).convert("RGB")
print("size", img.size)
arr = np.array(img).astype(np.float64)

# text block: two lines top-center (1280x720)
RX0, RY0, RX1, RY1 = 245, 28, 1065, 215
orig_block = arr[RY0:RY1, RX0:RX1].copy()
work = orig_block.copy()
frame_top = arr[RY0 - 3, RX0:RX1].copy()
frame_bot = arr[RY1 + 2, RX0:RX1].copy()
frame_left = arr[RY0:RY1, RX0 - 3].copy()
frame_right = arr[RY0:RY1, RX1 + 2].copy()

def apply_frame(w):
    w[0, :, :] = frame_top; w[-1, :, :] = frame_bot
    w[:, 0, :] = frame_left; w[:, -1, :] = frame_right
    return w

work[:, :, :] = work.mean(axis=(0, 1))
work = apply_frame(work)
for _ in range(2500):
    avg = (np.roll(work, 1, 0) + np.roll(work, -1, 0) +
           np.roll(work, 1, 1) + np.roll(work, -1, 1)) / 4.0
    work = apply_frame(avg)
h, w = work.shape[:2]
yy, xx = np.mgrid[0:h, 0:w]
dist = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
alpha = np.clip(dist / 10.0, 0, 1)[:, :, None]
arr[RY0:RY1, RX0:RX1] = work * alpha + orig_block * (1 - alpha)
out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")

def draw_line(text, size, center_x, center_y, top, bottom):
    f = ImageFont.truetype(FONT, size, index=SC)
    stroke = max(6, size // 11)
    pad = stroke + 14
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    box = tmp.textbbox((0, 0), text, font=f, stroke_width=stroke)
    tw, th = box[2] - box[0], box[3] - box[1]
    layer = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    xy = (pad - box[0], pad - box[1])
    shadow = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.text((xy[0] + 5, xy[1] + 6), text, font=f, fill=(0, 0, 0, 200),
            stroke_width=stroke, stroke_fill=(0, 0, 0, 200))
    layer.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(3)))
    d.text(xy, text, font=f, fill=(10, 10, 10, 255),
           stroke_width=stroke, stroke_fill=(10, 10, 10, 255))
    # gradient fill clipped to glyph mask
    mask = Image.new("L", layer.size, 0)
    ImageDraw.Draw(mask).text(xy, text, font=f, fill=255)
    grad = np.zeros((layer.size[1], layer.size[0], 3), dtype=np.uint8)
    for y in range(layer.size[1]):
        t = y / max(layer.size[1] - 1, 1)
        grad[y, :, :] = [int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)]
    grad_img = Image.fromarray(grad, "RGB").convert("RGBA")
    layer.paste(grad_img, (0, 0), mask)
    out.alpha_composite(layer, (int(center_x - layer.size[0] / 2),
                                int(center_y - layer.size[1] / 2)))

# original: line1 y~75, line2 y~165, center x~675, red-orange gradient
draw_line("龙之国度TOP10", 92, 675, 78, (255, 90, 40), (200, 20, 10))
draw_line("建家点推荐", 92, 675, 172, (255, 90, 40), (200, 20, 10))
out.convert("RGB").save(OUT, quality=92)
print("saved", OUT)
