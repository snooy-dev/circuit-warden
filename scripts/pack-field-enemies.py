"""생성 원화의 네 포즈를 분리하고 Forge 완성본을 런타임 시트로 묶는다."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'art/enemies/field-expansion'
ASSETS = ROOT / 'assets/enemies'
CONFIG = {
    'diode-hopper': ((44, 32), (22, 29), [.56, .64, .80]),
    'coil-sentry': ((36, 44), (18, 41), [.80, 1.32, .90]),
}


def split():
    for name in CONFIG:
        source = Image.open(ART / 'source' / f'{name}.png').convert('RGBA')
        destination = ART / name / 'input'
        destination.mkdir(parents=True, exist_ok=True)
        width, height = source.size
        for index in range(4):
            # 같은 열 폭과 원본 배율을 유지한다. 포즈마다 크기를 재맞추지 않는다.
            frame = source.crop((index*width//4, 0, (index+1)*width//4, height))
            bounds = frame.getchannel('A').point(lambda value: 255 if value >= 128 else 0).getbbox()
            body = frame.crop(bounds)
            frame = Image.new('RGBA', frame.size)
            frame.paste(body, ((frame.width-body.width)//2, height-48-body.height))
            frame.save(destination / f'{index:02}.png')


def pack():
    animations = json.loads((ASSETS / 'field-enemies.json').read_text(encoding='utf-8'))
    provenance = {'art_source': 'host_image', 'finish': 'Agent Sprite Forge hibit, 16 colors, binary alpha', 'assets': {}}
    for name, (cell, pivot, timings) in CONFIG.items():
        frames = sorted((ART / name / 'finished-v3/frames').glob('*.png'))
        assert len(frames) == 4
        sheet = Image.new('RGBA', (cell[0]*4, cell[1]))
        boxes = []
        for index, path in enumerate(frames):
            frame = Image.open(path).convert('RGBA')
            assert frame.size == cell, (name, frame.size, cell)
            assert not any(frame.getchannel('A').histogram()[1:255]), '이진 알파 필요'
            box = frame.getbbox()
            assert box and 0 < box[0] < box[2] < cell[0] and 0 < box[1] < box[3] < cell[1], box
            boxes.append(box)
            sheet.paste(frame, (index*cell[0], 0))
        output = ASSETS / f'{name}.png'
        sheet.save(output)
        def clip(indices, ms, loop=False):
            return dict(file=output.name, frameSize=list(cell), columns=4, count=len(indices),
                        pivot=list(pivot), durationsMs=ms, frameIndices=indices, loop=loop)
        windup, charge, recover = [round(value*1000) for value in timings]
        data = {'idle': clip([0], [600], True), 'approach': clip([0], [600], True),
                'windup': clip([0, 1], [windup//3, windup-windup//3]),
                'charge': clip([2], [charge]), 'recover': clip([3, 0], [recover//2, recover-recover//2])}
        if name == 'coil-sentry':
            data['bolt'] = animations['power_assembly']['bolt']
            data['charge'] = clip([2, 3, 0], [70, 100, charge-170])
        # 후속 영상 모션을 별도 시트로 채택했다면 원화 네 키의 재포장으로 되돌리지 않는다.
        if animations[name.replace('-', '_')]['idle']['file'] == output.name:
            animations[name.replace('-', '_')] = data
        provenance['assets'][name] = {'source': f'../../art/enemies/field-expansion/source/{name}.png',
            'sha256': hashlib.sha256(output.read_bytes()).hexdigest(), 'visible_bounds': boxes,
            'cell': cell, 'pivot': pivot, 'world_scale': 2}
    sections = ['  '+json.dumps(kind)+': {\n'+',\n'.join(
        '    '+json.dumps(name)+': '+json.dumps(clip, ensure_ascii=False)
        for name, clip in clips.items())+'\n  }' for kind, clips in animations.items()]
    (ASSETS / 'field-enemies.json').write_text('{\n'+',\n'.join(sections)+'\n}\n', encoding='utf-8')
    (ASSETS / 'field-expansion.provenance.json').write_text(json.dumps(provenance, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['split', 'pack'])
    globals()[parser.parse_args().action]()
