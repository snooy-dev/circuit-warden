"""Compare the five pixelfx studies on the Warden's three attack clips."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
BODY = ROOT / 'art/game-ready/warden'
OUT = ROOT / 'art/warden/forked-slash'
STYLES = [('forked', '분기 방전'), ('circuit', '인쇄 회로'), ('flux', '자속 리본'),
          ('overload', '과부하 파편'), ('pulses', '펄스 파형')]
ATTACKS = [('ground', 'ground-attack'), ('air', 'air-attack'), ('down', 'downstrike')]


def build():
    manifest = json.loads((BODY / 'animations.json').read_text(encoding='utf-8'))
    font = ImageFont.truetype('malgun.ttf', 15)
    boards = [Image.new('RGB', (727, 814), '#111d2a') for _ in range(5)]
    for board in boards:
        pen = ImageDraw.Draw(board)
        for col, title in enumerate(['지상 베기', '공중 베기', '아래 베기']):
            pen.text((185 + col*208, 8), title, font=font, fill='#d1ebee')
    for row, (style, title) in enumerate(STYLES):
        y = 35 + 155*row
        for board in boards:
            pen = ImageDraw.Draw(board)
            pen.text((12,y+58), f'{row+1:02}', font=font, fill='#60cdd4')
            pen.text((12,y+78), title, font=font, fill='#e0f1f4')
        for col, (motion, key) in enumerate(ATTACKS):
            clip = manifest['clips'][key]
            body = Image.open(BODY / clip['sheet']).convert('RGBA')
            fx = Image.open(OUT / style / f'{motion}.png').convert('RGBA')
            for i, board in enumerate(boards):
                pose = Image.new('RGBA', (512,448), '#1b2b3c')
                pose.alpha_composite(body.crop((256*i,0,256*(i+1),224)), (128,136))
                pose.alpha_composite(fx.crop((512*i,0,512*(i+1),448)))
                # The downstroke sits lower in the frame. Keep one scale for all moves.
                top = 179 if motion == 'down' else 143
                crop = pose.crop((145,top,423,top+206)).resize((207,153), Image.Resampling.NEAREST)
                board.paste(crop, (101+208*col,y))
    boards[2].save(OUT / 'five-styles.png')
    # Slow, synchronized pose holds for comparing the discharge and its collapse.
    boards[0].save(OUT / 'five-styles.gif', save_all=True, append_images=boards[1:],
                   duration=[200,140,250,180,450], loop=0, optimize=False)


if __name__ == '__main__':
    build()
