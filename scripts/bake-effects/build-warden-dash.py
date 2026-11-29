"""승인된 pixelfx 대시를 지상·공중 포즈의 두 층 시트로 굽는다."""
import json
import os
from pathlib import Path
import subprocess
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / 'art/game-ready/warden'
OUT = ROOT / 'assets/warden-fx'
WORK = ROOT / 'art/warden/dash-runtime'
WORK.mkdir(parents=True, exist_ok=True)
metadata = json.loads((ART / 'animations.json').read_text(encoding='utf-8'))
for kind in ('ground', 'air'):
    entry = metadata['clips'][f'{kind}-dash']
    sheet = Image.open(ART / entry['sheet']).convert('RGBA')
    actors = []
    for i in range(7):
        x, y = i % entry['columns'] * 256, i // entry['columns'] * 224
        im = sheet.crop((x, y, x + 256, y + 224)).resize((128, 112), Image.Resampling.NEAREST)
        actors.append(dict(w=128, h=112, x=-64, y=-68, pixels=[
            r | g << 8 | b << 16 | a << 24 if a > 100 else 0 for r, g, b, a in im.get_flattened_data()]))
    data = WORK / f'{kind}.json'
    data.write_text(json.dumps(actors), encoding='utf-8')
    subprocess.run(['node', str(ROOT / 'scripts/bake-effects/bake-warden-dash.mjs'), kind],
                   env=dict(os.environ, WARDEN_DASH_ACTORS=str(data)), check=True, cwd=ROOT)
    for layer in ('back', 'front'):
        result = Image.new('RGBA', (2080, 800))
        for i in range(25):
            result.alpha_composite(Image.open(WORK / f'{kind}-{layer}-{i:02}.png'), (i % 5 * 416, i // 5 * 160))
        name = 'dash' if kind == 'ground' else 'dash-air'
        if layer == 'front':
            name += '-front'
        result.save(OUT / f'{name}.png')
manifest = json.loads((OUT / 'animations.json').read_text(encoding='utf-8'))
for key in ('dash', 'dash_front', 'dash_air', 'dash_air_front'):
    manifest[key] = dict(file=key.replace('_', '-') + '.png', frameSize=[416, 160], columns=5,
                         count=25, pivot=[184, 120], durationsMs=[1000 / 60] * 25, loop=False)
(OUT / 'animations.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('Baked ground/air dash, back/front, 25 frames each.')
