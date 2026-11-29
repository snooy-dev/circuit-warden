"""Compare pixelfx studies on the Warden's three attack clips."""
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
         ('veil', '이온 장막')]


CRESCENTS = [('ivory', '백자 칼날'), ('quill', '깃털 붓끝'), ('bevel', '프리즘 단면'),
             ('echo', '겹날 잔상'), ('tide', '물빛 반사')]


def build(forks=False, crescents=False, charged_ivory=False):
    crescents = crescents or charged_ivory
    extended = forks or crescents
    output = ROOT / 'art/warden/discharge-studies' if forks else OUT
    styles = FORKS if forks else STYLES
    if crescents:
        output = ROOT / 'art/warden/crescent-studies'
        styles = CRESCENTS
    sheets = output
    if charged_ivory:
        styles = [('ivory','기존 1번'),('charged-ivory','전류 검광')]
        output = sheets / 'charged-ivory'
    body_poses = [0,1,1,2,2,2,3,3,3,4,4,4] if extended else list(range(5))
    peak = 4 if extended else 2
    manifest = json.loads((BODY / 'animations.json').read_text(encoding='utf-8'))
    font = ImageFont.truetype('malgun.ttf', 15)
    boards = [Image.new('RGB', (727, 39+155*len(styles)), '#111d2a') for _ in body_poses]
    if extended:
        detail_frames = (3,4,5) if charged_ivory else ((peak,6,8) if crescents else (peak,7,9))
        detail = Image.new('RGB', (640, 28+112*len(styles)), '#192736')
        headings = ImageDraw.Draw(detail)
        if charged_ivory:
            titles = ('전류 유입','최대 방전','끝으로 이동')
        elif crescents:
            titles = ('최대 검광','끝에 남은 잔선','소멸')
        else:
            titles = ('최대 방전','검광 회수','남은 잔광')
        for x, caption in zip((126,314,499),titles):
            headings.text((x,4),caption,font=font,fill='#a8fff4')
    if crescents:
        closeup = Image.new('RGB', (600,230), '#1b2b3c')
    for board in boards:
        pen = ImageDraw.Draw(board)
        for col, title in enumerate(['지상 베기', '공중 베기', '아래 베기']):
            pen.text((185 + col*208, 8), title, font=font, fill='#d1ebee')
    for row, (style, title) in enumerate(styles):
        y = 35 + 155*row
        for board in boards:
            pen = ImageDraw.Draw(board)
            marker = ('이전','수정')[row] if charged_ivory else f'{row+1:02}'
            pen.text((12,y+58), marker, font=font, fill='#60cdd4')
            pen.text((12,y+78), title, font=font, fill='#e0f1f4')
        for col, (motion, key) in enumerate(ATTACKS):
            clip = manifest['clips'][key]
            body = Image.open(BODY / clip['sheet']).convert('RGBA')
            fx = Image.open(sheets / style / f'{motion}.png').convert('RGBA')
            for i, board in enumerate(boards):
                pose = Image.new('RGBA', (512,448), '#1b2b3c')
                j = body_poses[i]
                pose.alpha_composite(body.crop((256*j,0,256*(j+1),224)), (128,136))
                layer = fx.crop((512*i,0,512*(i+1),448))
                pose.alpha_composite(layer)
                if crescents and motion == 'ground' and i == peak and style in ('ivory','echo','charged-ivory'):
                    x = 0 if style == 'ivory' else 300
                    label = '백자 칼날 · 바깥날' if style == 'ivory' else '겹날 잔상 · 두 날 사이'
                    if charged_ivory:
                        label = title
                    ImageDraw.Draw(closeup).text((x+10,4),label,font=font,fill='#dcf7f7')
                    patch = layer.crop((244,171,410,281)).resize((300,199),Image.Resampling.NEAREST)
                    closeup.paste(patch,(x,28),patch)
                if extended and motion == 'ground' and i in detail_frames:
                    patch = layer.crop((238,172,398,282))
                    x = [100,279,458][detail_frames.index(i)]
                    detail.paste(patch, (x,28+row*112), patch)
                    if i == peak:
                        ImageDraw.Draw(detail).text((10,row*112+70),title,font=font,fill='#e0f1f4')
                # The downstroke sits lower in the frame. Keep one scale for all moves.
                top = 179 if motion == 'down' else 143
                window = (145,top,423,top+206)
                if crescents:
                    top = 165 if motion == 'down' else 132
                    window = (128,top,458,top+244)
                crop = pose.crop(window).resize((207,153), Image.Resampling.NEAREST)
                board.paste(crop, (101+208*col,y))
    name = 'comparison' if charged_ivory else ('four-styles' if forks else 'five-styles')
    boards[peak].save(output / f'{name}.png')
    if crescents:
        closeup.save(output / 'electrical-contacts.png')
    if extended:
        detail.resize((detail.width*2,detail.height*2),Image.Resampling.NEAREST).save(output / 'detail.png')
    # Slow, synchronized pose holds for comparing the discharge and its collapse.
    holds = [150,65,75,70,165,70,70,85,65,65,65,250] if extended else [200,140,250,180,450]
    boards[0].save(output / f'{name}.gif', save_all=True, append_images=boards[1:],
                   duration=holds, loop=0, optimize=False)
    if extended:
        # Split each body pose's own duration across its study frames. GIF uses 10ms ticks.
        timelines = []
        for _, key in ATTACKS:
            elapsed = 0
            timeline = []
            for i, pose_id in enumerate(body_poses):
                elapsed += manifest['clips'][key]['durationsMs'][pose_id] / body_poses.count(pose_id)
                timeline.extend([i] * (round(elapsed/10)-len(timeline)))
            timelines.append(timeline)
        live = []
        for tick in range(max(map(len, timelines))):
            board = boards[-1].copy()
            for col, timeline in enumerate(timelines):
                rect = (101+208*col,35,308+208*col,board.height)
                source = boards[timeline[min(tick,len(timeline)-1)]]
                board.paste(source.crop(rect),rect[:2])
            live.append(board)
        live[0].save(output / 'motion-speed.gif', save_all=True, append_images=live[1:],
                     duration=[10]*(len(live)-1)+[410],loop=0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--forks', action='store_true')
    modes.add_argument('--crescents', action='store_true')
    modes.add_argument('--charged-ivory', action='store_true')
    args = parser.parse_args()
    build(args.forks, args.crescents, args.charged_ivory)
