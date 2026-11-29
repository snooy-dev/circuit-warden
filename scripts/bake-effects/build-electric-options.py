"""Bake the original blade material fracturing into directional pixelfx currents."""
import base64
import json
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / 'art/warden/electric-sprite-options'
SOURCE = ROOT / 'art/warden/nail-sprite-study'
CELL = (512, 448)
COUNT = 12
MOTIONS = ['ground', 'air', 'down']
CROP = (150, 136, 430, 408)


def prepare_material():
    """Give each original blade pixel a sweep coordinate and a cross-blade coordinate."""
    material = {}
    for motion in MOTIONS:
        source = Image.open(SOURCE/f'{motion}.png').convert('RGBA')
        alpha = crop_frame(source,2).resize((256,224),Image.Resampling.LANCZOS).getchannel('A')
        cx, cy = (129,127) if motion == 'down' else (134,114) if motion == 'ground' else (137.5,112.5)
        start = -.35 if motion == 'down' else -2.35
        pixels = []
        bins = [[] for _ in range(90)]
        for y in range(224):
            for x in range(256):
                a=alpha.getpixel((x,y))
                if a<24: continue
                angle=math.atan2(y-cy,x-cx)
                while angle<start: angle+=2*math.pi
                if angle>start+4.7: continue
                radius=math.hypot(x-cx,y-cy)
                k=min(89,int((angle-start)/.06))
                bins[k].append((radius,a))
                pixels.append((x,y,a,angle,radius,k))
        means=[]
        for k in range(90):
            samples=[p for group in bins[max(0,k-1):k+2] for p in group]
            means.append(sum(r*a for r,a in samples)/sum(a for _,a in samples) if samples else None)
        low=min(p[3] for p in pixels); high=max(p[3] for p in pixels)
        material[motion]=[[x,y,a,round((angle-low)/(high-low),4),round(radius-means[k],3),round(angle,4)]
                          for x,y,a,angle,radius,k in pixels]
    OUTPUT.mkdir(parents=True,exist_ok=True)
    (OUTPUT/'blade-material.json').write_text(json.dumps(material),encoding='utf-8')


def crop_frame(sheet, index):
    return sheet.crop((index*512, 0, (index+1)*512, 448))


def display(frame, background='#101c2c'):
    result = Image.new('RGBA', frame.size, background)
    return Image.alpha_composite(result, frame).convert('RGB')


def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', size)


def data_uri(path):
    return 'data:image/png;base64,' + base64.b64encode(path.read_bytes()).decode()


def build_review(styles):
    board = Image.new('RGB', (1400, 780), '#101c2c')
    pen = ImageDraw.Draw(board)
    for column, style in enumerate(styles):
        x = column * 280
        pen.text((x+12, 14), f"{column+1}. {style['name']}", font=font(19), fill='#dcffff')
        sequence = Image.new('RGB',(1440,420),'#172538')
        for row, motion in enumerate(MOTIONS):
            sheet = Image.open(OUTPUT/style['id']/f'{motion}.png').convert('RGBA')
            for index in range(COUNT):
                frame = crop_frame(sheet,index).crop(CROP)
                frame.thumbnail((120,118),Image.Resampling.LANCZOS)
                sequence.paste(display(frame,'#172538'),(index*120,row*140+18))
                ImageDraw.Draw(sequence).text((index*120+5,row*140),f'{motion} {index*20}ms',fill='white')
        sequence.save(OUTPUT/style['id']/'frames.png')
        for motion, index, title, crop, y in [
            ('ground',3,'옆 베기 · 검광',(150,165,430,285),64),
            ('ground',5,'옆 베기 · 잔상',(150,215,430,295),224),
            ('down',3,'아래 베기 · 검광',(150,220,430,408),344),
            ('down',5,'아래 베기 · 잔상',(150,215,430,380),580)]:
            sheet = Image.open(OUTPUT / style['id'] / f'{motion}.png').convert('RGBA')
            frame = crop_frame(sheet,index).crop(crop)
            board.paste(display(frame),(x,y))
            pen.text((x+12,y-23),title,font=font(13),fill='#8da7b9')
        frames = []
        sheets = [Image.open(OUTPUT/style['id']/f'{m}.png').convert('RGBA') for m in ['ground','down']]
        for i in range(COUNT):
            pair = Image.new('RGB', (560, 304), '#101c2c')
            draw = ImageDraw.Draw(pair)
            for n, sheet in enumerate(sheets):
                pair.paste(display(crop_frame(sheet,i).crop(CROP)), (n*280,32))
                draw.text((n*280+12,8), '옆 베기' if n == 0 else '아래 베기', font=font(16), fill='white')
            frames.append(pair)
        for speed, prefix in [(1,'preview'), (3,'slow')]:
            frames[0].save(OUTPUT/style['id']/f'{prefix}.gif',save_all=True,append_images=frames[1:],
                           duration=[20*speed]*11+[640],loop=0,disposal=2)
    board.save(OUTPUT/'comparison.png')
    animation = []
    for index in range(COUNT):
        scene = Image.new('RGB',(1120,516),'#101c2c')
        labels = ImageDraw.Draw(scene)
        for column, style in enumerate(styles):
            labels.text((column*224+10,12),f"{column+1}. {style['name']}",font=font(18),fill='#dcffff')
            for row, motion in enumerate(['ground','down']):
                sheet = Image.open(OUTPUT/style['id']/f'{motion}.png').convert('RGBA')
                frame = crop_frame(sheet,index).crop(CROP)
                frame.thumbnail((218,212),Image.Resampling.LANCZOS)
                scene.paste(display(frame),(column*224+3,45+row*235))
        animation.append(scene)
    animation[0].save(OUTPUT/'comparison.gif',save_all=True,append_images=animation[1:],duration=[60]*11+[650],loop=0,disposal=2)

    character_root = ROOT/'art/game-ready/warden'
    character_metadata = json.loads((character_root/'animations.json').read_text(encoding='utf-8'))
    characters = {}
    body_board = Image.new('RGB',(1400,900),'#101c2c')
    body_labels = ImageDraw.Draw(body_board)
    for motion, clip_name in zip(MOTIONS,['ground-attack','air-attack','downstrike']):
        clip = character_metadata['clips'][clip_name]
        characters[motion] = dict(image=data_uri(character_root/clip['sheet']), durations=clip['durationsMs'], columns=clip['columns'])
        actor = Image.open(character_root/clip['sheet']).convert('RGBA')
        sx, sy = 2%clip['columns']*256, 2//clip['columns']*224
        body = Image.new('RGBA',CELL)
        body.paste(actor.crop((sx,sy,sx+256,sy+224)),(128,136))
        for column,style in enumerate(styles):
            sheet = Image.open(OUTPUT/style['id']/f'{motion}.png').convert('RGBA')
            combined = Image.alpha_composite(body,crop_frame(sheet,3)).crop(CROP)
            y = MOTIONS.index(motion)*300
            body_board.paste(display(combined),(column*280,y+28))
            body_labels.text((column*280+10,y+5),f"{column+1}. {style['name']} · {motion}",font=font(15),fill='#dcffff')
    body_board.save(OUTPUT/'body-comparison.png')
    payload = dict(styles=styles, characters=characters, images={s['id']:{m:data_uri(OUTPUT/s['id']/f'{m}.png') for m in MOTIONS} for s in styles})
    page = '''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>워든 전기 검 · 시안 5개</title><style>
*{box-sizing:border-box}body{margin:0;background:#0b1420;color:#d8f5fc;font-family:system-ui,sans-serif}main{max-width:1500px;margin:auto;padding:28px}h1{font-size:27px;margin:0 0 10px}p{color:#95afc0;font-size:14px;line-height:1.6}nav{display:flex;gap:14px;flex-wrap:wrap;align-items:center;padding:15px 0;position:sticky;top:0;background:#0b1420;z-index:2}button,select{background:#182c3c;border:1px solid #356077;color:#d8f5fc;border-radius:5px;padding:8px 12px;font:inherit}input{accent-color:#5bf7f9}#grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px}.card{background:#101c2c;border:1px solid #21384a;border-radius:9px;overflow:hidden}.card header{padding:18px 18px 0}h2{font-size:18px;margin:0}.card p{min-height:44px;margin:9px 0}canvas{width:100%;display:block;image-rendering:pixelated}.links{padding:14px;display:flex;gap:15px;font-size:13px}a{color:#5bf7f9}#timeline{width:260px}#time{font-variant-numeric:tabular-nums;min-width:70px}
</style><main><h1>워든 전기 검 · 시안 5개</h1><p>검광의 밝은 면이 균열을 따라 갈라지고, 그 면에서 남은 전류 조각이 베는 방향으로 흩어집니다. 시안 재생은 240ms로 설정했습니다.</p>
<nav><select id="motion" aria-label="베기 방향"><option value="ground">지상 베기</option><option value="air">공중 베기</option><option value="down">아래 베기</option></select><button id="play">일시정지</button><select id="speed" aria-label="재생 속도"><option value="1">1배속</option><option value="0.333333">1/3배속</option></select><label><input id="body" type="checkbox">캐릭터와 보기</label><select id="bg" aria-label="배경"><option value="#101c2c">남색 배경</option><option value="#6b7884">밝은 배경</option><option value="#080a10">검은 배경</option></select><input id="timeline" aria-label="프레임" type="range" min="0" max="11" value="0"><output id="time">0ms</output></nav><div id="grid"></div>
<p>옆 베기 전류는 윗자락 → 앞쪽 → 아래 꼬리로 흐릅니다. 아래 베기는 화면 오른쪽 → 발밑 → 왼쪽으로 흐릅니다. 캐릭터 합성은 위치·크기 검토용이며 재생 시간은 이번 시안 설정입니다.</p></main><script>
const data=__DATA__;
const controls=Object.fromEntries(['motion','play','speed','body','bg','timeline','time','grid'].map(id=>[id,document.getElementById(id)]));
const images={},actors={},cards=[];
for(const [motion,clip] of Object.entries(data.characters)){actors[motion]=new Image();actors[motion].src=clip.image;}
for(const [i,style] of data.styles.entries()){
 const card=document.createElement('article');card.className='card';
 card.innerHTML=`<header><h2>${i+1}. ${style.name}</h2><p>${style.description}</p></header><canvas width="384" height="360"></canvas><div class="links"><a href="${style.id}/ground.png">지상 시트</a><a href="${style.id}/air.png">공중 시트</a><a href="${style.id}/down.png">아래 시트</a></div>`;
 controls.grid.append(card);cards.push(card.querySelector('canvas'));images[style.id]={};
 for(const motion of ['ground','air','down']){const image=new Image();image.src=data.images[style.id][motion];images[style.id][motion]=image;}
}
let running=true,clock=0,last=performance.now();
controls.play.onclick=()=>{running=!running;controls.play.textContent=running?'일시정지':'재생';};
controls.timeline.oninput=()=>{running=false;controls.play.textContent='재생';clock=Number(controls.timeline.value)*20;};
function draw(now){const dt=now-last;last=now;if(running)clock=(clock+dt*Number(controls.speed.value))%880;
 const index=Math.min(11,Math.floor(clock/20));controls.timeline.value=index;controls.time.textContent=`${index*20}ms`;
 const motion=controls.motion.value;let bodyIndex=0,bodyTime=clock+(motion==='down'?20:41),sum=0;
 const clip=data.characters[motion];for(let i=0;i<clip.durations.length;i++){bodyIndex=i;sum+=clip.durations[i];if(bodyTime<sum)break;}
 for(const [i,style] of data.styles.entries()){
  const ctx=cards[i].getContext('2d');ctx.imageSmoothingEnabled=false;ctx.fillStyle=controls.bg.value;ctx.fillRect(0,0,384,360);
  ctx.save();ctx.translate(-104,-94);
  if(controls.body.checked&&actors[motion].complete)ctx.drawImage(actors[motion],bodyIndex%clip.columns*256,Math.floor(bodyIndex/clip.columns)*224,256,224,128,136,256,224);
  const image=images[style.id][motion];if(image.complete)ctx.drawImage(image,index*512,0,512,448,0,0,512,448);
  ctx.restore();
 }requestAnimationFrame(draw);
}requestAnimationFrame(draw);
</script></html>'''
    (OUTPUT/'review.html').write_text(page.replace('__DATA__',json.dumps(payload,ensure_ascii=False)),encoding='utf-8')


def build():
    prepare_material()
    subprocess.run(['node', str(ROOT/'scripts/bake-effects/warden-electric-options.mjs')],check=True,cwd=ROOT)
    styles = json.loads((OUTPUT/'styles.json').read_text(encoding='utf-8'))
    for style in styles:
        for motion in MOTIONS:
            material_sheet = Image.open(OUTPUT/style['id']/f'{motion}-material.png').convert('RGBA')
            sheet = Image.new('RGBA',(512*COUNT,448))
            for index in range(COUNT):
                frame = material_sheet.crop((index*256,0,(index+1)*256,224)).resize(CELL,Image.Resampling.NEAREST)
                sheet.paste(frame,(index*512,0))
            sheet.save(OUTPUT/style['id']/f'{motion}.png')
    metadata = dict(frameSize=list(CELL),pivot=[128,136],columns=COUNT,durationsMs=[20]*COUNT,
                    timingNote='시안용 240ms. 원작 재생 시간과 별도.',styles=[s['id'] for s in styles],motions=MOTIONS)
    (OUTPUT/'animations.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    build_review(styles)
    print(f'Created {len(styles)*len(MOTIONS)} sheets and review.html in {OUTPUT}')


if __name__ == '__main__':
    build()
