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
        height = image.h // frames
        source = None if frames == 1 else (0, frame*height, image.w, height)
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

    def draw_wind(self, transform, opacity, bounds, phase, elapsed):
        left, floor, _, _ = bounds
        # 팬 프레임 앞에 고정한 국소 배플의 토출구가 흐름의 왼쪽 끝과 만난다.
        unit = 1.6
        stock = (left-101*unit, floor-8*unit, left+9*unit, floor+47*unit)
        self._draw('fan-duct', transform, opacity, stock)
        if phase in ('warning', 'active', 'recovery'):
            frame = int(elapsed*(24 if phase == 'active' else 14)) % 20
            self._draw('fibres', transform, opacity, bounds,
                       frame=frame + (20 if phase == 'active' else 0), frames=40)

    def draw_cover(self, transform, opacity, bounds, fraction):
        left, bottom, right, top = bounds
        unit = (right-left)/60
        axis = (bottom+top)/2
        stock = (left-14*unit, axis-13*unit, left+69*unit, axis+67*unit)
        self._draw('cover', transform, opacity, stock, frame=round(16*fraction), frames=17)
        hinge = (stock[0], axis-16*unit, stock[2], axis+7*unit)
        self._draw('hinge', transform, opacity, hinge)
