"""Build one focused energy-blade draft with three attack directions."""
import base64
import importlib.util
import json
import subprocess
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
font=ImageFont.truetype('C:/Windows/Fonts/malgun.ttf',17)


def build():
    source.prepare_material()
    subprocess.run(['node',str(Path(__file__).with_name('warden-energy-slash.mjs'))],cwd=ROOT,check=True)
    character=ROOT/'art/game-ready/warden'
    clips=json.loads((character/'animations.json').read_text(encoding='utf-8'))['clips']
    sheets={}
    actors={}
    actor_meta={}
    for motion,clip in zip(MOTIONS,['ground-attack','air-attack','downstrike']):
        sheet=Image.open(OUT/f'{motion}-material.png').convert('RGBA').resize((6144,448),Image.Resampling.NEAREST)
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
            age=i*20+(20 if motion=='down' else 41)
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
            ImageDraw.Draw(contact).text((i*120+5,col*140+3),f'{motion} {i*20}ms',fill='white')
        sequences.append(scene)
    contact.save(OUT/'frames.png')
    sequences[3].save(OUT/'character-preview.png')
    for name,speed in [('preview',1),('slow',3)]:
        sequences[0].save(OUT/f'{name}.gif',save_all=True,append_images=sequences[1:],
                          duration=[20*speed]*11+[650],loop=0,disposal=2)
    def data(path,mime='image/png'):
        return f'data:{mime};base64,'+base64.b64encode(path.read_bytes()).decode()
    payload={m:data(OUT/f'{m}.png') for m in MOTIONS}
    page='''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>워든 · 전기 에너지 검광</title>
<style>body{background:#101c2c;color:#dafaff;font-family:system-ui;margin:30px auto;max-width:1100px;padding:16px}h1{font-size:26px}p{color:#99b5c7}img{display:block;width:100%;margin:20px 0}button{background:#234256;color:#dafaff;border:1px solid #47839a;padding:8px 14px;cursor:pointer}canvas{width:100%;image-rendering:pixelated}a{color:#6fefff}input{width:320px;accent-color:#6fefff}</style>
<h1>전기 에너지 검광 + 방전</h1><p>투명한 청록색 에너지 면, 밝은 칼날, 가장자리에서 이어지는 방전. 캐릭터 합성은 크기와 방향 검토용입니다.</p>
<button id="normal">1배속</button> <button id="slow">1/3배속</button><img id="animation" src="__GIF__">
<p>프레임별 검토 <input id="frame" type="range" min="0" max="11" value="3"><output id="time">60ms</output></p><canvas id="view" width="960" height="310"></canvas>
<p><a href="ground.png">지상 시트</a> · <a href="air.png">공중 시트</a> · <a href="down.png">아래 시트</a> · <a href="frames.png">전체 프레임</a></p>
<script>const sources=__DATA__,images={},canvas=document.getElementById('view'),ctx=canvas.getContext('2d'),slider=document.getElementById('frame');
function draw(){ctx.fillStyle='#101c2c';ctx.fillRect(0,0,960,310);ctx.imageSmoothingEnabled=false;let i=0;for(const m of ['ground','air','down']){if(images[m]?.complete)ctx.drawImage(images[m],Number(slider.value)*512+134,120,320,288,i*320,15,320,288);i++;}document.getElementById('time').value=Number(slider.value)*20+'ms';}
for(const [m,s] of Object.entries(sources)){images[m]=new Image();images[m].onload=draw;images[m].src=s;}slider.oninput=draw;
document.getElementById('normal').onclick=()=>document.getElementById('animation').src='__GIF__';document.getElementById('slow').onclick=()=>document.getElementById('animation').src='__SLOW__';</script></html>'''
    (OUT/'review.html').write_text(page.replace('__GIF__',data(OUT/'preview.gif','image/gif')).replace('__SLOW__',data(OUT/'slow.gif','image/gif')).replace('__DATA__',json.dumps(payload)),encoding='utf-8')
    (OUT/'animations.json').write_text(json.dumps(dict(frameSize=[512,448],pivot=[128,136],columns=12,durationsMs=[20]*12,motions=MOTIONS,timingNote='시안용 240ms. 게임 미적용.'),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'Created energy blade draft: {OUT}')


if __name__=='__main__': build()
