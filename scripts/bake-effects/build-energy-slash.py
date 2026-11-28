"""Build one focused energy-blade draft with three attack directions."""
import base64
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'art/warden/electric-energy-slash'
MOTIONS=['ground','air','down']
LABELS=['지상 베기','공중 베기','아래 베기']
spec=importlib.util.spec_from_file_location('source_material',Path(__file__).with_name('build-electric-options.py'))
source=importlib.util.module_from_spec(spec)
spec.loader.exec_module(source)
source.OUTPUT=OUT
source.SOURCE=OUT/'game-source'
font=ImageFont.truetype('C:/Windows/Fonts/malgun.ttf',17)


def prepare_frames():
    """Register every original frame; empty source frames stay empty."""
    materials={}
    for motion in MOTIONS:
        sheet=Image.open(source.SOURCE/f'{motion}.png').convert('RGBA')
        cx,cy=(258,254) if motion=='down' else (268,228) if motion=='ground' else (275,225)
        start=-.35 if motion=='down' else -2.35
        frames=[]
        for index in range(sheet.width//512):
            alpha=source.crop_frame(sheet,index).getchannel('A')
            pixels=[]
            bins=[[] for _ in range(90)]
            for y in range(448):
                for x in range(512):
                    a=alpha.getpixel((x,y))
                    if not a: continue
                    angle=math.atan2(y-cy,x-cx)
                    while angle<start: angle+=2*math.pi
                    radius=math.hypot(x-cx,y-cy)/2
                    k=max(0,min(89,int((angle-start)/.06)))
                    bins[k].append((radius,a))
                    pixels.append((x,y,a,angle,radius,k))
            if not pixels:
                frames.append([])
                continue
            means=[]
            for k in range(90):
                samples=[p for group in bins[max(0,k-1):k+2] for p in group]
                means.append(sum(r*a for r,a in samples)/sum(a for _,a in samples) if samples else None)
            low=min(p[3] for p in pixels);high=max(p[3] for p in pixels)
            frames.append([[x,y,a,round((angle-low)/max(.001,high-low),5),round(radius-means[k],3),round(angle,5)]
                           for x,y,a,angle,radius,k in pixels])
        materials[motion]=frames
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'source-frames.json').write_text(json.dumps(materials),encoding='utf-8')


def build():
    subprocess.run([sys.executable,str(Path(__file__).with_name('extract-hk-slash.py'))],check=True,cwd=ROOT)
    prepare_frames()
    subprocess.run(['node',str(Path(__file__).with_name('warden-energy-slash.mjs'))],cwd=ROOT,check=True)
    character=ROOT/'art/game-ready/warden'
    clips=json.loads((character/'animations.json').read_text(encoding='utf-8'))['clips']
    sheets={}
    actors={}
    actor_meta={}
    for motion,clip in zip(MOTIONS,['ground-attack','air-attack','downstrike']):
        sheet=Image.open(OUT/f'{motion}-material.png').convert('RGBA')
        sheet.save(OUT/f'{motion}.png')
        sheets[motion]=sheet
        actor_meta[motion]=clips[clip]
        actors[motion]=Image.open(character/clips[clip]['sheet']).convert('RGBA')
    sequences=[]
    contact=Image.new('RGB',(1440,420),'#101c2c')
    for i in range(12):
        scene=Image.new('RGB',(960,320),'#101c2c')
        pen=ImageDraw.Draw(scene)
        for col,motion in enumerate(MOTIONS):
            effect=sheets[motion].crop((i*512,0,(i+1)*512,448))
            # Registered character motion is context for size and direction, using the existing preview offset.
            clip=actor_meta[motion]
            age=i*25+(20 if motion=='down' else 41)
            elapsed=0; pose=len(clip['durationsMs'])-1
            for k,duration in enumerate(clip['durationsMs']):
                elapsed+=duration
                if age<elapsed: pose=k; break
            x=pose%clip['columns']*256; y=pose//clip['columns']*224
            body=Image.new('RGBA',(512,448))
            body.paste(actors[motion].crop((x,y,x+256,y+224)),(128,136))
            combined=Image.alpha_composite(body,effect).crop((134,120,454,408))
            scene.paste(source.display(combined),(col*320,32))
            pen.text((col*320+15,7),LABELS[col],font=font,fill='#bdfaff')
            thumbnail=source.display(effect.crop(source.CROP))
            thumbnail.thumbnail((120,118),Image.Resampling.LANCZOS)
            contact.paste(thumbnail,(i*120,col*140+20))
            ImageDraw.Draw(contact).text((i*120+5,col*140+3),f'{motion} {i*25}ms',fill='white')
        sequences.append(scene)
    contact.save(OUT/'frames.png')
    comparison=Image.new('RGB',(1280,840),'#101c2c')
    labels=ImageDraw.Draw(comparison)
    for row,motion in enumerate(MOTIONS):
        original=Image.open(source.SOURCE/f'{motion}.png').convert('RGBA')
        for kind in range(2):
            for index in range(8):
                sheet=original if kind==0 else sheets[motion]
                frame=source.crop_frame(sheet,index) if index*512<sheet.width else Image.new('RGBA',(512,448))
                thumbnail=source.display(frame.crop(source.CROP))
                thumbnail.thumbnail((160,116),Image.Resampling.LANCZOS)
                x=index*160;y=(row*2+kind)*140
                comparison.paste(thumbnail,(x,y+23))
                label=('원본 '+str(index) if index<6 else '원본 종료') if kind==0 else '수정 '+str(index)
                labels.text((x+5,y+2),f'{LABELS[row]} {label}',font=font,fill='#bdfaff')
    comparison.save(OUT/'source-comparison.png')
    sequences[3].save(OUT/'character-preview.png')
    for name,speed in [('preview',1),('slow',3)]:
        sequences[0].save(OUT/f'{name}.gif',save_all=True,append_images=sequences[1:],
                          duration=([20,30]*5+[20,650] if speed==1 else [70,80]*5+[70,650]),loop=0,disposal=2)
    def data(path,mime='image/png'):
        return f'data:{mime};base64,'+base64.b64encode(path.read_bytes()).decode()
    payload={m:data(OUT/f'{m}.png') for m in MOTIONS}
    page='''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>워든 · 전기 에너지 검광</title>
<style>body{background:#101c2c;color:#dafaff;font-family:system-ui;margin:30px auto;max-width:1100px;padding:16px}h1{font-size:26px}p{color:#99b5c7}img{display:block;width:100%;margin:20px 0}button{background:#234256;color:#dafaff;border:1px solid #47839a;padding:8px 14px;cursor:pointer}canvas{width:100%;image-rendering:pixelated}a{color:#6fefff}input{width:320px;accent-color:#6fefff}</style>
<h1>전기 에너지 검광 + 방전</h1><p>굵은 주 전류와 가는 갈래가 합류·분기하며 검광을 이루는 전기 베기 시안입니다. 원작의 등장·잔상·소멸 순서는 유지했습니다. 캐릭터 합성은 크기와 방향 검토용입니다.</p>
<button id="normal">1배속</button> <button id="slow">1/3배속</button><img id="animation" src="__GIF__">
<p>프레임별 검토 <input id="frame" type="range" min="0" max="11" value="3"><output id="time">75ms</output></p><canvas id="view" width="960" height="310"></canvas>
<p><a href="side-by-side.html">원작과 나란히 동시 재생</a> · <a href="ground.png">지상 시트</a> · <a href="air.png">공중 시트</a> · <a href="down.png">아래 시트</a> · <a href="frames.png">전체 프레임</a> · <a href="source-comparison.png">원본과 비교</a></p>
<script>const sources=__DATA__,images={},canvas=document.getElementById('view'),ctx=canvas.getContext('2d'),slider=document.getElementById('frame');
function draw(){ctx.fillStyle='#101c2c';ctx.fillRect(0,0,960,310);ctx.imageSmoothingEnabled=false;let i=0;for(const m of ['ground','air','down']){if(images[m]?.complete)ctx.drawImage(images[m],Number(slider.value)*512+134,120,320,288,i*320,15,320,288);i++;}document.getElementById('time').value=Number(slider.value)*25+'ms';}
for(const [m,s] of Object.entries(sources)){images[m]=new Image();images[m].onload=draw;images[m].src=s;}slider.oninput=draw;
document.getElementById('normal').onclick=()=>document.getElementById('animation').src='__GIF__';document.getElementById('slow').onclick=()=>document.getElementById('animation').src='__SLOW__';</script></html>'''
    (OUT/'review.html').write_text(page.replace('__GIF__',data(OUT/'preview.gif','image/gif')).replace('__SLOW__',data(OUT/'slow.gif','image/gif')).replace('__DATA__',json.dumps(payload)),encoding='utf-8')
    (OUT/'animations.json').write_text(json.dumps(dict(frameSize=[512,448],pivot=[128,136],columns=12,durationsMs=[25]*12,motions=MOTIONS,sourceFrameMap=[0,1,2,3,4,5]+[None]*6,timingNote='설치된 원작 SlashEffect/DownSlashEffect의 6프레임 순서와 40fps 확인. GIF는 20/30ms 교대로 25ms 평균을 표시. 설치된 게임 atlas에서 추출한 알파를 형태 기준으로 사용하고, 원작의 큰 궤적 안에서 합류·분기하는 전류로 검광의 밝은 면을 재구성함. 게임 미적용.'),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    subprocess.run([sys.executable,str(Path(__file__).with_name('build-slash-comparison.py'))],check=True,cwd=ROOT)
    print(f'Created energy blade draft: {OUT}')


if __name__=='__main__': build()
