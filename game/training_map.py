"""팬 제어 기판의 이동 경로와 환경 배치."""

import json
from pathlib import Path

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl
from game_framework import Collider, GameObject, RenderItem, draw_image

from .character import GROUND_Y


WORLD_BOUNDS = (-1920, -360, 1920, 360)
LEFT, BOTTOM, RIGHT, TOP = WORLD_BOUNDS
GROUND = (LEFT, BOTTOM, RIGHT, GROUND_Y)
WALLS = ((LEFT, GROUND_Y, LEFT + 32, TOP), (RIGHT - 32, GROUND_Y, RIGHT, TOP))
TRAINING_ART = Path(__file__).resolve().parents[1] / 'assets/levels/calibration'
_layout = json.loads((TRAINING_ART / 'layout.json').read_text(encoding='utf-8-sig'))
LOW_WALL = tuple(_layout['low_wall'])
PLATFORMS = tuple(map(tuple, _layout['platforms']))
REJOIN_ENCOUNTER = tuple(map(tuple, _layout['dust_lane']))


class TrainingMap(GameObject):
    colliders = (Collider(GROUND, 'terrain', blocks={'player'}),
                 *(Collider(bounds, 'terrain', blocks={'player', 'enemy'})
                   for bounds in (*WALLS, LOW_WALL)),
                 *(Collider(bounds, 'terrain', blocks={'player'}) for bounds in PLATFORMS))

    def __init__(self, images=None):
        super().__init__()
        self.art = ()
        if images is not None:
            image = images.load(TRAINING_ART / 'bench.png')._borrow()
            _sdl(pico.SDL_SetTextureScaleMode(image.texture, pico.SDL_ScaleModeNearest))
            def draw(transform, opacity):
                draw_image(image, transform, WORLD_BOUNDS, opacity)
            self.art = (RenderItem(draw, draw_order=-3, bounds=WORLD_BOUNDS),)

    def render_items(self):
        return self.art
