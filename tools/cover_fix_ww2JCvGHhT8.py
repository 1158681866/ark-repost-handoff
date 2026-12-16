#!/usr/bin/env python3
"""Vitryon cover: mask EASY/TAME yellow+black stroke x<500, diffusion inpaint,
typeset 轻松/驯服 yellow/black. Vitryon white + logo untouched."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC="/home/hatch/workspace/youtube_to_bilibili/work/ww2JCvGHhT8/cover_orig.jpg"
OUT="/home/hatch/workspace/youtube_to_bilibili/covers/zh_ww2JCvGHhT8.jpg"
FONT="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
RX0,RY0,RX1,RY1=0,10,500,450
img=Image.open(SRC).convert("RGB"); arr=np.array(img).astype(np.float64)
reg=arr[RY0:RY1,RX0:RX1]
yellow=(reg[:,:,0]>200)&(reg[:,:,1]>160)&(reg[:,:,2]<100)
dark=reg.max(axis=2)<70
mask=yellow|dark
for _ in range(3):
    dil=mask.copy(); dil[1:,:]|=mask[:-1,:]; dil[:-1,:]|=mask[1:,:]; dil[:,1:]|=mask[:,:-1]; dil[:,:-1]|=mask[:,1:]; mask=dil
print("masked",int(mask.sum()))
work=reg.copy()
for c in range(3): work[:,:,c][mask]=work[:,:,c][~mask].mean()
for _ in range(1500):
    avg=(np.roll(work,1,0)+np.roll(work,-1,0)+np.roll(work,1,1)+np.roll(work,-1,1))/4.0
    for c in range(3): work[:,:,c][mask]=avg[:,:,c][mask]
arr[RY0:RY1,RX0:RX1]=work
out=Image.fromarray(np.clip(arr,0,255).astype(np.uint8)); d=ImageDraw.Draw(out)
def draw_fit(text,target_w,left_x,center_y):
    size=280; stroke=10
    while size>10:
        f=ImageFont.truetype(FONT,size,index=2)
        box=d.textbbox((0,0),text,font=f,stroke_width=stroke)
        if box[2]-box[0]<=target_w: break
        size-=2
    w,h=box[2]-box[0],box[3]-box[1]
    d.text((left_x-box[0],center_y-h/2-box[1]),text,font=f,fill=(255,213,0),stroke_width=stroke,stroke_fill=(0,0,0))
    print(text,size,w,h)
draw_fit("轻松",420,18,142)
draw_fit("驯服",440,14,335)
out.save(OUT,quality=93); print("saved",OUT)
