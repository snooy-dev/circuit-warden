"""접점의 충격선과 파편, 처치된 적의 일회성 반동."""

from dataclasses import dataclass
from functools import partial
from math import atan2, ceil, cos, expm1, radians, sin

from game_framework import RenderItem, draw_rect, draw_sprite

from .character import BODY_HEIGHT
from .effects import TransientEffect
from .enemy_effects import draw_enemy_death


ARC_SECONDS = .075
CORPSE_SECONDS = .42
CORPSE_FADE_START = .16
# 사체의 발사 속도·회전·감쇠는 워든 높이와 화면에 맞춘 연출값이다.
CORPSE_SPEED = 4.3 * BODY_HEIGHT
CORPSE_DOWN_SPEED = .85 * BODY_HEIGHT
CORPSE_GRAVITY = 18 * BODY_HEIGHT
CORPSE_DRAG = 3.0
CORPSE_SPIN = 310.0
ELECTRIC = (206, 255, 255)
METAL = (205, 159, 112)


@dataclass(frozen=True, slots=True)
class _Fragment:
    offset: int
    speed: float
    seconds: float
    size: float
    color: tuple[int, int, int]


# 기준 작품의 방향 ±40°를 유지한다. 속도의 단위는 워든 높이/초다.
_FRAGMENTS = (
    _Fragment(-36, 6.3, .13, .038, ELECTRIC),
    _Fragment(-2, 10.5, .085, .028, ELECTRIC),
    _Fragment(31, 6.0, .115, .032, ELECTRIC),
    _Fragment(-19, 3.0, .22, .038, METAL),
    _Fragment(18, 7.2, .18, .030, METAL),
)
_EXTRA_FRAGMENT = _Fragment(38, 5.6, .24, .045, METAL)


def _draw_streak(transform, position, heading, length, width, color, opacity):
    x, y = position
    dx, dy = cos(heading), sin(heading)
    # 사선은 좁은 조각으로 그려 직사각형 면적이 커지지 않도록 한다.
    steps = ceil(length / (width * .75))
    for index in range(steps):
        progress = index / steps
        radius = width * (.5 - .2 * progress)
        a, b = x + dx * length * progress, y + dy * length * progress
        draw_rect(transform, (a - radius, b - radius, a + radius, b + radius),
                  color, opacity * (1 - .38 * progress))


class ImpactBurst(TransientEffect):
    def __init__(self, position, direction, *, strong=False):
        super().__init__()
        self.position = position
        self.heading = atan2(direction[1], direction[0])
        self.fragments = (*_FRAGMENTS, _EXTRA_FRAGMENT) if strong else _FRAGMENTS
        self.size_multiplier = 1.65 if strong else 1.0
        self.time_multiplier = 1.28 if strong else 1.0
        self.duration = max(fragment.seconds for fragment in self.fragments) * self.time_multiplier
        self.elapsed = 0.0

    def update(self, dt):
        self.elapsed = min(self.elapsed + dt, self.duration)
        if self.elapsed >= self.duration:
            self.destroy()

    def _draw(self, transform, opacity):
        x, y = self.position
        age = self.elapsed / self.time_multiplier
        if age < ARC_SECONDS:
            progress = age / ARC_SECONDS
            origin = (x + cos(self.heading) * BODY_HEIGHT * .18 * progress,
                      y + sin(self.heading) * BODY_HEIGHT * .18 * progress)
            for offset, length in ((-15, .22), (11, .33)):
                _draw_streak(transform, origin, self.heading + radians(offset),
                             length * BODY_HEIGHT * (1 + .3 * progress), 2.7, ELECTRIC,
                             opacity * (1 - progress))

        for fragment in self.fragments:
            if age >= fragment.seconds:
                continue
            heading = self.heading + radians(fragment.offset)
            speed = fragment.speed * BODY_HEIGHT
            # 대기 시간 없이 접점 근처에서 서로 분리된 입자가 보인다.
            distance = speed * (.009 - expm1(-6 * self.elapsed) / 6)
            px, py = x + cos(heading) * distance, y + sin(heading) * distance
            alpha = opacity * (1 - age / fragment.seconds)
            size = fragment.size * BODY_HEIGHT * self.size_multiplier
            if fragment.color == ELECTRIC:
                _draw_streak(transform, (px, py), heading, size * 2.3, size * .75,
                             ELECTRIC, alpha)
            else:
                py -= BODY_HEIGHT * 4 * self.elapsed ** 2
                draw_rect(transform, (px - size * .5, py - size * .34,
                                      px + size * .5, py + size * .34), METAL, alpha)

    def render_items(self):
        return (RenderItem(self._draw, draw_order=1),) if self.elapsed < self.duration else ()


class FallenEnemy(TransientEffect):
    def __init__(self, frame, position, size, facing, direction):
        super().__init__()
        self.frame = frame
        self.position = position
        self.size = size
        self.facing = facing
        horizontal = direction[0]
        if horizontal:
            heading = radians(60 if horizontal > 0 else 120)
            self.velocity = CORPSE_SPEED * cos(heading), CORPSE_SPEED * sin(heading)
        else:
            self.velocity = 0.0, -CORPSE_DOWN_SPEED
        self.spin = CORPSE_SPIN * (horizontal or facing)
        self.elapsed = 0.0

    def update(self, dt):
        self.elapsed = min(self.elapsed + dt, CORPSE_SECONDS)
        if self.elapsed >= CORPSE_SECONDS:
            self.destroy()

    def _draw(self, transform, opacity):
        x, y = self.position
        vx, vy = self.velocity
        t = self.elapsed
        drift = -expm1(-CORPSE_DRAG * t) / CORPSE_DRAG
        position = x + vx * drift, y + vy * t - .5 * CORPSE_GRAVITY * t ** 2
        fade = min(1.0, (CORPSE_SECONDS - t) / (CORPSE_SECONDS - CORPSE_FADE_START))
        draw_sprite(self.frame, transform, position, self.size, opacity * fade,
                    flip_x=self.facing < 0, angle=self.spin * drift)

    def render_items(self):
        return (RenderItem(self._draw),) if self.elapsed < CORPSE_SECONDS else ()


class AssemblyCollapse(TransientEffect):
    """무거운 설비는 제자리에서 주저앉고 코어와 단자가 차례로 소등된다."""
    def __init__(self, enemy, effects):
        super().__init__()
        self.frame = enemy.frame
        self.position = (enemy.x, enemy.y)
        self.start_y, self.floor = enemy.y, enemy.floor
        self.size = tuple(value * enemy.DRAW_SCALE for value in self.frame.rect[2:])
        self.facing = enemy.facing
        self.effects = effects
        self.body_draw_order = enemy.BODY_DRAW_ORDER
        self.elapsed = 0.0
        self.duration = 1.6
        self.room = enemy.room

    def update(self, dt):
        self.elapsed = min(self.elapsed + dt, self.duration)
        x, _ = self.position
        fall = min(1.0, self.elapsed / .45) ** 2
        self.position = (x, self.start_y + (self.floor - self.start_y) * fall)
        if self.elapsed >= self.duration:
            self.destroy()

    def _draw(self, transform, opacity):
        if self.effects:
            draw_enemy_death(self, self.effects, transform, opacity, 'back')
        x, y = self.position
        collapse = min(1.0, self.elapsed / .65)
        fade = min(1.0, (self.duration - self.elapsed) / .7)
        draw_sprite(self.frame, transform, (x, y - 16 * collapse), self.size, opacity * fade,
                    flip_x=self.facing < 0, angle=-self.facing * 7 * collapse)

    def render_items(self):
        in_room = partial(self.level.layout.scenery.draw_in_room, self.room)
        body = RenderItem(partial(in_room, self._draw), draw_order=self.body_draw_order)
        if not self.effects:
            return (body,)
        front = partial(draw_enemy_death, self, self.effects, layer='front')
        return body, RenderItem(partial(in_room, front))
