#!/usr/bin/env python3
"""Drathorak cover: mask yellow EASY TAME + black stroke, diffusion inpaint,
typeset 简单/驯服 yellow/black stretched. Drathorak + logo untouched."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SRC="/home/hatch/workspace/youtube_to_bilibili/work/RhsrIj-Zsuo/cover_orig.jpg"
OUT="/home/hatch/workspace/youtube_to_bilibili/covers/zh_RhsrIj-Zsuo.jpg"
FONT="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
RX0,RY0,RX1,RY1=0,0,500,480
img=Image.open(SRC).convert("RGB"); arr=np.array(img).astype(np.float64)
reg=arr[RY0:RY1,RX0:RX1]
yellow=(reg[:,:,0]>200)&(reg[:,:,1]>160)&(reg[:,:,2]<100)
dark=reg.max(axis=2)<80
near=yellow.copy()
for _ in range(16):
    dil=near.copy(); dil[1:,:]|=near[:-1,:]; dil[:-1,:]|=near[1:,:]; dil[:,1:]|=near[:,:-1]; dil[:,:-1]|=near[:,1:]; near=dil
mask=yellow|(near&dark)
for _ in range(20):
    dil=mask.copy(); dil[1:,:]|=mask[:-1,:]; dil[:-1,:]|=mask[1:,:]; dil[:,1:]|=mask[:,:-1]; dil[:,:-1]|=mask[:,1:]; mask=dil
# keep mask within text bbox area only
keep=np.zeros_like(mask); keep[15:475,5:480]=True; mask&=keep
print("masked",int(mask.sum()))
work=reg.copy()
bg=(~mask)
for c in range(3): work[:,:,c][mask]=np.median(work[:,:,c][bg])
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
draw_stretched("简单",440,185,14,125)
draw_stretched("驯服",440,185,14,350)
out.save(OUT,quality=93); print("saved",OUT)
