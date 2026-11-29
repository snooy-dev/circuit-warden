"""Play registered game sprites and Warden sprites on a shared 40fps clock."""
import base64
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'art/warden/electric-energy-slash'
MOTIONS=['ground','air','down']
NAMES=['지상 베기','공중 베기','아래 베기']
CROP=(150,136,430,408)
BG='#101c2c'


def build():
    font=ImageFont.truetype('C:/Windows/Fonts/malgun.ttf',16)
    sheets={m:[Image.open(OUT/'game-source'/f'{m}.png').convert('RGBA'),
               Image.open(OUT/f'{m}.png').convert('RGBA')] for m in MOTIONS}
    frames=[]
    for index in range(7):
        board=Image.new('RGB',(560,930),BG)
        pen=ImageDraw.Draw(board)
        for row,motion in enumerate(MOTIONS):
            for col,sheet in enumerate(sheets[motion]):
                pen.text((col*280+10,row*310+7),NAMES[row]+(' · 원작' if col==0 else ' · 수정'),font=font,fill='#d4faff')
                if index<6:
                    frame=sheet.crop((index*512,0,(index+1)*512,448)).crop(CROP)
                    background=Image.new('RGBA',frame.size,BG)
                    board.paste(Image.alpha_composite(background,frame).convert('RGB'),(col*280,row*310+32))
        frames.append(board)
    frames[3].save(OUT/'side-by-side.png')
    # GIF has a 10ms time grid; alternating 20/30ms preserves each 50ms frame pair.
    for name,durations in [('side-by-side',[20,30]*3+[650]),('side-by-side-slow',[100]*6+[650])]:
        frames[0].save(OUT/f'{name}.gif',save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2)
    def uri(path):return 'data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode()
    payload={m:[uri(OUT/'game-source'/f'{m}.png'),uri(OUT/f'{m}.png')] for m in MOTIONS}
    html='''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>원작 · 수정 검광 동시 비교</title><style>
body{background:#101c2c;color:#dafaff;font:16px system-ui;margin:24px auto;padding:16px;max-width:900px}h1{font-size:25px}p{color:#a8bdcc;line-height:1.6}nav{display:flex;flex-wrap:wrap;gap:10px;align-items:center}button,select{font:inherit;background:#234256;color:#dafaff;border:1px solid #47839a;padding:8px}canvas{display:block;width:100%;max-width:560px;image-rendering:pixelated;margin:20px auto}input{width:240px;accent-color:#49d6ff}output{font-variant-numeric:tabular-nums}a{color:#70dfff}
</style><h1>원작과 수정본 · 동시 재생</h1><p>양쪽은 동일한 크기·좌표·배경으로 표시됩니다. 원작에 워든과 같은 방향·배율 변환을 적용했습니다. 40fps의 공통 시계로 등장부터 잔상과 소멸까지 재생합니다.</p>
<nav><select id="motion" aria-label="베기 방향"><option value="ground">지상 베기</option><option value="air">공중 베기</option><option value="down">아래 베기</option></select><button id="play">일시정지</button><button id="restart">처음부터</button><select id="speed" aria-label="재생 속도"><option value="1">1배속 · 40fps</option><option value="0.25">1/4배속</option></select><select id="zoom" aria-label="표시 배율"><option value="560px">동일 1배 크기</option><option value="100%">동일 확대</option></select></nav>
<canvas id="view" width="560" height="320"></canvas>
<nav><button id="previous">이전 프레임</button><input id="frame" aria-label="프레임 이동" type="range" min="0" max="6" value="0"><button id="next">다음 프레임</button><output id="time"></output></nav>
<p>0–5는 원작의 6프레임이며, 6은 소멸 후 빈 화면입니다. 끝난 뒤 잠깐 쉬고 다시 재생합니다.</p><p><a href="side-by-side.gif">세 방향 비교 GIF</a> · <a href="side-by-side-slow.gif">1/4배속 GIF</a></p>
<script>const payload=__DATA__,els=Object.fromEntries(['motion','play','restart','speed','zoom','view','previous','frame','next','time'].map(id=>[id,document.getElementById(id)])),images={};
let running=true,clock=0,last=0;const ctx=els.view.getContext('2d');
function render(){const index=Math.min(6,Math.floor(clock/25));els.frame.value=index;els.time.value=index===6?'소멸 · 150ms':`${index} / 5 · ${index*25}ms`;ctx.fillStyle='#101c2c';ctx.fillRect(0,0,560,320);ctx.fillStyle='#dafaff';ctx.font='17px system-ui';ctx.fillText('원작',16,25);ctx.fillText('수정본',296,25);ctx.imageSmoothingEnabled=false;if(index<6)images[els.motion.value].forEach((im,col)=>ctx.drawImage(im,index*512+150,136,280,272,col*280,40,280,272));}
function seek(index){running=false;els.play.textContent='재생';clock=Math.max(0,Math.min(6,index))*25;render();}
els.frame.oninput=()=>seek(Number(els.frame.value));els.previous.onclick=()=>seek(Number(els.frame.value)-1);els.next.onclick=()=>seek(Number(els.frame.value)+1);
els.play.onclick=()=>{running=!running;els.play.textContent=running?'일시정지':'재생';};els.restart.onclick=()=>{clock=0;running=true;els.play.textContent='일시정지';render();};els.motion.onchange=()=>{clock=0;render();};els.zoom.onchange=()=>{els.view.style.maxWidth=els.zoom.value;};
async function start(){await Promise.all(Object.entries(payload).map(async([motion,urls])=>{images[motion]=await Promise.all(urls.map(url=>new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);im.onerror=reject;im.src=url;})));}));function tick(now){if(last&&running)clock=(clock+(now-last)*Number(els.speed.value))%800;last=now;render();requestAnimationFrame(tick);}requestAnimationFrame(tick);}start();</script></html>'''
    (OUT/'side-by-side.html').write_text(html.replace('__DATA__',json.dumps(payload)),encoding='utf-8')
    print('Created synchronized comparison HTML and GIFs')


if __name__=='__main__':build()
