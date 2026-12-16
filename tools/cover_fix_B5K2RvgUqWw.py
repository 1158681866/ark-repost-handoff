#!/usr/bin/env python3
"""Pyraxus cover v2: mask yellow letters + adjacent black stroke only (sky kept),
diffusion inpaint init from bright sky mean, typeset 它好/用吗？ yellow/black,
horizontally stretched to match original condensed lettering. Pyraxus+logo untouched."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC="/home/hatch/workspace/youtube_to_bilibili/work/B5K2RvgUqWw/cover_orig.jpg"
OUT="/home/hatch/workspace/youtube_to_bilibili/covers/zh_B5K2RvgUqWw.jpg"
FONT="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
RX0,RY0,RX1,RY1=0,0,590,375
img=Image.open(SRC).convert("RGB"); arr=np.array(img).astype(np.float64)
reg=arr[RY0:RY1,RX0:RX1]
yellow=(reg[:,:,0]>200)&(reg[:,:,1]>160)&(reg[:,:,2]<100)
dark=reg.max(axis=2)<80
near=yellow.copy()
for _ in range(14):
    dil=near.copy(); dil[1:,:]|=near[:-1,:]; dil[:-1,:]|=near[1:,:]; dil[:,1:]|=near[:,:-1]; dil[:,:-1]|=near[:,1:]; near=dil
mask=yellow|(near&dark)
# feather edge: one dilation ring also masked to kill anti-alias fringe
m2=mask.copy(); m2[1:,:]|=mask[:-1,:]; m2[:-1,:]|=mask[1:,:]; m2[:,1:]|=mask[:,:-1]; m2[:,:-1]|=mask[:,1:]
mask=m2 & (yellow|dark|(reg.min(axis=2)>90))
print("masked",int(mask.sum()))
# widen mask 6px to swallow anti-aliased yellow fringe
mask[:175,:] |= dark[:175,:]
for _ in range(10):
    dil=mask.copy(); dil[1:,:]|=mask[:-1,:]; dil[:-1,:]|=mask[1:,:]; dil[:,1:]|=mask[:,:-1]; dil[:,:-1]|=mask[:,1:]; mask=dil
work=reg.copy()
bright=(~mask)&(reg.min(axis=2)>100)
for c in range(3): work[:,:,c][mask]=work[:,:,c][bright].mean()
# fast diffusion: repeated gaussian blur, composite masked pixels only
from PIL import ImageFilter
for radius in [40,30,20,14,10,7,5,3,2]:
    for _ in range(30):
        blurred=np.array(Image.fromarray(np.clip(work,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))).astype(np.float64)
        work[mask]=blurred[mask]
arr[RY0:RY1,RX0:RX1]=work
out=Image.fromarray(np.clip(arr,0,255).astype(np.uint8))
def draw_stretched(text,target_w,target_h,left_x,center_y):
    size=170; stroke=10
    f=ImageFont.truetype(FONT,size,index=2)
    tmp=Image.new("RGBA",(900,320),(0,0,0,0)); td=ImageDraw.Draw(tmp)
    box=td.textbbox((0,0),text,font=f,stroke_width=stroke)
    td.text((-box[0]+stroke,-box[1]+stroke),text,font=f,fill=(255,213,0,255),stroke_width=stroke,stroke_fill=(0,0,0,255))
    layer=tmp.crop((0,0,box[2]-box[0]+2*stroke,box[3]-box[1]+2*stroke))
    layer=layer.resize((target_w,target_h),Image.LANCZOS)
    out.paste(layer,(left_x,int(center_y-target_h/2)),layer)
    print(text,layer.size)
draw_stretched("它好",500,158,16,92)
draw_stretched("用吗？",530,158,12,264)
out.save(OUT,quality=93); print("saved",OUT)
