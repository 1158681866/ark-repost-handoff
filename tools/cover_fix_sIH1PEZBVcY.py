#!/usr/bin/env python3
"""sIH1PEZBVcY cover: mask yellow EASY + blue ELEMENT + black stroke in bottom
band, diffusion inpaint, typeset 简单 (yellow) / 刷元素 (blue) stretched.
ARK DRAGONTOPIA logo + numbers untouched."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SRC="/home/hatch/workspace/youtube_to_bilibili/work/sIH1PEZBVcY/cover_orig.jpg"
OUT="/home/hatch/workspace/youtube_to_bilibili/covers/zh_sIH1PEZBVcY.jpg"
FONT="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
RX0,RY0,RX1,RY1=100,540,1180,720
img=Image.open(SRC).convert("RGB"); arr=np.array(img).astype(np.float64)
reg=arr[RY0:RY1,RX0:RX1]
yellow=(reg[:,:,0]>200)&(reg[:,:,1]>140)&(reg[:,:,2]<130)
blue=(reg[:,:,2]>150)&(reg[:,:,0]<140)&(reg[:,:,1]>90)
dark=reg.max(axis=2)<90
near=(yellow|blue).copy()
for _ in range(6):
    dil=near.copy(); dil[1:,:]|=near[:-1,:]; dil[:-1,:]|=near[1:,:]; dil[:,1:]|=near[:,:-1]; dil[:,:-1]|=near[:,1:]; near=dil
mask=yellow|blue|(near&dark)
for _ in range(4):
    dil=mask.copy(); dil[1:,:]|=mask[:-1,:]; dil[:-1,:]|=mask[1:,:]; dil[:,1:]|=mask[:,:-1]; dil[:,:-1]|=mask[:,1:]; mask=dil
print("masked",int(mask.sum()))
work=reg.copy(); bg=(~mask)
for c in range(3): work[:,:,c][mask]=np.median(work[:,:,c][bg])
for radius in [40,30,20,14,10,7,5,3,2]:
    for _ in range(30):
        blurred=np.array(Image.fromarray(np.clip(work,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))).astype(np.float64)
        work[mask]=blurred[mask]
arr[RY0:RY1,RX0:RX1]=work
out=Image.fromarray(np.clip(arr,0,255).astype(np.uint8))
def draw_stretched(text,fill,target_w,target_h,left_x,center_y):
    size=170; stroke=10
    f=ImageFont.truetype(FONT,size,index=2)
    tmp=Image.new("RGBA",(1100,320),(0,0,0,0)); td=ImageDraw.Draw(tmp)
    box=td.textbbox((0,0),text,font=f,stroke_width=stroke)
    td.text((-box[0]+stroke,-box[1]+stroke),text,font=f,fill=fill+(255,),stroke_width=stroke,stroke_fill=(0,0,0,255))
    layer=tmp.crop((0,0,box[2]-box[0]+2*stroke,box[3]-box[1]+2*stroke))
    layer=layer.resize((target_w,target_h),Image.LANCZOS)
    out.paste(layer,(left_x,int(center_y-target_h/2)),layer)
    print(text,layer.size)
draw_stretched("简单",(255,196,0),385,155,140,638)
draw_stretched("刷元素",(96,186,255),590,155,545,638)
out.save(OUT,quality=93); print("saved",OUT)
