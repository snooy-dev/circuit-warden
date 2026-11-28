"""새 흡기 회전자를 축 중심의 2픽셀 격자와 12색으로 내보낸다."""

import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / '.agents/skills/generate2dsprite/scripts'))
from forge_hibit import clean_isolated, index_rgba, kmeans_palette, mode_downsample, render


def build():
    source = ROOT / 'art/levels/power-supply/intake-fan-source/rotor.png'
    original = Image.open(source).convert('RGBA')
    # 원화에서 관찰한 축 (622, 630)을 캔버스 중심에 등록한다.
    canvas = Image.new('RGBA', (1320, 1320))
    canvas.alpha_composite(original, (38, 30))
    rgba = np.array(canvas)
    palette = kmeans_palette(rgba[rgba[:, :, 3] >= 128, :3], 12)
    indices = clean_isolated(mode_downsample(index_rgba(rgba, palette), 330, 330, 12), palette)
    pixels = render(indices, palette)
    output = ROOT / 'assets/levels/layered/power/rotor.png'
    solid_y, solid_x = np.where(pixels[:, :, 3] > 0)
    radius = float(np.hypot(solid_x + .5 - 165, solid_y + .5 - 165).max())
    assert radius < 150, radius
    Image.fromarray(pixels).save(output, optimize=True)
    provenance = {
        'art_source': 'host_image', 'source': str(source.relative_to(ROOT)).replace('\\', '/'),
        'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
        'size': [330, 330], 'pivot_px': [165, 165], 'opaque_radius_px': radius,
        'palette': palette.tolist(), 'source_blades': 7,
    }
    output.with_suffix('.json').write_text(json.dumps(provenance, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(provenance))


if __name__ == '__main__':
    build()
