"""고정 방전 위에 크기가 다른 두 검광을 합성하는 단일 프레임 시안."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'art/warden/electric-energy-slash/discharge-frame-study'
OUT = SOURCE / 'split-blade'


def blade(source, scale, opacity):
    # Shared swing center keeps both crescents oriented along the same cut.
    cx, cy = 268, 228
    transformed = source.transform(source.size, Image.Transform.AFFINE,
        (1/scale,0,cx-cx/scale,0,1/scale,cy-cy/scale), Image.Resampling.BICUBIC)
    transformed.putalpha(transformed.getchannel('A').point(lambda a: round(a*opacity)))
    return transformed


def build():
    OUT.mkdir(parents=True,exist_ok=True)
    discharge = Image.open(SOURCE/'discharge.png').convert('RGBA')
    source = Image.open(SOURCE/'body.png').convert('RGBA')
    large = blade(source,1.00,.82)
    small = blade(source,.72,.70)
    blades = Image.alpha_composite(large,small)
    combined = Image.alpha_composite(blades,discharge)
    for name,im in [('large',large),('small',small),('two-blades',blades),('combined',combined)]:
        im.save(OUT/f'{name}.png')
    font = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf',18)
    board = Image.new('RGB',(1280,650),'#101c2c')
    for col,(label,im) in enumerate([('기존 한 검광',Image.open(SOURCE/'combined.png')),('큰 검광 + 작은 검광 + 방전',combined),('두 검광만',blades),('방전만 · 변경 없음',discharge)]):
        bg=Image.new('RGBA',im.size,'#101c2c');bg.alpha_composite(im)
        board.paste(bg.crop((134,120,454,408)).convert('RGB'),(col*320,35))
        board.paste(bg.crop((290,170,370,250)).resize((320,320),Image.Resampling.NEAREST).convert('RGB'),(col*320,330))
        ImageDraw.Draw(board).text((col*320+8,6),label,font=font,fill='white')
    board.save(OUT/'comparison.png')
    (OUT/'review.html').write_text('''<!doctype html><html lang="ko"><meta charset="utf-8"><title>크기가 다른 두 검광</title>
<style>body{background:#101c2c;color:#d6faff;font:17px system-ui;margin:24px}img{max-width:100%;image-rendering:pixelated}</style>
<h1>큰 검광 + 작은 검광 + 기존 방전</h1><p>한 효과 안에 100%와 72% 크기의 검광 두 개를 같은 회전 중심에 배치했습니다. 방전의 크기와 위치는 그대로입니다.</p>
<img src="comparison.png"><p>위: 같은 배율 / 아래: 같은 부위 4배 확대. 지상 75ms 한 프레임 검토용입니다.</p></html>''',encoding='utf-8')
    assert combined.size == discharge.size == (512,448)
    assert large.getbbox() != small.getbbox()
    print(OUT/'review.html')


if __name__ == '__main__':
    build()
