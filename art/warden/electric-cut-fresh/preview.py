"""투명 시트 세 종의 실제 속도와 3배 느린 검토용 미리보기."""
import json
from pathlib import Path
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parent
frames = []
for index in range(13):
    canvas = Image.new('RGB', (768, 248), '#111723')
    for col, kind in enumerate(('ground', 'air', 'down')):
        meta = json.loads((root / f'{kind}.json').read_text())
        box = meta['frames'][index]['frame']
        with Image.open(root / f'{kind}.png') as sheet:
            tile = sheet.crop((box['x'], box['y'], box['x']+box['w'], box['y']+box['h']))
            canvas.paste(tile, (col*256, 24), tile)
        ImageDraw.Draw(canvas).text((col*256+16, 8), kind.upper(), fill='#b2eaff')
    frames.append(canvas)
for name, scale in [('preview', 1), ('slow', 3)]:
    durations = [(20 if i % 2 == 0 else 30)*scale for i in range(12)] + [650]
    frames[0].save(root / f'{name}.gif', save_all=True, append_images=frames[1:], duration=durations, loop=0, disposal=2)
frames[2].save(root / 'key-frame.png')
