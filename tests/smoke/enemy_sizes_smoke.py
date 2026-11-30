"""전 종의 적용 크기와 보스 세 공격을 실제 SDL 창에서 확인한다."""
import argparse
import json
from pathlib import Path

from engine import Engine
from game.enemy import PowerAssembly
from game_framework.collision import overlaps
from tests.smoke.encounter_smoke import EncounterSmoke
from tests.smoke.layered_environment_smoke import read_frame


KINDS = ('metal_dust', 'cooling_fan', 'leaking_capacitor', 'diode_hopper', 'coil_sentry')
LABELS = (*KINDS, 'boss-lash', 'boss-shot', 'boss-jump-left', 'boss-jump-right')


class EnemySizesSmoke(EncounterSmoke):
    CASE_FRAMES = 360

    def __init__(self, output):
        super().__init__(output, [('power', kind) for kind in (*KINDS, *('power_assembly',) * 4)])
        self.samples = []

    def next_case(self):
        super().next_case()
        if self.scene is None:
            return
        self.label = LABELS[self.case_index]
        self.captures = set()
        self.pending = None
        self.terrain = tuple(c.bounds for c in self.scene.level.layout.terrain)
        enemy, actor = self.enemy, self.scene.character
        if isinstance(enemy, PowerAssembly):
            if 'jump' in self.label:
                left = self.label.endswith('left')
                destination = enemy.x_limits[0 if left else 1]
                enemy.x = destination + (250 if left else -250)
                actor.x = destination + (40 if left else -40)
                enemy._charge_id = 2
            else:
                actor.x = enemy.x - (230 if self.label == 'boss-lash' else 430)
            actor.y = enemy.floor
        self.scene.active_room = None
        self.scene._follow_camera(0, actor.x)
        actor.view_bounds = self.scene.transform.bounds

    def update(self, dt):
        super().update(dt)
        if self.scene is None:
            return
        enemy = self.enemy
        assert not any(overlaps(enemy.hurt_box, rect) for rect in self.terrain), (
            self.label, enemy.state, enemy.hurt_box)
        frame = enemy.frame
        self.samples.append(dict(case=self.label, state=enemy.state, position=enemy.collision_position,
                                 rect=frame.rect, pivot=frame.pivot, scale=enemy.DRAW_SCALE,
                                 image=str(frame.image.path), terrain=self.terrain if self.frame == 1 else None))
        marker = enemy.state
        if isinstance(enemy, PowerAssembly) and enemy.state == 'leap' and enemy.y > enemy.floor + 185:
            marker = 'leap-apex'
        if marker not in self.captures:
            self.captures.add(marker)
            self.pending = marker

    def draw(self):
        if self.scene is None:
            return
        self.scene.draw()
        if self.pending:
            read_frame(self.engine.output_size, self.output / f'{self.label}-{self.pending}.png')
            self.pending = None

    def exit(self):
        super().exit()
        (self.output / 'samples.json').write_text(json.dumps(self.samples), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    scene = EnemySizesSmoke(args.output)
    Engine(1280, 720).run(scene)
    assert len(scene.rows) == len(LABELS), '전 종 화면 검사 도중 종료됨'
    for label, row in zip(LABELS, scene.rows):
        expected = ({'lash_windup', 'lash', 'recover'} if label == 'boss-lash' else
                    {'shot_windup', 'shot', 'recover'} if label == 'boss-shot' else
                    {'jump_windup', 'leap', 'slam', 'recover'} if label.startswith('boss-jump') else
                    {'windup', 'charge', 'recover'})
        assert expected <= set(row['states']), (label, row['states'])
    print('PASS: five species and boss lash, shot, both leap endpoints without body/terrain overlap')
