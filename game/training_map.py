"""+5VSB 대기전원 회로를 왕복하는 훈련장의 이동 경로."""

import json
from pathlib import Path

from game_framework import Collider, GameObject

from .character import GROUND_Y
from .layered_environment import LayeredEnvironment


WORLD_BOUNDS = (-1920, -360, 1920, 360)
LEFT, BOTTOM, RIGHT, TOP = WORLD_BOUNDS
GROUND = (LEFT, BOTTOM, RIGHT, GROUND_Y)
WALLS = ((LEFT, GROUND_Y, LEFT + 32, TOP), (RIGHT - 32, GROUND_Y, RIGHT, TOP))
TRAINING_ART = Path(__file__).resolve().parents[1] / 'assets/levels/calibration'
_layout = json.loads((TRAINING_ART / 'layout.json').read_text(encoding='utf-8-sig'))
LOW_WALL = tuple(_layout['low_wall'])
PLATFORMS = tuple(map(tuple, _layout['platforms']))
CASE_SOLIDS = tuple(map(tuple, _layout['case_solids']))
REJOIN_ENCOUNTER = tuple(map(tuple, _layout['dust_lane']))


class TrainingMap(GameObject):
    colliders = (Collider(GROUND, 'terrain', blocks={'player'}),
                 *(Collider(bounds, 'terrain', blocks={'player', 'enemy'})
                   for bounds in (*WALLS, LOW_WALL)),
                 *(Collider(bounds, 'terrain', blocks={'player', 'enemy'}) for bounds in (*PLATFORMS, *CASE_SOLIDS)))

    def __init__(self, images=None):
        super().__init__()
        self.art = ()
        if images is not None:
            rooms = {'left': (LEFT, BOTTOM, -640, TOP), 'center': (-640, BOTTOM, 640, TOP),
                     'right': (640, BOTTOM, RIGHT, TOP)}
            self.scenery = LayeredEnvironment(images, 'training', rooms, self.colliders, self._visible_room)
            self.art = self.scenery.items

    def _visible_room(self):
        x = self.level.player.x
        return 'left' if x < -640 else 'right' if x >= 640 else 'center'

    def render_items(self):
        return self.art

    def on_destroy(self):
        if self.art:
            self.scenery.atmosphere.close()

    def update(self, dt):
        if self.art:
            self.scenery.update(dt)
