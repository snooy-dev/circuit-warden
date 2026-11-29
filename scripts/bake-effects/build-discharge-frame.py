"""방전 모양 합의용 단일 프레임 비교. 기존 애니메이션은 변경하지 않는다."""
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'art/warden/electric-energy-slash'
OUT = SOURCE / 'discharge-frame-study'


def build():
    subprocess.run(['node', str(Path(__file__).with_name('warden-discharge-frame.mjs'))], cwd=ROOT, check=True)
    font = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 18)
    board = Image.new('RGB', (1280, 650), '#101c2c')
    old = Image.open(SOURCE/'four-styles/flow-ground.png').crop((1536,0,2048,448))
    panels = [('기존 C', old), ('수정 방전', Image.open(OUT/'combined.png')), ('방전만', Image.open(OUT/'discharge.png')), ('검광만', Image.open(OUT/'body.png'))]
    for col, (label, im) in enumerate(panels):
        assert im.size == (512,448)
        bg = Image.new('RGBA', (512,448), '#101c2c')
        bg.alpha_composite(im)
        board.paste(bg.crop((134,120,454,408)).convert('RGB'), (col*320,35))
        detail = bg.crop((300,160,380,240)).resize((320,320),Image.Resampling.NEAREST)
        board.paste(detail.convert('RGB'), (col*320,330))
        ImageDraw.Draw(board).text((col*320+10,5), label, font=font, fill='white')
    board.save(OUT/'comparison.png')
    (OUT/'review.html').write_text('''<!doctype html><html lang="ko"><meta charset="utf-8"><title>방전 단일 프레임 비교</title>
<style>body{background:#101c2c;color:#d6faff;font:17px system-ui;margin:24px}img{max-width:100%;image-rendering:pixelated}p{color:#afc7da}</style>
<h1>방전 모양 비교 · 지상 75ms 한 프레임</h1><p>왼쪽부터 기존 C / 수정 방전 / 방전만 / 검광만. 위는 동일 배율, 아래는 같은 부위 4배 확대입니다.</p>
<img src="comparison.png"><p>굵기가 변하는 주 전류, 더 가는 분기, 청백색 중심과 푸른 끝을 비교합니다. 기존 네 시안 및 애니메이션에는 아직 반영하지 않았습니다.</p></html>''',encoding='utf-8')
    print(OUT/'review.html')


if __name__ == '__main__':
    build()
