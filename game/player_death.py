"""사망 순간의 방전·소멸과 새 게임으로 이어지는 암전."""

from math import cos, sin, tau

from game_framework import SpriteFrame, draw_rect, draw_sprite

from .character import BODY_HEIGHT, DISPLAY_SCALE
from .impact_effects import ELECTRIC, METAL, _draw_streak


DEATH_SECONDS = 1.3
FADE_START = .65
FADE_SECONDS = .55
RESPAWN_FADE_SECONDS = .35


class PlayerDeath:
    def __init__(self, player):
        self.elapsed = 0.
        self.frame = player.clips['hurt'].frames[0]
        self.center = player.visual_center
        self.facing = player.facing

    @property
    def blackout(self):
        return min(1., max(0., (self.elapsed - FADE_START) / FADE_SECONDS))

    def draw(self, transform):
        age = self.elapsed
        x, y = self.center
        dissolve = min(1., max(0., (age - .12) / .38))
        if dissolve < 1:
            frame = self.frame
            width, height = frame.rect[2:]
            scale = DISPLAY_SCALE * (1 - .3 * dissolve)
            position = (x, y - BODY_HEIGHT / 2 + 12 * dissolve)
            size = (width * scale, height * scale)
            draw_sprite(frame, transform, position, size, 1 - dissolve,
                        flip_x=self.facing < 0)
            mask = getattr(frame.image, 'flash_image', None)
            if mask is not None and age < .2:
                draw_sprite(SpriteFrame(mask, frame.rect, frame.pivot), transform,
                            position, size, max(0., 1 - age / .2), flip_x=self.facing < 0)
        for index in range(18):
            duration = .42 + (index % 4) * .09
            if age >= duration:
                continue
            heading = tau * index / 18 + .12 * sin(index * 3)
            distance = (90 + index % 3 * 45) * age ** .65
            px, py = x + cos(heading) * distance, y + sin(heading) * distance
            alpha = (1 - age / duration) ** 1.3
            if index % 3:
                _draw_streak(transform, (px, py), heading, 9 + 12 * alpha,
                             2.2, ELECTRIC, alpha)
            else:
                py -= 110 * age * age
                draw_rect(transform, (px - 2, py - 2, px + 2, py + 2), METAL, alpha)
