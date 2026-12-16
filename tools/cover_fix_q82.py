#!/usr/bin/env python3
"""q82 jIMDh8PZ5IY owed cover redraw v2: mask yellow GIGA PEN (x<470) +
white GUIDE (x>=470) + black stroke in text band y575-700 only, diffusion
inpaint, feathered composite, typeset 巨兽龙围栏 (yellow) / 指南 (white).
ARK logo + leaves untouched."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SRC="/home/hatch/workspace/youtube_to_bilibili/work/jIMDh8PZ5IY/cover_orig.jpg"
OUT="/home/hatch/workspace/youtube_to_bilibili/covers/zh_jIMDh8PZ5IY.jpg"
FONT="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
RX0,RY0,RX1,RY1=15,570,810,712
img=Image.open(SRC).convert("RGB"); orig=np.array(img).astype(np.float64)
arr=orig.copy(); reg=arr[RY0:RY1,RX0:RX1]
xs=np.arange(RX0,RX1)[None,:].repeat(RY1-RY0,axis=0)
yellow=(reg[:,:,0]>190)&(reg[:,:,1]>130)&(reg[:,:,2]<140)&(xs<510)
white=(reg[:,:,0]>205)&(reg[:,:,1]>205)&(reg[:,:,2]>205)&(xs>=510)
dark=reg.max(axis=2)<85
for name,m in (("yellow",yellow),("white",white)):
    ys,xx=np.where(m); print(name,"x",xx.min()+RX0,xx.max()+RX0,"y",ys.min()+RY0,ys.max()+RY0,int(m.sum()))
near=(yellow|white).copy()
for _ in range(7):
    dil=near.copy(); dil[1:,:]|=near[:-1,:]; dil[:-1,:]|=near[1:,:]; dil[:,1:]|=near[:,:-1]; dil[:,:-1]|=near[:,1:]; near=dil
mask=yellow|white|(near&dark)
for _ in range(3):
    dil=mask.copy(); dil[1:,:]|=mask[:-1,:]; dil[:-1,:]|=mask[1:,:]; dil[:,1:]|=mask[:,:-1]; dil[:,:-1]|=mask[:,1:]; mask=dil
print("masked",int(mask.sum()),"of",mask.size)
work=reg.copy(); bg=(~mask)
for c in range(3): work[:,:,c][mask]=np.median(work[:,:,c][bg])
for radius in [36,26,18,12,8,5,3,2]:
    for _ in range(40):
        blurred=np.array(Image.fromarray(np.clip(work,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))).astype(np.float64)
        work[mask]=blurred[mask]
# feathered composite: alpha 1 inside, ramp at region borders (not bottom)
h,w=mask.shape
alpha=np.ones((h,w))
ramp=28
alpha[:ramp,:]*=np.linspace(0,1,ramp)[:,None]
alpha[:,:ramp]*=np.linspace(0,1,ramp)[None,:]
alpha[:,-ramp:]*=np.linspace(1,0,ramp)[None,:]
arr[RY0:RY1,RX0:RX1]=work*alpha[:,:,None]+reg*(1-alpha[:,:,None])
out=Image.fromarray(np.clip(arr,0,255).astype(np.uint8))
def draw_stretched(text,fill,target_w,target_h,left_x,center_y):
    size=170; stroke=10
    f=ImageFont.truetype(FONT,size,index=2)
    tmp=Image.new("RGBA",(1200,340),(0,0,0,0)); td=ImageDraw.Draw(tmp)
    box=td.textbbox((0,0),text,font=f,stroke_width=stroke)
    td.text((-box[0]+stroke,-box[1]+stroke),text,font=f,fill=fill+(255,),stroke_width=stroke,stroke_fill=(0,0,0,255))
    layer=tmp.crop((0,0,box[2]-box[0]+2*stroke,box[3]-box[1]+2*stroke))
    layer=layer.resize((target_w,target_h),Image.LANCZOS)
    out.paste(layer,(left_x,int(center_y-target_h/2)),layer)
    print(text,layer.size,"at",left_x,center_y)
draw_stretched("巨兽龙围栏",(255,205,0),420,112,42,638)
draw_stretched("指南",(255,255,255),240,112,492,638)
out.save(OUT,quality=93); print("saved",OUT)
