"""교정대의 이동면과 계측기 원경을 실제 충돌 좌표에 맞춰 합성한다."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets/levels/calibration'
SOURCE = ROOT / 'art/levels/power-supply/fracture-source'
KIT = ROOT / 'assets/levels/power-supply/fracture'


def bake():
    layout = json.loads((OUT/'layout.json').read_text(encoding='utf-8-sig'))
    image = Image.open(SOURCE/'bench.png').convert('RGB').resize((1920,360),Image.Resampling.BOX)
    image = ImageEnhance.Brightness(image).enhance(.59).quantize(72,dither=Image.Dither.NONE).convert('RGBA')
    board = Image.open(KIT/'board.png')
    wedge = Image.open(KIT/'wedge.png')
    steel = Image.open(KIT/'girder.png')
    def place(part, x, top, w, h):
        image.alpha_composite(part.resize((w//2,h//2),Image.Resampling.BOX),
                              ((x+1920)//2,(360-top)//2))
    draw=ImageDraw.Draw(image)
    draw.rectangle((0,270,1919,359),fill='#17272b')
    # 케이스 하부에서 끊김 없이 이어지는 층상 기판과 볼트.
    for x in range(-1920,1920,240):
        place(board,x,-180,240,68)
        place(steel,x+228,-212,14,152)
    for x,b,r,t in layout['platforms']:
        place(wedge,x+12,b+2,min(160,r-x-14),70)
        place(board,x,t,r-x,t-b+12)
        draw.line(((x+1920)//2,(360-t)//2,(r+1920)//2-1,(360-t)//2),fill='#c4b78c')
    x,b,r,t=layout['low_wall']
    place(steel,x,t,r-x,t-b)
    for x in (-1920,1888):place(steel,x,360,32,540)
    draw.line((0,270,1919,270),fill='#c4b78c')
    image.convert('RGB').save(OUT/'bench.png',optimize=True)

if __name__=='__main__':
    bake()
