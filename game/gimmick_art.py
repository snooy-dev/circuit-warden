"""PSU 부품의 접지면과 실제 작동 범위에 맞춘 픽셀 시트 재생."""

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl
from game_framework import draw_image


class GimmickArt:
    def __init__(self, images):
        self.images = images
        self.textures = {}

    def _draw(self, name, transform, opacity, bounds, *, frame=0, frames=1):
        if name not in self.textures:
            image = self.images.load(f'levels/environment/gimmicks/{name}.png')._borrow()
            _sdl(pico.SDL_SetTextureScaleMode(image.texture, pico.SDL_ScaleModeNearest))
            self.textures[name] = image
        image = self.textures[name]
        source = None
        if frames > 1:
            height = image.h // frames
            source = (0, height * frame, image.w, height)
        draw_image(image, transform, bounds, opacity, source=source)

    def draw_contacts(self, transform, opacity, bounds, phase, elapsed):
        left, floor, right, top = bounds
        unit = (top-floor)/20
        # 상단의 구리 접점은 피해 범위 안에, 하단의 기판 체결 나사는 지형 앞에 놓인다.
        stock = (left, floor-7*unit, right, top)
        self._draw('terminals', transform, opacity, stock)
        if phase in ('warning', 'active'):
            frame = int(elapsed*(16 if phase == 'active' else 10)) % 8
            self._draw('discharge', transform, opacity, stock,
                       frame=frame + (8 if phase == 'active' else 0), frames=16)

    def draw_spring(self, transform, opacity, bounds, fraction):
        left, floor, right, top = bounds
        stock = (left-12, floor-10, right+14, top+11)
        self._draw('spring', transform, opacity, stock, frame=round(8*fraction), frames=9)

    def draw_pins(self, transform, opacity, bounds):
        left, floor, right, top = bounds
        self._draw('solder-pins', transform, opacity, (left-10, floor-12, right+12, top+3))
