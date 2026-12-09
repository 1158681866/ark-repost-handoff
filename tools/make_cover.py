#!/usr/bin/env python3
"""Composite Bilibili-style big-text covers on a base screenshot."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pathlib import Path

BASE = Path.home() / "workspace/youtube_to_bilibili/work/9oPHQyZdDSs/covers"
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"

def font(size):
    # NotoSansCJK.ttc: index 2 = SC in most builds; fall back gracefully
    for idx in (2, 0, 1, 3, 4):
        try:
            return ImageFont.truetype(FONT, size, index=idx)
        except Exception:
            continue
    raise RuntimeError("no font index works")

def text_size(draw, text, f, stroke):
    box = draw.textbbox((0, 0), text, font=f, stroke_width=stroke)
    return box[2] - box[0], box[3] - box[1], box

def gradient_text(base, xy, text, f, top, bottom, stroke=10, stroke_fill=(0, 0, 0), anchor="la"):
    """Draw text filled with a vertical gradient."""
    tmp = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    w, h, box = text_size(d, text, f, stroke)
    # gradient strip
    grad = Image.new("RGBA", (max(w, 1), max(h, 1)))
    gd = ImageDraw.Draw(grad)
    for y in range(max(h, 1)):
        t = y / max(h - 1, 1)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)) + (255,)
        gd.line([(0, y), (w, y)], fill=c)
    mask = Image.new("L", base.size, 0)
    md = ImageDraw.Draw(mask)
    md.text(xy, text, font=f, fill=255, stroke_width=stroke, anchor=anchor)
    # paste gradient through the glyph part only (mask minus stroke ring handled by drawing stroke first)
    out = base.copy()
    od = ImageDraw.Draw(out)
    od.text(xy, text, font=f, fill=(0, 0, 0, 0), stroke_width=stroke,
            stroke_fill=stroke_fill + (255,), anchor=anchor)
    # gradient only where glyphs are (use a stroke-free mask)
    glyph = Image.new("L", base.size, 0)
    gd2 = ImageDraw.Draw(glyph)
    gd2.text(xy, text, font=f, fill=255, anchor=anchor)
    x0, y0 = xy
    # align gradient box to text bbox
    bb = glyph.getbbox()
    if bb:
        strip = grad.resize((bb[2] - bb[0], bb[3] - bb[1]))
        out.paste(strip, (bb[0], bb[1]), glyph.crop(bb))
    return out

def solid_text(base, xy, text, f, fill, stroke=10, anchor="la"):
    out = base.copy()
    d = ImageDraw.Draw(out)
    d.text(xy, text, font=f, fill=fill + (255,), stroke_width=stroke,
           stroke_fill=(0, 0, 0, 255), anchor=anchor)
    return out

def chip(base, xy, text, f, pad_x=18, pad_y=8):
    out = base.copy()
    d = ImageDraw.Draw(out)
    w, h, _ = text_size(d, text, f, 0)
    x, y = xy
    d.rounded_rectangle([x, y, x + w + pad_x * 2, y + h + pad_y * 2 + 6],
                        radius=10, fill=(0, 0, 0, 150))
    d.text((x + pad_x, y + pad_y), text, font=f, fill=(255, 255, 255, 255))
    return out

base_img = Image.open(BASE / "author_thumbnail.jpg").convert("RGBA")

# ---------- Variant A: white bold outlined, center-left ----------
img = base_img.copy()
img = chip(img, (36, 30), "方舟生存飞升", font(40))
img = solid_text(img, (40, 400), "西部矿场", font(150), (255, 255, 255), stroke=14)
img = solid_text(img, (44, 560), "建造教程", font(96), (255, 255, 255), stroke=11)
img.convert("RGB").save(BASE / "cover_A.jpg", quality=92)
print("A ok")

# ---------- Variant B: gold gradient, bottom-left, punchy ad line ----------
img = base_img.copy()
img = chip(img, (36, 30), "方舟生存飞升 · YunQ", font(40))
img = gradient_text(img, (40, 430), "西部矿场", font(150),
                    (255, 236, 150), (255, 156, 0), stroke=14)
img = solid_text(img, (44, 592), "悬崖红楼 · 无需模组", font(64), (255, 255, 255), stroke=9)
img.convert("RGB").save(BASE / "cover_B.jpg", quality=92)
print("B ok")
