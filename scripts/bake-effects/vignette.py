"""화면 비율에 맞춰 늘릴 부드러운 검정 알파 마스크를 굽는다."""
from math import hypot
from pathlib import Path

from PIL import Image


def bake():
    size = 512
    image = Image.new('RGBA', (size, size))
    pixels = []
    for y in range(size):
        for x in range(size):
            radius = hypot(2 * x / (size - 1) - 1, 2 * y / (size - 1) - 1)
            t = min(1., max(0., (radius - .45) / .9))
            pixels.append((0, 0, 0, round(255 * .62 * t * t * (3 - 2 * t))))
    image.putdata(pixels)
    target = Path(__file__).resolve().parents[2] / 'assets/effects/vignette.png'
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target)


if __name__ == '__main__':
    bake()
