"""Compare the five pixelfx studies on the Warden's three attack clips."""
import json
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
BODY = ROOT / 'art/game-ready/warden'
OUT = ROOT / 'art/warden/forked-slash'
STYLES = [('forked', '분기 방전'), ('circuit', '인쇄 회로'), ('flux', '자속 리본'),
          ('overload', '과부하 파편'), ('pulses', '펄스 파형')]
ATTACKS = [('ground', 'ground-attack'), ('air', 'air-attack'), ('down', 'downstrike')]
FORKS = [('dendrite', '수지상 방전'), ('braid', '이중 나선'), ('gap', '전극 간극'),
         ('veil', '이온 장막'), ('beads', '구슬 번개')]


def build(forks=False):
    output = ROOT / 'art/warden/discharge-studies' if forks else OUT
    styles = FORKS if forks else STYLES
    body_poses = [0,1,1,2,2,2,3,3,3,4] if forks else list(range(5))
    peak = 4 if forks else 2
    manifest = json.loads((BODY / 'animations.json').read_text(encoding='utf-8'))
    font = ImageFont.truetype('malgun.ttf', 15)
    boards = [Image.new('RGB', (727, 814), '#111d2a') for _ in body_poses]
    if forks:
        detail = Image.new('RGB', (469, 588), '#192736')
        headings = ImageDraw.Draw(detail)
        headings.text((126,4), '최대 방전', font=font, fill='#a8fff4')
        headings.text((314,4), '소멸 직전', font=font, fill='#a8fff4')
    for board in boards:
        pen = ImageDraw.Draw(board)
        for col, title in enumerate(['지상 베기', '공중 베기', '아래 베기']):
            pen.text((185 + col*208, 8), title, font=font, fill='#d1ebee')
    for row, (style, title) in enumerate(styles):
        y = 35 + 155*row
        for board in boards:
            pen = ImageDraw.Draw(board)
            pen.text((12,y+58), f'{row+1:02}', font=font, fill='#60cdd4')
            pen.text((12,y+78), title, font=font, fill='#e0f1f4')
        for col, (motion, key) in enumerate(ATTACKS):
            clip = manifest['clips'][key]
            body = Image.open(BODY / clip['sheet']).convert('RGBA')
            fx = Image.open(output / style / f'{motion}.png').convert('RGBA')
            for i, board in enumerate(boards):
                pose = Image.new('RGBA', (512,448), '#1b2b3c')
                j = body_poses[i]
                pose.alpha_composite(body.crop((256*j,0,256*(j+1),224)), (128,136))
                layer = fx.crop((512*i,0,512*(i+1),448))
                pose.alpha_composite(layer)
                if forks and motion == 'ground' and i in (peak,7):
                    patch = layer.crop((238,172,398,282))
                    x = 100 if i == peak else 279
                    detail.paste(patch, (x,28+row*112), patch)
                    if i == peak:
                        ImageDraw.Draw(detail).text((10,row*112+70),title,font=font,fill='#e0f1f4')
                # The downstroke sits lower in the frame. Keep one scale for all moves.
                top = 179 if motion == 'down' else 143
                crop = pose.crop((145,top,423,top+206)).resize((207,153), Image.Resampling.NEAREST)
                board.paste(crop, (101+208*col,y))
    boards[peak].save(output / 'five-styles.png')
    if forks:
        detail.resize((detail.width*2,detail.height*2),Image.Resampling.NEAREST).save(output / 'detail.png')
    # Slow, synchronized pose holds for comparing the discharge and its collapse.
    holds = [150,65,75,70,165,70,70,85,65,380] if forks else [200,140,250,180,450]
    boards[0].save(output / 'five-styles.gif', save_all=True, append_images=boards[1:],
                   duration=holds, loop=0, optimize=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--forks', action='store_true')
    build(parser.parse_args().forks)
