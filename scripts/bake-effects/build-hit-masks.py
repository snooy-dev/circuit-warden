"""캐릭터 시트와 같은 알파를 갖는 흰색 타격 섬광 시트를 만든다."""

import json
from pathlib import Path

from PIL import Image


ASSETS = Path(__file__).resolve().parents[2] / 'assets'
ENEMIES = ASSETS / 'enemies'
WARDEN_HURT = ASSETS.parent / 'art' / 'game-ready' / 'warden' / 'combat' / 'hurt.png'
OUTPUT = ASSETS / 'combat' / 'flash'


def main():
    dust = json.loads((ENEMIES / 'animations.json').read_text(encoding='utf-8'))
    field_enemies = json.loads((ENEMIES / 'field-enemies.json').read_text(encoding='utf-8'))
    body_sheets = {clip['file'] for clips in (dust, *field_enemies.values())
                   for name, clip in clips.items() if name != 'bolt'}
    masks = {ENEMIES / sheet: Path(sheet).stem + '-flash.png' for sheet in body_sheets}
    masks[WARDEN_HURT] = 'warden-hurt.png'
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for sheet, name in sorted(masks.items()):
        with Image.open(sheet) as source:
            alpha = source.convert('RGBA').getchannel('A')
        mask = Image.new('RGBA', alpha.size, 'white')
        mask.putalpha(alpha)
        mask.save(OUTPUT / name, optimize=True)


if __name__ == '__main__':
    main()
