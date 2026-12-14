#!/usr/bin/env python3
"""Local Chinese redraw of nuWuI4trJAE cover (image tool refused).
Inpaint VIKING/STARTER/BASE out, typeset 维京/新手/基地 in matching
gradient colours with black outline, same left-side layout.
ARK DRAGONTOPIA logo and house untouched."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC = "/home/hatch/workspace/youtube_to_bilibili/work/nuWuI4trJAE/cover_orig.jpg"
OUT = "/home/hatch/workspace/youtube_to_bilibili/covers/zh_nuWuI4trJAE.jpg"
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"

# find SC index
for i in range(6):
    try:
        f = ImageFont.truetype(FONT, 20, index=i)
        print("font index", i, f.getname())
    except Exception as e:
        print(i, e)
SC = 2  # Noto Sans CJK SC Bold (verified from fc-list order in prior runs; checked below by glyph render)

img = Image.open(SRC).convert("RGB")
arr = np.array(img).astype(np.float64)
lum = arr.mean(axis=2)

RX0, RY0, RX1, RY1 = 60, 326, 498, 660
# Full-rectangle diffusion: glyph fills/outlines defeat deviation and
# colour masks (ghosts remain). Diffuse the whole text block from its
# edges, then feather-blend the border back into the original.
orig_block = arr[RY0:RY1, RX0:RX1].copy()
work = orig_block.copy()
# border frame seeded from just OUTSIDE the block (clean pixels), so no
# glyph outline tops survive in the edge rows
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
    avg = (np.roll(work,1,0)+np.roll(work,-1,0)+np.roll(work,1,1)+np.roll(work,-1,1))/4.0
    work = apply_frame(avg)
# feather: alpha ramps 0->1 over 18px from each edge
h, w = work.shape[:2]
yy, xx = np.mgrid[0:h, 0:w]
# no feather on top edge: glyph outline tops live in that band
dist = np.minimum(np.minimum(xx, w - 1 - xx), h - 1 - yy)
alpha = np.clip(dist / 10.0, 0, 1)[:, :, None]
arr[RY0:RY1, RX0:RX1] = work * alpha + orig_block * (1 - alpha)
out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")

def gradient_layer(w, h, top, bottom):
    g = np.zeros((h, w, 3), dtype=np.uint8)
    for y in range(h):
        t = y / max(h - 1, 1)
        g[y, :, :] = [int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)]
    return Image.fromarray(g, "RGB").convert("RGBA")

def draw_line(text, size, center_x, center_y, top, bottom, x_stretch=1.35):
    f = ImageFont.truetype(FONT, size, index=SC)
    stroke = max(6, size // 11)
    pad = stroke + 14
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    box = tmp.textbbox((0, 0), text, font=f, stroke_width=stroke)
    w, h = box[2] - box[0], box[3] - box[1]
    layer = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    xy = (pad - box[0], pad - box[1])
    # shadow silhouette
    shadow = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.text((xy[0] + 5, xy[1] + 6), text, font=f, fill=(0, 0, 0, 200), stroke_width=stroke, stroke_fill=(0, 0, 0, 200))
    shadow = shadow.filter(ImageFilter.GaussianBlur(3))
    layer.alpha_composite(shadow)
    # black outline
    d.text(xy, text, font=f, fill=(10, 10, 10, 255), stroke_width=stroke, stroke_fill=(10, 10, 10, 255))
    # gradient fill through glyph mask
    gmask = Image.new("L", layer.size, 0)
    gd = ImageDraw.Draw(gmask)
    gd.text(xy, text, font=f, fill=255)
    grad = gradient_layer(layer.size[0], layer.size[1], top, bottom)
    layer.paste(grad, (0, 0), gmask)
    # horizontal stretch to mimic wide display lettering
    new_w = int(layer.size[0] * x_stretch)
    layer = layer.resize((new_w, layer.size[1]), Image.LANCZOS)
    out.alpha_composite(layer, (int(center_x - new_w / 2), int(center_y - layer.size[1] / 2)))

# original line centres approx: VIKING y~408, STARTER y~498, BASE y~592; x centre ~285
draw_line("维京", 112, 285, 400, (255, 190, 0), (255, 106, 0))
draw_line("新手", 96, 285, 498, (255, 255, 255), (205, 215, 225))
draw_line("基地", 118, 285, 594, (255, 160, 0), (225, 55, 0))

out.convert("RGB").save(OUT, quality=93)
print("saved", OUT)
