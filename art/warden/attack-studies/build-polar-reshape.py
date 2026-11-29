"""승인 v4 전체 렌더를 원본 검광의 극좌표 외형으로 재구성한다."""
import base64
import json
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
SOURCE=HERE/'inputs'
V4=SOURCE/'approved-trail'
OUT=HERE/'polar-reshape'
MOTIONS=['ground','air','down']
MAP=[None,None,5,6,8,9]


def state(t):
    beats=[(0,-.95),(.05,-.40),(.10,.12),(.15,.82),(.20,1.57),(.25,2.83),(.30,3.83)]
    head=float(np.interp(t,*zip(*beats)))
    q=max(0,min(1,(t-.34)/.20));decay=q*q*(3-2*q)
    tail=max(-.95,head-2.65)
    return head,tail+(head-tail)*decay,decay


def warp(motion,pixels,frame):
    old=Image.open(V4/'frames'/f'trail_{frame:03}.png').convert('RGBA')
    olddata=np.asarray(old,dtype=float)
    cx,cy={'ground':(268,228),'air':(275,225),'down':(258,254)}[motion]
    samples=np.asarray(pixels);angles=samples[:,5];amin,amax=angles.min(),angles.max()
    r=np.hypot(samples[:,0]-cx,samples[:,1]-cy)
    knots=np.linspace(0,1,128);low=[];high=[]
    for u in knots:
        mask=(np.abs(samples[:,3]-u)<.018)&(samples[:,2]>32)
        if not mask.any(): mask=np.abs(samples[:,3]-u)<.035
        if mask.any(): low.append(r[mask].min());high.append(r[mask].max())
        else:low.append(np.nan);high.append(np.nan)
    for values in [low,high]:
        valid=np.isfinite(values);values[:]=np.interp(knots,knots[valid],np.array(values)[valid])
    yy,xx=np.mgrid[0:448,0:512];a=np.arctan2(yy-cy,xx-cx)
    start=-.35 if motion=='down' else -2.35
    a=np.where(a<start,a+2*np.pi,a)
    u=(a-amin)/(amax-amin);radius=np.hypot(xx-cx,yy-cy)
    outer=np.interp(u,knots,high);inner=np.interp(u,knots,low)
    head,tail,decay=state(frame*.05)
    old_angle=tail+u*(head-tail)
    width=14*(1-decay*.7)*np.maximum(0,np.sin(np.pi*np.clip(u,0,1)**2.2))**.6
    # One transform applies to the entire v4: main blade, echo, channels and branches.
    scale=np.clip((outer-inner)/np.maximum(width,.15),.12,2.2)
    old_r=72+(radius-outer)/scale
    sx=92+old_r*np.cos(old_angle);sy=94+old_r*np.sin(old_angle)*.74
    ix=np.rint(sx).astype(int);iy=np.rint(sy).astype(int)
    valid=(u>-.08)&(u<1.08)&(old_r>30)&(old_r<92)&(ix>=0)&(ix<192)&(iy>=0)&(iy<192)
    result=np.zeros((448,512,4),dtype=np.uint8)
    result[valid]=olddata[iy[valid],ix[valid]].astype(np.uint8)
    # Keep the transported echo and sparks near the target sweep, excluding polar fold-over.
    mask=Image.new('L',(512,448))
    for x,y,alpha,*_ in pixels:mask.putpixel((x,y),alpha)
    support=np.asarray(mask.filter(ImageFilter.MaxFilter(25)))>0
    result[~support]=0
    return Image.fromarray(result)


def build():
    OUT.mkdir(parents=True,exist_ok=True)
    materials=json.loads((SOURCE/'source-frames.json').read_text(encoding='utf-8'))
    sheets={}
    for m in MOTIONS:
        sheet=Image.new('RGBA',(6144,448))
        for i,f in enumerate(MAP):
            if f is not None:sheet.paste(warp(m,materials[m][i],f),(i*512,0))
        sheet.save(OUT/f'{m}.png');sheets[m]=sheet
    font=ImageFont.truetype('C:/Windows/Fonts/malgun.ttf',16)
    frames=[];contact=Image.new('RGB',(1280,960),'#101c2c')
    for f in range(7):
        scene=Image.new('RGB',(960,640),'#101c2c')
        for col,m in enumerate(MOTIONS):
            for row,sheet in enumerate([Image.open(SOURCE/'game-source'/f'{m}.png'),sheets[m]]):
                bg=Image.new('RGBA',(512,448),'#101c2c')
                if f<6:bg.alpha_composite(sheet.crop((f*512,0,(f+1)*512,448)))
                crop=bg.crop((134,120,454,408)).convert('RGB');scene.paste(crop,(col*320,row*320+30))
                ImageDraw.Draw(scene).text((col*320+8,row*320+5),('원본 형태' if row==0 else 'v4 전체 형태 변환')+' / '+m,font=font,fill='white')
                if row==1 and 2<=f<=5:
                    contact.paste(crop,((f-2)*320,col*320+30));ImageDraw.Draw(contact).text(((f-2)*320+8,col*320+5),f'{m} / {f*25}ms',font=font,fill='white')
        frames.append(scene)
    contact.save(OUT/'frames.png')
    for name,times in [('preview',[20,30]*3+[650]),('slow',[100]*6+[650])]:
        frames[0].save(OUT/f'{name}.gif',save_all=True,append_images=frames[1:],duration=times,loop=0,disposal=2)
    # Reuse the existing synchronized player, supplying only this candidate's sheets.
    page=(SOURCE/'reference-template.html').read_text(encoding='utf-8')
    old=json.loads(page.split('const sources=')[1].split(',images={}')[0])
    payload={m:[old[m][0],'data:image/png;base64,'+base64.b64encode((OUT/f'{m}.png').read_bytes()).decode()] for m in MOTIONS}
    a=page.index('const sources=')+len('const sources=');b=page.index(',images={}',a)
    page=page[:a]+json.dumps(payload)+page[b:]
    page=page.replace('v4 참고 방전','v4 전체 변형').replace('원본 검광 + 전기 보강 v4의 방전','전기 보강 v4 전체를 원본 검광 형태로 변형')
    page=page.replace('원본 검광의 형태·등장·종료를 유지하고, v4의 짧은 내부 전류와 안쪽 분기·가장자리 방전을 적용했습니다.','승인 v4의 실제 렌더 전체를 변형했습니다. 색·이중 잔광·내부 전류·방전이 함께 이동합니다. 원본 형태에 근접시키는 시안이며 픽셀 윤곽이 동일한 것은 아닙니다.')
    (OUT/'review.html').write_text(page,encoding='utf-8')
    (OUT/'mapping.json').write_text(json.dumps(dict(source=str(V4.relative_to(ROOT)),sourceFrames=MAP,targetFps=40,method='full RGBA polar deformation; no added lightning'),indent=2),encoding='utf-8')
    print(OUT/'review.html')


if __name__=='__main__':build()
