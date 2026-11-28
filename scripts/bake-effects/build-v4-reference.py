"""승인 전기 보강 v4의 방전을 원본 검광에 적용한 비교 시안."""
import base64
import json
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'art/warden/electric-energy-slash'
OUT=SOURCE/'v4-reference'
MOTIONS=['ground','air','down']


def build():
    subprocess.run(['node',str(Path(__file__).with_name('warden-v4-reference.mjs'))],cwd=ROOT,check=True)
    font=ImageFont.truetype('C:/Windows/Fonts/malgun.ttf',16)
    sheets={m:[Image.open(SOURCE/'game-source'/f'{m}.png').convert('RGBA'),Image.open(OUT/f'{m}.png').convert('RGBA')] for m in MOTIONS}
    frames=[]
    contact=Image.new('RGB',(1280,960),'#101c2c')
    for f in range(7):
        scene=Image.new('RGB',(960,640),'#101c2c')
        for col,m in enumerate(MOTIONS):
            for row,sheet in enumerate(sheets[m]):
                bg=Image.new('RGBA',(512,448),'#101c2c')
                if f<6:bg.alpha_composite(sheet.crop((f*512,0,(f+1)*512,448)))
                crop=bg.crop((134,120,454,408)).convert('RGB')
                scene.paste(crop,(col*320,row*320+30))
                ImageDraw.Draw(scene).text((col*320+8,row*320+5),('원본' if row==0 else 'v4 참고 방전')+' / '+m,font=font,fill='white')
                if row==1 and 2<=f<=5:
                    contact.paste(crop,((f-2)*320,col*320+30))
                    ImageDraw.Draw(contact).text(((f-2)*320+8,col*320+5),f'{m} · {f*25}ms',font=font,fill='white')
        frames.append(scene)
    contact.save(OUT/'frames.png')
    for name,times in [('preview',[20,30]*3+[650]),('slow',[100]*6+[650])]:
        frames[0].save(OUT/f'{name}.gif',save_all=True,append_images=frames[1:],duration=times,loop=0,disposal=2)
    payload={m:['data:image/png;base64,'+base64.b64encode(p.read_bytes()).decode() for p in [SOURCE/'game-source'/f'{m}.png',OUT/f'{m}.png']] for m in MOTIONS}
    html='''<!doctype html><html lang="ko"><meta charset="utf-8"><title>원본 검광 + v4 방전</title><style>body{background:#101c2c;color:#d8faff;font:17px system-ui;margin:24px}canvas,img{max-width:100%;image-rendering:pixelated}button,select{padding:8px}a{color:#7efaff}</style>
<h1>원본 검광 + 전기 보강 v4의 방전</h1><p>위: 원본 / 아래: 수정. 크기와 시계는 동일합니다. 원본 검광의 형태·등장·종료를 유지하고, v4의 짧은 내부 전류와 안쪽 분기·가장자리 방전을 적용했습니다.</p>
<button id="play">일시정지</button> <select id="speed"><option value="1">1배속</option><option value="0.25">¼배속</option></select> <input id="slider" type="range" min="0" max="6" value="0"><output id="label"></output>
<canvas id="canvas" width="960" height="640"></canvas><p><a href="../../provisional-approved/sword-trail-electric-v4/review.html">참고한 전기 보강 v4</a> · <a href="slow.gif">느린 비교 GIF</a> · <a href="frames.png">연속 프레임</a></p>
<script>const sources=__DATA__,images={},canvas=document.getElementById('canvas'),ctx=canvas.getContext('2d'),slider=document.getElementById('slider'),speed=document.getElementById('speed'),play=document.getElementById('play');let elapsed=0,last=0,playing=true;
function draw(f){ctx.fillStyle='#101c2c';ctx.fillRect(0,0,960,640);ctx.imageSmoothingEnabled=false;ctx.font='17px system-ui';Object.keys(images).forEach((m,col)=>images[m].forEach((im,row)=>{ctx.fillStyle='#dcfaff';ctx.fillText((row?'v4 참고 방전':'원본')+' / '+m,col*320+8,row*320+23);if(f<6)ctx.drawImage(im,f*512+134,120,320,288,col*320,row*320+30,320,288);}));slider.value=f;document.getElementById('label').value=f===6?'종료':f*25+'ms';}
function tick(now){if(last&&playing)elapsed+=(now-last)*Number(speed.value);last=now;draw(Math.min(6,Math.floor(elapsed%800/25)));requestAnimationFrame(tick);}
slider.oninput=()=>{playing=false;play.textContent='재생';elapsed=Number(slider.value)*25;};play.onclick=()=>{playing=!playing;play.textContent=playing?'일시정지':'재생';};
Promise.all(Object.entries(sources).map(async([m,urls])=>{images[m]=await Promise.all(urls.map(src=>new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);im.onerror=reject;im.src=src;})));})).then(()=>requestAnimationFrame(tick));</script></html>'''
    (OUT/'review.html').write_text(html.replace('__DATA__',json.dumps(payload)),encoding='utf-8')
    print(OUT/'review.html')


if __name__=='__main__':build()
