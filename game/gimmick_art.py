"""PSU 부품의 접지면과 실제 작동 범위에 맞춘 픽셀 시트 재생."""

from math import cos, radians, sin

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl
from game_framework import draw_image


class GimmickArt:
    def __init__(self, images):
        self.images = images
        self.textures = {}

    def _draw(self, name, transform, opacity, bounds, *, frame=0, frames=1,
              angle=0, folder='gimmicks', source=None):
        key = (folder, name)
        if key not in self.textures:
            image = self.images.load(f'levels/environment/{folder}/{name}.png')._borrow()
            _sdl(pico.SDL_SetTextureScaleMode(image.texture, pico.SDL_ScaleModeNearest))
            self.textures[key] = image
        image = self.textures[key]
        if frames > 1:
            height = image.h // frames
            source = (0, height * frame, image.w, height)
        draw_image(image, transform, bounds, opacity, source=source, angle=angle)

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

    def draw_board(self, transform, opacity, bounds, fraction, warning):
        left, _, right, top = bounds
        width, height = right-left, 40
        angle = 76*fraction + (1.3 if warning else 0)
        theta = radians(angle)
        # 가장 왼쪽 PCB 소켓에 물린 단면은 처져도 제자리에 남는다.
        dx, dy = width/2-4, -height/2+4
        cx = left+4 + dx*cos(theta) + dy*sin(theta)
        cy = top + dy*cos(theta) - dx*sin(theta)
        # 기존 PCB 실장대의 단차·금속 기둥을 왼쪽 지형에 그대로 묻는다.
        self._draw('board-seat', transform, opacity, (left-50,top-62,left+4,top-12),
                   folder='structure', source=(33,15,98,123))
        self._draw('board-catch', transform, opacity, (right-7,top-21,right+67,top+65))
        stock = (cx-width/2,cy-height/2,cx+width/2,cy+height/2)
        self._draw('ledge', transform, opacity, stock, angle=angle,
                   folder='structure', source=(121,2,269,64))
        self._draw('carbon-board', transform, opacity, stock, frame=int(warning), frames=2, angle=angle)
        self._draw('board-socket', transform, opacity, (left-33,top-32,left+23,top+6))
