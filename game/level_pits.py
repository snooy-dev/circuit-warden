"""실제 바닥 갭의 낙하 판정과 출발 쪽 안전 지점 복귀."""

import json
from pathlib import Path

from game_framework import GameObject, RenderItem, draw_rect

from .effects import DashEffect


PITS_PATH = Path(__file__).resolve().parents[1] / 'assets/levels/pits.json'


class LevelPits(GameObject):
    def __init__(self, region, current_room, *, data=None):
        super().__init__()
        data = json.loads(PITS_PATH.read_text(encoding='utf-8')) if data is None else data
        regions = (region,) if isinstance(region, str) else region
        self.rooms = {room: pits for area in regions for room, pits in data.get(area, {}).items()}
        self.current_room = current_room
        self.recovery_serial = 0
        self.reset()

    def reset(self):
        self.room = None
        self.pits = ()
        self.sides = {}
        self.falling = None

    def observe(self, player):
        room = self.current_room()
        if room != self.room:
            self.reset()
            self.room = room
            self.pits = self.rooms.get(room, ())
        if self.falling is not None and (player.grounded or player.y >= self.falling['top']):
            self.falling = None
        if not player.grounded or not player.can_place_center(player.center):
            return
        left, _, right, _ = player.body.bounds_at(player.collision_position)
        for pit in self.pits:
            if player.y >= pit['top']:
                if right <= pit['left']:
                    self.sides[pit['id']] = 'left'
                elif left >= pit['right']:
                    self.sides[pit['id']] = 'right'

    def resolve(self, player):
        if not player.hp:
            return False
        self.observe(player)
        if self.falling is None:
            self.falling = next((pit for pit in self.pits
                                 if pit['left'] < player.x < pit['right'] and player.y < pit['top']), None)
        pit = self.falling
        if pit is None or player.y > pit['bottom']:
            return False
        side = self.sides.get(pit['id'], 'left' if player.x < (pit['left'] + pit['right']) / 2 else 'right')
        mode = self.level.mode
        mode.clear_input()
        if mode.teleport_link is not None:
            mode.teleport_link.destroy()
            mode.teleport_link = None
        for obj in self.level.objects:
            if isinstance(obj, DashEffect):
                obj.destroy()
        self.level.impact_clock.clear()
        self.level.impact_shake.clear()
        player.recover_from_fall(pit['respawn_' + side])
        self.falling = None
        if player.hp:
            self.recovery_serial += 1
        return True

    def _draw(self, transform, opacity):
        # 갭 내부에만 암부를 놓고 입구 양끝에 작은 위험 표시를 둔다.
        for pit in self.rooms.get(self.current_room(), ()):
            left, right, top, bottom = (pit[key] for key in ('left', 'right', 'top', 'bottom'))
            depth = top - bottom
            for row in range(12):
                upper = top - depth * row / 12
                lower = top - depth * (row + 1) / 12
                draw_rect(transform, (left, lower, right, upper), (6, 9, 13),
                          opacity * (.3 + .65 * row / 11))
            for edge, side in ((left, 1), (right, -1)):
                for row in range(3):
                    x = edge + side * (3 + row * 2)
                    draw_rect(transform, (x - 2, top - 8 - row * 7, x + 2, top - 4 - row * 7),
                              (174, 135, 62), opacity * .85)

    def render_items(self):
        return (RenderItem(self._draw, draw_order=-1),)
