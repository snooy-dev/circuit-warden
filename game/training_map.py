"""+5VSB 대기전원 회로를 왕복하는 훈련장의 이동 경로."""

import json
from dataclasses import replace
from pathlib import Path

from game_framework import Collider, GameObject

from .character import GROUND_Y
from .layered_environment import LayeredEnvironment
from .terrain_contours import bevels, carve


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
_LOGICAL_COLLIDERS = (
    Collider(GROUND, 'terrain', blocks={'player'}),
    *(Collider(bounds, 'terrain', blocks={'player', 'enemy'})
      for bounds in (*WALLS, LOW_WALL, *PLATFORMS, *CASE_SOLIDS)),
)
_REJOIN_POSITION, _REJOIN_LIMITS = REJOIN_ENCOUNTER
_STANDBY_EXIT = max(PLATFORMS, key=lambda rect: rect[2])
_STANDBY_EDGE, _STANDBY_FEET = _STANDBY_EXIT[2:]
_CONTOURS = bevels(tuple(collider.bounds for collider in _LOGICAL_COLLIDERS), (
    GROUND, *WALLS,
    (-60, GROUND_Y-24, 60, GROUND_Y+24),
    (_STANDBY_EDGE-160, _STANDBY_FEET-32, _STANDBY_EDGE+4, _STANDBY_FEET+32),
    (_REJOIN_LIMITS[0]-40, _REJOIN_POSITION[1]-16,
     _REJOIN_LIMITS[1]+40, _REJOIN_POSITION[1]+16),
))


class TrainingMap(GameObject):
    contours = _CONTOURS
    logical_colliders = _LOGICAL_COLLIDERS
    colliders = tuple(replace(collider, bounds=bounds) for collider in _LOGICAL_COLLIDERS
                      for bounds in carve((collider.bounds,), _CONTOURS))

    def __init__(self, images=None):
        super().__init__()
        self.art = ()
        if images is not None:
            rooms = {'left': (LEFT, BOTTOM, -640, TOP), 'center': (-640, BOTTOM, 640, TOP),
                     'right': (640, BOTTOM, RIGHT, TOP)}
            self.scenery = LayeredEnvironment(images, 'training', rooms, self.logical_colliders, self._visible_room)
            self.scenery.contours = _CONTOURS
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
