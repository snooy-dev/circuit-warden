"""실제 SDL 창에서 지역별 적의 예고·공격·회복과 출구 빛을 캡처한다."""
import argparse
import json
from pathlib import Path

import pico2d.pico2d as pico

from engine import Engine, Scene
from game.encounters import ENCOUNTERS
from game.enemy import ENEMY_TYPES
from game.region_scene import RegionScene
from game.scene import CharacterScene
from tests.smoke.layered_environment_smoke import read_frame


CASES = [('power', kind) for kind in ('metal_dust', 'cooling_fan', 'leaking_capacitor', 'diode_hopper', 'coil_sentry')]
CASES += [('storage', 'coil_sentry'), ('cooling', 'diode_hopper'), ('training', 'diode_hopper')]


class EncounterSmoke(Scene):
    CASE_FRAMES = 180

    def __init__(self, output, cases=CASES):
        self.output = output
        self.cases = cases
        self.case_index = -1
        self.scene = None
        self.rows = []

    def enter(self, engine):
        self.engine = engine
        assert pico.SDL_GetCurrentVideoDriver().decode() == 'windows'
        assert pico.SDL_GetWindowFlags(pico.window) & pico.SDL_WINDOW_SHOWN
        self.next_case()

    def next_case(self):
        if self.scene:
            self.scene.exit()
        self.case_index += 1
        if self.case_index == len(self.cases):
            self.scene = None
            self.engine.stop()
            return
        area, kind = self.cases[self.case_index]
        self.scene = RegionScene(area) if area in ('storage', 'cooling') else CharacterScene(power_supply=area == 'power')
        self.scene.enter(self.engine)
        level = self.scene.level
        if area == 'power':
            level.finish_power_entry()
        if area in ('storage', 'cooling'):
            prefix = 'S' if area == 'storage' else 'C'
            room = next(key for key, entries in ENCOUNTERS.items() if key.startswith(prefix)
                        and any(entry['kind'] == kind for entry in entries))
            level.enter_room(room)
        self.enemy = next(enemy for enemy in level.enemies if type(enemy) is ENEMY_TYPES[kind])
        actor = level.player
        for offset in (-130, 130, -100, 100, -180, 180):
            actor.x, actor.y = self.enemy.x+offset, self.enemy.y
            if actor.can_place_center(actor.center) and (kind == 'cooling_fan' or actor.grounded):
                break
        self.scene.active_room = None
        self.scene._follow_camera(0, actor.x)
        actor.view_bounds = self.scene.transform.bounds
        self.frame = 0
        self.states = set()

    def handle_event(self, event):
        self.scene.handle_event(event)

    def update(self, dt):
        if self.frame >= self.CASE_FRAMES:
            self.rows.append({'area': self.cases[self.case_index][0], 'kind': self.cases[self.case_index][1],
                              'states': sorted(self.states), 'frames': self.frame})
            self.next_case()
            if self.scene is None:
                return
        self.enemy.update(1/60)
        self.states.add(self.enemy.state)
        self.frame += 1

    def draw(self):
        if self.scene is None:
            return
        self.scene.draw()
        if self.frame in (1, 24, 44, 60, 76, 100, 135, 175):
            area, kind = self.cases[self.case_index]
            read_frame(self.engine.output_size, self.output / f'{area}-{kind}-{self.frame:03}-{self.enemy.state}.png')

    def exit(self):
        if self.scene:
            self.scene.exit()
        (self.output / 'summary.json').write_text(json.dumps(self.rows, indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--width', type=int, default=1280)
    parser.add_argument('--case', action='append', choices=[':'.join(case) for case in CASES])
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    cases = [case for case in CASES if not args.case or ':'.join(case) in args.case]
    Engine(args.width, 720).run(EncounterSmoke(args.output, cases))
