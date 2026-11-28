"""원본 윤곽을 공유하는 전기 검광 네 후보와 동기화 비교 화면."""
import base64
import json
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'art/warden/electric-energy-slash'
OUT = SOURCE / 'four-styles'
STYLES = ['original', 'edge', 'flash', 'flow', 'storm']
LABELS = ['원본', 'A · 가장자리 방전', 'B · 섬광과 방전', 'C · 흐르는 전류', 'D · 강한 분기 방전']
MOTIONS = ['ground', 'air', 'down']
FONT = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 16)


def build():
    subprocess.run(['node', str(Path(__file__).with_name('warden-slash-four-styles.mjs'))], cwd=ROOT, check=True)
    sheets = {m: {s: Image.open(SOURCE / 'game-source' / f'{m}.png' if s == 'original' else OUT / f'{s}-{m}.png').convert('RGBA') for s in STYLES} for m in MOTIONS}
    payload = {m: {s: 'data:image/png;base64,' + base64.b64encode((SOURCE / 'game-source' / f'{m}.png' if s == 'original' else OUT / f'{s}-{m}.png').read_bytes()).decode() for s in STYLES} for m in MOTIONS}
    actors_root = ROOT / 'art/game-ready/warden'
    clips = json.loads((actors_root / 'animations.json').read_text(encoding='utf-8'))['clips']
    actors = {}
    for m, name in zip(MOTIONS, ['ground-attack', 'air-attack', 'downstrike']):
        clip = clips[name]
        actors[m] = dict(clip, src='data:image/png;base64,' + base64.b64encode((actors_root / clip['sheet']).read_bytes()).decode())
    frames = []
    for f in range(7):
        board = Image.new('RGB', (1600, 960), '#101c2c')
        pen = ImageDraw.Draw(board)
        for row, motion in enumerate(MOTIONS):
            for col, style in enumerate(STYLES):
                frame = sheets[motion][style].crop((f*512, 0, (f+1)*512, 448)) if f < 6 else Image.new('RGBA', (512, 448))
                bg = Image.new('RGBA', (512, 448), '#101c2c')
                bg.alpha_composite(frame)
                board.paste(bg.crop((134,120,454,408)).convert('RGB'), (col*320,row*320+30))
                pen.text((col*320+8,row*320+5), f'{LABELS[col]} · {motion}', font=FONT, fill='#c8faff')
        frames.append(board)
    frames[3].save(OUT / 'comparison.png')
    frames[0].save(OUT / 'comparison.gif', save_all=True, append_images=frames[1:], duration=[20,30,20,30,20,30,650], loop=0, disposal=2)
    frames[0].save(OUT / 'comparison-slow.gif', save_all=True, append_images=frames[1:], duration=[100]*6+[650], loop=0, disposal=2)
    page = '''<!doctype html><html lang="ko"><meta charset="utf-8"><title>워든 전기 베기 · 네 방향 비교</title>
<style>body{background:#101c2c;color:#d6faff;font:16px system-ui;margin:24px}button,select{padding:8px;background:#20364a;color:white;border:1px solid #567}canvas{width:100%;image-rendering:pixelated}p{color:#a9c5d8}input{width:280px}a{color:#7feaff}</style>
<h1>원본 형태 × 전기 표현 네 방향</h1><p>A 각청 후보의 비교 관점: 검광 면과 작은 방전 / B 라이덴: 강한 섬광과 방전 / C 하루마사: 흐르는 전류 / D 뇌반: 강한 분기. 실제 장면 복제본이 아닌 표현 방향별 시안입니다.</p>
<p>전부 같은 원본 알파와 40fps · 원본 포함 다섯 칸이 하나의 시계로 재생됩니다.</p>
<select id="motion"><option value="ground">지상</option><option value="air">공중</option><option value="down">아래</option></select>
<button id="play">일시정지</button><button id="restart">처음부터</button><select id="speed"><option value="1">1배속</option><option value="0.25">¼배속</option></select>
<label><input id="actor" type="checkbox" style="width:auto" checked>캐릭터 표시</label>
<p>프레임 <input id="frame" type="range" min="0" max="6" value="0"><output id="time"></output></p><canvas id="view" width="1600" height="320"></canvas>
<p>0·1: 원본의 빈 프레임 / 2·3: 검광 / 4·5: 잔상 / 6: 종료. 반복 간격은 650ms입니다.</p>
<p><a href="comparison-slow.gif">세 방향 느린 비교 GIF</a> · <a href="comparison.png">최대 전개 비교</a></p>
<script>
const sources=__DATA__,actors=__ACTORS__,styles=__STYLES__,labels=__LABELS__,images={},bodies={};
const canvas=document.getElementById('view'),ctx=canvas.getContext('2d'),slider=document.getElementById('frame'),motion=document.getElementById('motion'),actor=document.getElementById('actor'),speed=document.getElementById('speed'),play=document.getElementById('play');
let playing=true,elapsed=0,last=0;
function draw(f){ctx.fillStyle='#101c2c';ctx.fillRect(0,0,1600,320);ctx.imageSmoothingEnabled=false;ctx.font='17px system-ui';
styles.forEach((s,i)=>{ctx.fillStyle='#c8faff';ctx.fillText(labels[i],i*320+8,22);ctx.save();ctx.beginPath();ctx.rect(i*320,30,320,288);ctx.clip();
if(actor.checked){const clip=actors[motion.value];let age=f*25+(motion.value==='down'?20:41),pose=clip.durationsMs.length-1,total=0;for(let k=0;k<clip.durationsMs.length;k++){total+=clip.durationsMs[k];if(age<total){pose=k;break;}}ctx.drawImage(bodies[motion.value],pose%clip.columns*256,Math.floor(pose/clip.columns)*224,256,224,i*320-6,46,256,224);}
if(f<6)ctx.drawImage(images[motion.value][s],f*512+134,120,320,288,i*320,30,320,288);ctx.restore();});slider.value=f;document.getElementById('time').value=f===6?'종료':f+' · '+f*25+'ms';}
function tick(now){if(last&&playing)elapsed+=(now-last)*Number(speed.value);last=now;draw(Math.min(6,Math.floor((elapsed%800)/25)));requestAnimationFrame(tick);}
slider.oninput=()=>{playing=false;play.textContent='재생';elapsed=Number(slider.value)*25;draw(Number(slider.value));};play.onclick=()=>{playing=!playing;play.textContent=playing?'일시정지':'재생';};document.getElementById('restart').onclick=()=>{elapsed=0;};
function load(src){return new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);im.onerror=reject;im.src=src;});}
(async()=>{await Promise.all(Object.keys(sources).map(async m=>{images[m]={};await Promise.all(styles.map(async s=>images[m][s]=await load(sources[m][s])));bodies[m]=await load(actors[m].src);}));requestAnimationFrame(tick);})();
</script></html>'''
    for key, value in [('__DATA__',payload),('__ACTORS__',actors),('__STYLES__',STYLES),('__LABELS__',LABELS)]:
        page = page.replace(key,json.dumps(value,ensure_ascii=False))
    (OUT / 'review.html').write_text(page,encoding='utf-8')
    print(OUT / 'review.html')


if __name__ == '__main__':
    build()
