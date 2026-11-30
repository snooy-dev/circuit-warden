"""실제 SDL 입력으로 양방향 회피·회복 반격과 2단계 보스 처치를 기록한다."""

import argparse
import json
from itertools import count
from pathlib import Path
from unittest.mock import patch

import pico2d.pico2d as pico

from engine import Engine, Scene
from game.encounters import ENCOUNTERS
from game.enemy import ENEMY_TYPES
from game.region_scene import RegionScene
from game.scene import CharacterScene
from game_framework.collision import overlaps
from tests.smoke.layered_environment_smoke import read_frame
from tests.smoke.power_supply_smoke import BossControls, CombatKeys


FIELD = (('training', 'metal_dust'), ('power', 'cooling_fan'), ('power', 'leaking_capacitor'),
         ('cooling', 'diode_hopper'), ('storage', 'coil_sentry'))
BOSS = ('lash', 'shot', 'leap', 'surge')
WARNINGS = ('lash_windup', 'shot_windup', 'jump_windup', 'surge_windup')


def lane(level, enemy, side):
    terrain = [c.bounds_at(obj.collision_position) for obj in level.objects
               for c in obj.colliders if c.layer == 'terrain']
    choices = []
    for left, _, right, floor in terrain:
        for x in range(round(left) + 55, round(right) - 55, 32):
            far = x + side * 270
            if not left + 24 < far < right - 24:
                continue
            clear = (min(x, far) - 48, floor + .1, max(x, far) + 48, floor + 175)
            if any(overlaps(clear, rect) for rect in terrain):
                continue
            if enemy.room and level.layout.room_at((x, floor + 40)) != enemy.room:
                continue
            choices.append((abs(x - enemy.x) + 2 * abs(floor - enemy.y), x, floor))
    assert choices, ('양방향 입력 검사 지점', enemy.room, type(enemy).__name__, side)
    _, x, floor = min(choices)
    return x, floor


class CombatQualitySmoke(Scene):
    def __init__(self, output, cases):
        self.output = output
        self.cases = iter(cases)
        self.rows = []
        self.scene = None
        self.done = False

    def enter(self, engine):
        self.engine = engine
        assert pico.SDL_GetCurrentVideoDriver().decode() == 'windows'
        assert pico.SDL_GetWindowFlags(pico.window) & pico.SDL_WINDOW_SHOWN
        self.next_case()

    def next_case(self):
        if self.scene:
            self.keys.release()
            self.scene.exit()
        case = next(self.cases, None)
        if case is None:
            self.scene = None
            self.done = True
            self.engine.stop()
            return
        self.area, self.kind, self.side = case
        self.tag = f'{self.area}-{self.kind}-{"right" if self.side > 0 else "left"}'
        self.scene = (RegionScene(self.area) if self.area in ('storage', 'cooling')
                      else CharacterScene(power_supply=self.area == 'power'))
        self.scene.enter(self.engine)
        l = self.scene.level
        self.actor = l.player
        self.keys = BossControls() if self.kind in (*BOSS, 'battle') else CombatKeys()
        self.pending = None
        self.seen = set()
        self.frames = 0
        self.moved = False
        self.lowest_hp = self.actor.hp
        self.marks = []
        self.last_inputs = []
        if self.area == 'power':
            l.finish_power_entry()
        if self.area in ('storage', 'cooling'):
            room = next(room for room, entries in ENCOUNTERS.items()
                        if room.startswith(self.area[0].upper()) and any(e['kind'] == self.kind for e in entries))
            l.enter_room(room)
        if self.kind in (*BOSS, 'battle'):
            self.enemy = l.boss
            if self.kind == 'battle':
                self.actor.x, self.actor.y = l.layout.stations['relay'][1]
                self.actor.y -= 41.5
                self.keys.tap(pico.SDLK_w)
            else:
                self.actor.x = self.enemy.x + self.side * (164 if self.kind == 'shot' else 210)
                self.actor.y = self.enemy.floor
                self.enemy._charge_id = BOSS.index(self.kind)
                self.enemy._introduced = True
                if self.kind == 'shot':
                    self.enemy.hp = self.enemy.MAX_HP // 2
                    self.enemy.phase = 2
                self.enemy._choose_attack(self.actor, self.actor.x - self.enemy.x)
        else:
            self.enemy = next(enemy for enemy in l.enemies if type(enemy) is ENEMY_TYPES[self.kind])
            x, self.floor = lane(l, self.enemy, self.side)
            e = self.enemy
            low, high = e.x_limits
            e.x_limits = (x + low - e.home_x, x + high - e.home_x)
            e.x = e.home_x = x
            e.y = self.floor + (36 if self.kind == 'cooling_fan' else 0)
            if self.kind == 'diode_hopper':
                e.floor = self.floor
            gap = 72 if self.kind == 'metal_dust' else 112
            self.actor.x, self.actor.y = x + self.side * gap, self.floor
        if self.kind != 'battle':
            for enemy in tuple(l.enemies):
                if enemy is not self.enemy:
                    enemy.destroy()
        self.scene.active_room = None
        self.scene._follow_camera(0, self.actor.x)
        self.actor.view_bounds = self.scene.transform.bounds
        self.initial = self.actor.collision_position
        self.enemy_hp = self.enemy.hp
        self.death_frame = None

    def handle_event(self, event):
        if event.type == pico.SDL_WINDOWEVENT and event.event in (
                pico.SDL_WINDOWEVENT_FOCUS_LOST, pico.SDL_WINDOWEVENT_MINIMIZED):
            self.keys.release()
        self.scene.handle_event(event)

    def mark(self, name):
        if name not in self.seen:
            self.seen.add(name)
            self.pending = name
            self.marks.append((self.frames, name, self.actor.hp, self.enemy.hp))

    def field_input(self):
        e, a, keys = self.enemy, self.actor, self.keys
        gap = (a.x - e.x) * self.side
        if e.state in ('windup', 'charge'):
            if self.kind == 'coil_sentry':
                if e.state == 'charge' and .04 <= e.state_elapsed < .16:
                    keys.hold(pico.SDLK_SPACE, True)
                if a.jump_phase == 'fall':
                    keys.hold(pico.SDLK_SPACE, False)
            else:
                clearance = 169 if self.kind == 'leaking_capacitor' else 120
                keys.walk(self.side if gap < clearance + 20 else 0)
        elif e.state == 'recover':
            keys.walk(-self.side if gap > 106 else 0)
            if 65 < gap < 136 and a.attack_cooldown_remaining <= .015:
                keys.walk(-self.side)
                keys.tap(pico.SDLK_j)

    def update(self, dt):
        a, e = self.actor, self.enemy
        before = e.state
        self.scene.update(1 / 60)
        self.frames += 1
        if self.frames % 8 == 0:
            self.last_inputs.append((self.frames, round(a.x), round(a.y), a.state, a.move_direction,
                                     tuple(sorted(self.keys.held)), e.state))
            self.last_inputs = self.last_inputs[-15:]
        self.lowest_hp = min(self.lowest_hp, a.hp)
        self.moved |= abs(a.x - self.initial[0]) > 12 or abs(a.y - self.initial[1]) > 25
        if self.kind == 'battle':
            layout = self.scene.level.layout
            if self.frames == 1:
                assert layout.power_restored and a.hp == a.MAX_HP
                a.x, a.y = e.x + 240, e.floor
                self.initial = a.collision_position
                return
            if e.hp:
                self.keys.step(a, e)
                if e.state_elapsed > .055:
                    self.mark(e.state)
                if e.state in ('intro', 'overload', 'surge', 'stagger') and e.state_elapsed >= .48:
                    self.mark(e.state + '-peak')
                if e.state == 'overload' and e.state_elapsed >= .72:
                    self.mark('overload-settle')
            else:
                if 'death' not in self.seen:
                    self.keys.release()
                    self.mark('death')
                    self.death_frame = self.frames
                age = (self.frames - self.death_frame) / 60
                if age >= .48:
                    self.mark('death-peak')
                if age >= .85:
                    self.mark('death-settle')
                self.keys.walk(-1)
                if layout.reached_output:
                    assert layout.boss_defeated and {
                        'intro-peak', 'overload-peak', 'surge-peak', 'stagger-peak', 'death-peak', *BOSS
                    } <= self.seen
                    self.mark('output')
        else:
            assert a.hp == a.MAX_HP, self.diagnostic('회피 중 피격')
            is_boss = self.kind in BOSS
            if is_boss:
                self.keys.step(a, e)
            else:
                self.field_input()
            fraction = e.state_elapsed / max(.001, e.TIMINGS.get(e.state, 0))
            if .30 < fraction < .90 and e.state not in ('idle', 'approach'):
                self.mark(e.state)
            if e.state == 'surge' and e.state_elapsed >= .48:
                self.mark('surge-peak')
            if (self.kind in ('coil_sentry', 'shot') and e.state == e.VOLLEY_STATE
                    and e._shots_fired and not self.pending):
                phase = e.clips[e.VOLLEY_STATE].frames.index(e.frame)
                pose = ('kick', 'return', 'settle')[phase]
                self.mark(f'bolt-{e._shots_fired}-{pose}')
            if e.hp < self.enemy_hp and 'counter' not in self.seen:
                assert before in ('recover', 'stagger') and self.moved, self.diagnostic('반격 구간')
                self.mark('counter')
            if 'counter' in self.seen:
                required = ({WARNINGS[BOSS.index(self.kind)], self.kind,
                             'stagger' if self.kind == 'surge' else 'recover'}
                            if is_boss else {'windup', 'charge', 'recover'})
                if self.kind == 'leap':
                    required.add('slam')
                if self.kind in ('coil_sentry', 'shot'):
                    required.update(f'bolt-{i}-{pose}' for i in range(1, e.shot_count + 1)
                                    for pose in ('kick', 'return', 'settle'))
                if required <= self.seen and not self.pending:
                    self.finish_case()
                    return
        if self.kind == 'battle' and 'output' in self.seen and not self.pending:
            self.finish_case()
            return
        assert a.hp > 0 and self.frames < (6900 if self.kind == 'battle' else 450), self.diagnostic('시간/체력')

    def diagnostic(self, reason):
        return (reason, self.tag, self.frames, self.actor.collision_position, self.actor.state, self.actor.hp,
                self.enemy.collision_position, self.enemy.state, self.enemy.hp, self.marks, self.last_inputs)

    def finish_case(self):
        self.rows.append(dict(case=self.tag, frames=self.frames, hp=self.lowest_hp,
                              actor_start=self.initial, samples=self.marks))
        print('PASS', self.tag, self.frames, 'frames', self.lowest_hp, 'HP', flush=True)
        self.next_case()

    def draw(self):
        if self.scene:
            self.scene.draw()
            if self.pending:
                read_frame(self.engine.output_size, self.output / f'{self.tag}-{self.pending}.png')
                self.pending = None

    def exit(self):
        if self.scene:
            self.scene.exit()
        path = self.output / 'results.json'
        existing = json.loads(path.read_text(encoding='utf-8')) if path.exists() else []
        rows = {row['case']: row for row in existing}
        rows.update({row['case']: row for row in self.rows})
        path.write_text(json.dumps(list(rows.values()), indent=2), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--width', type=int, default=1280, choices=(1024, 1280))
    parser.add_argument('--case', action='append', choices=[kind for _, kind in FIELD] + [*BOSS, 'battle'])
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    encounters = (*FIELD, *(('power', kind) for kind in BOSS))
    cases = [(area, kind, side) for area, kind in encounters for side in (-1, 1)]
    cases.append(('power', 'battle', 1))
    smoke = CombatQualitySmoke(args.output, [c for c in cases if not args.case or c[1] in args.case])
    with (patch('engine.loop.perf_counter', count(0, 1 / 120).__next__),
          patch('engine.loop.sleep', lambda _: None)):
        Engine(args.width, 720).run(smoke)
    assert smoke.done, 'SDL 검사가 끝나기 전에 창이 닫혔습니다.'
