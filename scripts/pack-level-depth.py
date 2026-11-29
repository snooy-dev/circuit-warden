"""완전한 부품 원화를 분리하고 투명 안전 여백을 남겨 런타임 크기로 패킹한다."""

from hashlib import sha256
import json
from pathlib import Path

from PIL import Image, ImageFilter


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'art/levels/layered-source/depth-rebuild'
DEST = ROOT/'assets/levels/layered'
PACKS = (
    ('power/ac-inlet', 'power/transformer', 'power/pfc-choke', 'power/fan-baffle'),
    ('storage/distribution-bar', 'storage/distribution-board', 'storage/filter-bank', 'storage/output-choke'),
    ('power/solder-side', 'power/isolation-slot', None, 'power/bulk-cap'),
    ('training/standby-leads', 'power/atx-socket', 'power/emi-filter', 'power/aux-bobbin'),
)


def pack(cell, name, outputs):
    alpha = cell.getchannel('A')
    box = alpha.point(lambda a:255 if a>24 else 0).getbbox()
    assert box and min(box[0],box[1],cell.width-box[2],cell.height-box[3]) > 8, name
    sprite = cell.crop(box)
    sprite = sprite.resize((400,round(sprite.height*400/sprite.width)),Image.Resampling.LANCZOS)
    a = sprite.getchannel('A').point(lambda p:255 if p>=110 else 0)
    rgb = sprite.convert('RGB').filter(ImageFilter.MedianFilter(3))
    sprite = rgb.quantize(colors=32,dither=Image.Dither.NONE).convert('RGBA')
    sprite.putalpha(a)
    padded = Image.new('RGBA',(416,sprite.height+16))
    padded.paste(sprite,(8,8))
    path = DEST/(name+'.png')
    padded.save(path,optimize=True)
    outputs[str(path.relative_to(ROOT)).replace('\\','/')] = sha256(path.read_bytes()).hexdigest()
    print(name, padded.size)


def main():
    outputs = {}
    for group, names in enumerate(PACKS, 1):
        sheet = Image.open(SOURCE/f'master-{group}.png').convert('RGBA')
        w,h = sheet.size
        for index,name in enumerate(names):
            if name is None:
                continue
            x,y = index%2*w//2,index//2*h//2
            cell = sheet.crop((x,y,x+w//2,y+h//2))
            pack(cell, name, outputs)
    pack(Image.open(SOURCE/'optocoupler-master.png').convert('RGBA'), 'training/optocoupler', outputs)
    metadata = {'art_source':'host_image','route':'image_gen',
                'source_directory':str(SOURCE.relative_to(ROOT)).replace('\\','/'),
                'sources':{p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(SOURCE.glob('*')) if p.is_file()},
                'packing':'완전한 부품만 분리, 비례 축소, 32색 무디더 양자화, 이진 알파, 사방 8px 투명 여백.',
                'outputs':outputs}
    (DEST/'depth-rebuild.provenance.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__ == '__main__':
    main()
