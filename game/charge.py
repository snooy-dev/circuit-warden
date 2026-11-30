"""사전 생성 PNG 전하와 거리 활성화. 픽셀 생성은 제작 도구에서만 수행한다."""

import json
from functools import partial
from math import exp, floor, hypot, isfinite
from pathlib import Path

import pico2d.pico2d as pico
from engine.rendering.drawing import _sdl

from game_framework import GameObject, RenderItem, SpriteFrame, draw_sprite, draw_rect


ACTIVATION_DISTANCE = 300
MAX_CAST_CHARGES = 3
CLICK_RADIUS = 48
SIZE = 80
ASSETS = Path(__file__).resolve().parents[1] / 'assets/charge/baked'


class ChargeArt:
    def __init__(self, images):
        data = json.loads((ASSETS / 'charge.json').read_text(encoding='utf-8'))
        self.steps = data['steps']
        width, height = data['size']
        columns = data['columns']
        pivot = tuple(v / n for v, n in zip(data['origin'], data['size']))
        self.frames = []
        for step in range(self.steps + 1):
            image = images.load(ASSETS / f'charge-{step:02}.png')
            _sdl(pico.SDL_SetTextureScaleMode(image._borrow().texture, pico.SDL_ScaleModeNearest))
            self.frames.append(tuple(SpriteFrame(image, (i % columns * width, i // columns * height,
                                                        width, height), pivot)
                                     for i in range(data['count'])))

    def frame(self, elapsed, value):
        # shortcut: 표시값은33단계, 단계 차이가 보이면 생성기의 샘플 수를 늘린다.
        step = floor(value * self.steps + .5)
        return self.frames[step][floor(elapsed * 24) % 72]


class Charge(GameObject):
    def __init__(self, art, position):
        super().__init__()
        self.art, self.position = art, tuple(position)
        self.elapsed = self.value = self.velocity = 0.0
        self.active = False
        self.spent = False
        self.spent_elapsed = 0.0
        self.spawn_opacity = 1.0

    def on_spawn(self):
        self.active = self.can_activate(self.level.mode.activation_origin)

    def spend(self):
        self.spent = True
        self.active = False

    def on_destroy(self):
        self.art = None

    def in_range(self, origin):
        x, y = origin
        radius = getattr(self.level, 'charge_range', ACTIVATION_DISTANCE)
        return not self.spent and hypot(self.position[0] - x, self.position[1] - y) <= radius

    def can_activate(self, origin):
        return (self.level is not None and self.in_range(origin)
                and self.level.player.can_teleport(self.position))

    def update(self, dt):
        if not isfinite(dt) or dt < 0:
            raise ValueError('dt는 유한한 비음수 초여야 합니다.')
        if self.spent:
            self.spent_elapsed += dt
            return
        self.active = self.can_activate(self.level.mode.activation_origin)
        if dt == 0:
            return
        self.elapsed = (self.elapsed + dt) % 3
        w = 18 if self.active else 14
        error = self.value - self.active
        c, decay = self.velocity + w * error, exp(-w * dt)
        self.value = self.active + (error + c * dt) * decay
        self.velocity = (self.velocity - w * c * dt) * decay
        if not 0 <= self.value <= 1:
            self.value, self.velocity = min(1, max(0, self.value)), 0.0
        if abs(self.value - self.active) < .00005 and abs(self.velocity) < .001:
            self.value, self.velocity = float(self.active), 0.0

    def _draw(self, transform, opacity):
        frame = self.art.frame(self.elapsed, self.value)
        draw_sprite(frame, transform, self.position, frame.rect[2:], opacity)
        if getattr(self.level, 'automatic_charge_target', None) is self:
            # 화면 픽셀 배율에 따라 과도하게 커지는 원 대신 작은 네 귀퉁이.
            x, y = self.position
            for sx in (-1, 1):
                for sy in (-1, 1):
                    cx, cy = x + sx * 25, y + sy * 25
                    for w, h in ((8, 2), (2, 8)):
                        left = cx - w if sx > 0 else cx
                        bottom = cy - h if sy > 0 else cy
                        draw_rect(transform, (left-1, bottom-1, left+w+1, bottom+h+1),
                                  (10, 23, 33), opacity)
                        draw_rect(transform, (left, bottom, left+w, bottom+h),
                                  (216, 250, 240), opacity)

    def render_items(self):
        if self.spent:
            return ()
        draw = self._draw
        layout = getattr(self.level, 'layout', None)
        if layout is not None:
            room = layout.room_at(self.position)
            if room is None:
                return ()
            draw = partial(layout.scenery.draw_in_room, room, draw)
        return (RenderItem(draw, draw_order=-1, opacity=self.spawn_opacity),)
