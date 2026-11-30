"""실제 SDL 입력으로 전원 구역의 분기·복구·보스 공간·출력 동선을 검사한다."""

import argparse
import json
import os
from itertools import count
from math import isclose
from pathlib import Path
from unittest.mock import patch

import pico2d.pico2d as pico

from engine import Engine
from game.character import SPEED
from game.effects import SpriteEffect
from game.enemy import CoolingFan, LeakingCapacitor
from game.power_supply_map import MAP_FILE
from game.scene import DEFAULT_SIZE, CharacterScene
from tests.smoke.character_smoke import push_restart, CharacterSmoke, push_key


class PowerSupplySmoke(CharacterScene):
    capture = CharacterSmoke.capture

    def __init__(self, output_dir, *, encounters_only=False, boss_only=False, ground_first=False, capacitor=False,
                 transformer=False, intake_only=False, layout_only=False):
        super().__init__(power_supply=True)
        self.output_dir = output_dir
        self.source_transform = json.loads(MAP_FILE.read_text(encoding='utf-8'))['source_transform']
        self.elapsed = self.next_step = 0
        self.rooms = []
        self.screenshot = None
        self.passed = False
        self.encounters_only = encounters_only
        self.boss_only = boss_only
        self.ground_first = ground_first
        self.capacitor = capacitor
        self.transformer = transformer
        self.intake_only = intake_only
        self.layout_only = layout_only

    def enter(self, engine):
        super().enter(engine)
        if self.intake_only or self.layout_only or self.transformer or self.capacitor or self.ground_first:
            # 이동면 검사는 전투와 분리한다. 보스·몬스터 전용 검사는 실제 적을 유지한다.
            for enemy in tuple(self.level.enemies):
                if enemy is not self.level.boss:
                    enemy.destroy()
        if self.layout_only:
            self.scenario = self.check_layout_changes()
        elif self.intake_only:
            self.scenario = self.check_intake()
        elif self.transformer:
            self.scenario = self.cross_transformer()
        elif self.capacitor:
            self.scenario = self.check_capacitor()
        elif self.ground_first:
            self.scenario = self.explore_east()
        elif self.boss_only:
            self.scenario = self.check_boss_only()
        else:
            self.scenario = self.check_monsters() if self.encounters_only else self.exercise()

    def update(self, dt):
        super().update(dt)
        self.elapsed += dt
        if not self.rooms or self.rooms[-1] != self.active_room:
            self.rooms.append(self.active_room)
        if self.elapsed >= self.next_step:
            try:
                self.next_step = self.elapsed + next(self.scenario)
            except StopIteration:
                self.passed = True
                self.engine.stop()

    def draw(self):
        super().draw()
        if self.screenshot and self.output_dir:
            self.capture(self.screenshot)
        self.screenshot = None

    @property
    def layout(self):
        return self.level.layout

    @property
    def feet(self):
        return self.character.x, self.character.y

    def author_point(self, x, y, room=None):
        transform = self.source_transform
        x += sum(width for cut, width in transform['x_insertions'] if x > cut)
        y += transform['y_offset'] + transform['room_y_offsets'].get(room, 0)
        return self.layout._point(x, y)

    def wait_until(self, condition, *, expected, timeout=3):
        deadline = self.elapsed + timeout
        while not condition():
            assert self.elapsed < deadline, (expected, self.active_room, self.feet,
                                             self.character.state, self.rooms)
            yield 0

    def tap(self, key):
        push_key(key)
        push_key(key, pico.SDL_KEYUP)
        yield 0

    def move_to(self, x, *, jump=False):
        target_x, _ = self.author_point(x, 0)
        direction = 1 if target_x >= self.feet[0] else -1
        key = pico.SDLK_d if direction > 0 else pico.SDLK_a
        if jump:
            yield from self.wait_until(lambda: self.character.grounded, expected='점프 전 착지')
            push_key(pico.SDLK_SPACE)
        distance = abs(self.feet[0] - target_x)
        if distance > .05:
            push_key(key)
        if jump:
            yield from self.wait_until(lambda: not self.character.grounded, expected='이륙')
        if distance > .05:
            deadline = self.elapsed + distance / SPEED + 8
            next_hit = 0
            step_jump = None
            while direction * (self.feet[0] - target_x) < -.05:
                assert self.elapsed < deadline and self.character.hp, (x, target_x, self.feet, self.active_room)
                if not jump:
                    if step_jump is not None and self.elapsed > step_jump + .1 and self.character.grounded:
                        push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
                        step_jump = None
                    if (step_jump is None and self.character.grounded
                            and abs(self.character.clamped_horizontal_target(
                                self.character.x + direction * 12) - self.character.x) < .01):
                        # 긴 이동 경로에 새로 접지한 턱은 실제 기본 점프로 넘는다.
                        push_key(pico.SDLK_SPACE)
                        step_jump = self.elapsed
                if not jump and self.elapsed >= next_hit and any(
                        enemy.hp and abs(enemy.x-self.character.x) < 150
                        and abs(enemy.y-self.character.y) < 90 for enemy in self.level.enemies):
                    push_key(pico.SDLK_j)
                    push_key(pico.SDLK_j, pico.SDL_KEYUP)
                    next_hit = self.elapsed + .36
                yield 0
            push_key(key, pico.SDL_KEYUP)
            if step_jump is not None:
                push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
        if jump:
            yield from self.wait_until(lambda: self.character.grounded, expected='점프 후 착지')
            push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
        yield 0

    def land_at(self, y):
        yield from self.wait_until(lambda: self.character.grounded, expected=('착지', y))
        _, target_y = self.author_point(0, y, self.active_room)
        assert isclose(self.feet[1], target_y, abs_tol=.01), (
            y, target_y, self.feet, self.active_room, tuple(self.rooms))

    def walk(self, *waypoints):
        for x, y in waypoints:
            yield from self.move_to(x)
            yield from self.land_at(y)

    def jump(self, *waypoints):
        for x, y in waypoints:
            yield from self.move_to(x, jump=True)
            yield from self.land_at(y)

    def expect_room(self, room):
        assert self.active_room == room, (room, self.active_room, self.feet, self.rooms)
        left, bottom, right, top = self.layout.rooms[room]
        cx, cy = self.camera_center
        assert left < cx < right and bottom < cy < top, (room, self.camera_center)

    def shot(self, name):
        self.screenshot = name
        yield 0

    def check_intake(self):
        yield 3.1
        yield from self.shot('intake-start')
        yield from self.walk((610, 1352))
        yield from self.jump((746, 1232))
        yield from self.shot('intake-west-landing')
        yield from self.walk((1020, 1352))
        yield from self.jump((894, 1232))
        yield from self.shot('intake-east-landing')
        yield from self.walk((610, 1352))
        yield from self.jump((746, 1232))
        yield from self.walk((1150, 1352))
        yield from self.shot('intake-solid-step-crossing')
        yield from self.walk((1400, 1352), (1930, 1352))
        self.expect_room('rift')
        yield from self.walk((1020, 1352))
        yield from self.jump((894, 1232))
        yield from self.walk((610, 1352))
        self.expect_room('intake')
        for index, angle in enumerate((0, 45, 90, 135)):
            self.layout.rotor_angle = angle
            yield from self.shot(f'intake-rotor-{index}')
        for center in self.layout.charge_sites[0]:
            assert self.character.can_place_center(center)
        print('PASS intake west/east landings, solid-step crossings, exit return, fan rotation and charge clearance')

    def check_layout_changes(self):
        self.level.finish_power_entry()
        # 각 변경 구간의 출발면에 직접 배치하고 실제 SDL 입력·착지를 검사한다.
        cases = (
            ('intake-west', 610, 1352, 746, 1232),
            ('intake-east', 1020, 1352, 894, 1232),
            ('gauge-low', 2780, 1236, 2900, 1136),
            ('gauge-upper', 3040, 1136, 3200, 1060),
            ('rift-return', 2190, 2156, 2070, 2052),
            ('rift-next', 2000, 2052, 2120, 1916),
            ('ring-left-return', 2940, 2156, 2810, 2064),
            ('ring-right-return', 3715, 2136, 3800, 2066),
            ('ring-left-rise', 2810, 2064, 2920, 1940),
            ('ring-right-rise', 3830, 2066, 3700, 1940),
            ('kiln-upper', 6070, 1320, 6200, 1210),
            ('balcony-rise', 5840, 790, 5750, 674),
            ('braid-step', 3260, 2656, 3380, 2566),
        )
        for name, x, y, target_x, target_y in cases:
            px, py = self.author_point(x, y)
            self.character.arrive_at_charge((px, py + 41.5))
            yield .05
            assert self.character.grounded, (name, self.feet)
            yield from self.jump((target_x, target_y))
            yield from self.shot(name)
            print('PASS', name, flush=True)
        for start, finish in ((610, 1020), (1020, 610)):
            px, py = self.author_point(start, 1352)
            self.character.arrive_at_charge((px, py + 41.5))
            yield .05
            yield from self.walk((finish, 1352))
        print(f'PASS {len(cases)} changed-layout jumps and 2 grounded-step routes')

    def fight_boss(self):
        boss, actor = self.level.boss, self.character
        player_half = actor.body.bounds[2]
        body_half = boss.body.bounds[2]
        attack_min = body_half + player_half + 6
        attack_max = body_half + actor.swords[1].bounds[2] - 8
        melee_gap = (attack_min + attack_max) / 2
        lash_clearance = boss.lash_boxes[1].bounds[2] + player_half + 12
        slam_clearance = boss.slam_box.bounds[2] + player_half + 12
        direction = 0
        jump_started = None
        seen = set()
        deadline = self.elapsed + 50
        while boss.hp:
            assert self.elapsed < deadline and actor.hp > 0, (
                '보스 처치', self.feet, actor.hp, boss.hp, boss.x, boss.state)
            if boss.state not in seen:
                seen.add(boss.state)
                self.screenshot = 'boss-' + boss.state
            if boss.y > boss.floor + 170 and 'apex' not in seen:
                seen.add('apex')
                self.screenshot = 'boss-apex'
            if boss.bolt is not None and abs(boss.x - boss.bolt[0]) > 155 and 'bolt-flight' not in seen:
                seen.add('bolt-flight')
                self.screenshot = 'boss-bolt-flight'
            gap = boss.x - actor.x
            toward = 1 if gap > 0 else -1
            target_gap = melee_gap if 'shot' in seen else lash_clearance + 40
            move = toward if abs(gap) > target_gap + 8 else -toward if abs(gap) < target_gap - 8 else 0
            dash_away = False
            if boss.state in ('jump_windup', 'leap', 'slam'):
                from_landing = actor.x - boss.landing
                move = (1 if from_landing > 0 else -1) if abs(from_landing) < slam_clearance else 0
            elif boss.state in ('lash_windup', 'lash') and toward != boss.facing:
                move = -toward if abs(gap) < lash_clearance else 0
                dash_away = bool(move and boss.state == 'lash_windup'
                                 and abs(gap) + SPEED * boss.state_remaining < lash_clearance)
            if direction != move:
                if direction:
                    push_key(pico.SDLK_d if direction > 0 else pico.SDLK_a, pico.SDL_KEYUP)
                if move:
                    push_key(pico.SDLK_d if move > 0 else pico.SDLK_a)
                direction = move
            bolt_close = (boss.bolt is not None
                          and 0 <= (actor.x - boss.bolt[0]) * boss.facing
                          < boss.bolt_box.bounds[2] + player_half + 100)
            if jump_started is not None and actor.grounded and self.elapsed - jump_started > .2:
                push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
                jump_started = None
            elif dash_away and actor.grounded and actor.state in ('idle', 'run'):
                yield from self.tap(pico.SDLK_LSHIFT)
            elif jump_started is None and actor.grounded and bolt_close:
                push_key(pico.SDLK_SPACE)
                jump_started = self.elapsed
            elif (boss.state == 'recover' and boss.state_remaining > .10 and attack_min < abs(gap) < attack_max
                  and actor.state in ('idle', 'run') and not actor.pushback_remaining):
                if actor.facing != toward:
                    push_key(pico.SDLK_d if toward > 0 else pico.SDLK_a)
                    yield 0
                    push_key(pico.SDLK_d if toward > 0 else pico.SDLK_a, pico.SDL_KEYUP)
                    direction = 0
                yield from self.tap(pico.SDLK_j)
            yield 0
        for key in (pico.SDLK_a, pico.SDLK_d, pico.SDLK_SPACE):
            push_key(key, pico.SDL_KEYUP)
        assert {'lash', 'shot', 'leap', 'slam'} <= seen, seen
        yield from self.shot('boss-defeated')

    def check_boss_only(self):
        self.level.finish_power_entry()
        self.character.x, self.character.y = self.layout.stations['relay'][1]
        self.character.y -= 41.5
        yield from self.tap(pico.SDLK_w)
        self.character.x, self.character.y = self.author_point(2440, 632)
        yield 0
        yield from self.fight_boss()
        yield from self.walk((570, 632))
        assert self.layout.reached_output

    def check_monsters(self):
        actor = self.character
        self.level.finish_power_entry()
        dust = self.level.enemies[0]
        actor.x, actor.y, actor.facing = dust.x - 104, dust.y, 1
        yield 0
        yield from self.shot('metal-dust')
        yield from self.tap(pico.SDLK_j)
        yield from self.wait_until(lambda: dust.hp == 2, expected='금속 먼지 검격')
        yield from self.shot('metal-dust-hit')

        fan = next(enemy for enemy in self.level.enemies if isinstance(enemy, CoolingFan)
                   and enemy.room == 'rift')
        actor.x, actor.y = self.author_point(2080, 1236)
        yield from self.wait_until(lambda: fan.state == 'windup', expected='팬 예고')
        yield from self.shot('cooling-fan-windup')
        start = fan.x
        yield from self.wait_until(lambda: fan.state == 'charge' and fan.x < start,
                                   expected='팬의 공중 왕복')
        yield from self.shot('cooling-fan-flight')
        assert actor.hp == actor.MAX_HP

        cap = next(enemy for enemy in self.level.enemies if isinstance(enemy, LeakingCapacitor))
        actor.x, actor.y = cap.x - 102, cap.y
        yield from self.wait_until(lambda: cap.state == 'windup', expected='콘덴서 예고')
        yield .3
        assert actor.hp == actor.MAX_HP
        yield from self.shot('capacitor-windup')
        yield from self.wait_until(lambda: actor.hp == actor.MAX_HP - 1, expected='콘덴서 방전 피해')
        assert any(isinstance(obj, SpriteEffect) and obj.scale == 1.3 for obj in self.level.objects)
        yield from self.tap(pico.SDLK_j)
        yield from self.shot('capacitor-discharge')
        assert cap.state == 'charge'
        yield from self.wait_until(lambda: actor.state == 'attack', expected='피격 후 예약한 공중 검격')
        push_restart()
        yield .05
        assert self.active_room == 'intake' and self.character.hp == self.character.MAX_HP
        assert all(enemy.hp == enemy.MAX_HP for enemy in self.level.enemies)
        print('몬스터 SDL: 검 적중, 팬 예고·비행, 콘덴서 예고·방전 피해, 메뉴 재시작', flush=True)

    def enter_lower_duct(self):
        self.level.finish_power_entry()
        yield from self.walk((1400,1352))
        assert 'MISSING' in self.layout.interaction_hint(self.character)
        for x,y in ((2150,1464),(2020,1576),(2120,1692),(2010,1808),
                    (2130,1916),(2010,2052),(2140,2656)):
            yield from self.walk((x,y))
        self.expect_room('catch')

    def ground_bus(self):
        yield from self.walk((2860,2656),(4370,2726),(4580,2726))
        yield from self.jump((4690,2604))
        yield from self.walk((4810,2604))
        yield from self.jump((4960,2530))
        yield from self.walk((5050,2530))
        yield from self.jump((5200,2656))
        yield from self.walk((5530,2796),(6550,2796))
        yield from self.tap(pico.SDLK_w)
        assert self.layout.power_restored
        yield from self.shot('earth-lug')

    def exercise(self):
        yield from self.enter_lower_duct()
        yield from self.walk((1020,2656))
        yield from self.jump((930,2540))
        yield from self.walk((820,2540))
        yield from self.jump((710,2428))
        yield from self.tap(pico.SDLK_w)
        assert self.layout.induction
        yield from self.shot('auxiliary-winding')
        yield from self.walk((470,2656))
        yield from self.tap(pico.SDLK_w)
        self.expect_room('archive')
        yield from self.tap(pico.SDLK_w)
        self.expect_room('spindle')
        yield from self.ground_bus()
        yield from self.walk((4900,2796))
        yield from self.jump((4820,2726))
        yield from self.walk((3730,2726))
        yield from self.jump((3650,2656))
        yield from self.walk((470,2656))
        yield from self.tap(pico.SDLK_w)
        yield from self.walk((1670,2156),(1880,2156))
        for start,x,y in ((1818,1930,2052),(2030,2140,1916),(2110,2000,1808),
                          (2028,2138,1692),(2110,2010,1576),(2020,2140,1464),(2130,2020,1352)):
            yield from self.move_to(start)
            yield from self.jump((x,y))
        yield from self.walk((1400,1352))
        yield from self.tap(pico.SDLK_w)
        self.expect_room('breaker')
        push_key(pico.SDLK_TAB)
        yield from self.wait_until(lambda: self.map_open, expected='방 윤곽 지도 열림')
        yield from self.shot('discovered-map')
        push_key(pico.SDLK_TAB,pico.SDL_KEYUP)
        yield from self.tap(pico.SDLK_TAB)
        assert not self.map_open
        yield from self.walk((2630,632))
        yield from self.fight_boss()
        yield from self.walk((570,632))
        assert self.layout.reached_output and self.layout.boss_defeated
        yield from self.shot('output')
        push_restart()
        yield .05
        assert not self.layout.induction and not self.layout.power_restored
        print('PASS coil, contact pair, earth, return up fan baffle, boss and output')

    def explore_east(self):
        yield from self.enter_lower_duct()
        yield from self.ground_bus()
        assert not self.layout.induction
        yield from self.walk((6330,2796))
        for x,y in ((6220,2680),(6320,2564),(6220,2448),(6320,2332),(6220,2216)):
            yield from self.jump((x,y))
        yield from self.walk((6150,2216))
        yield from self.jump((6060,2136))
        self.expect_room('kiln')
        yield from self.walk((6080,2136))
        for start,x,y in ((6080,6210,2006),(6180,6070,1900),(6070,6180,1784),
                          (6170,6070,1668),(6060,6180,1552),(6170,6070,1436),
                          (6040,6100,1320),(6090,6200,1210)):
            yield from self.move_to(start)
            yield from self.jump((x,y))
        yield from self.walk((6208,1210))
        yield from self.jump((6340,1086))
        self.expect_room('balcony')
        for x in (7080,7320,7540,7700,7820):
            yield from self.move_to(x)
            yield .65
        self.expect_room('pocket')
        yield from self.walk((6850,2006))
        yield from self.tap(pico.SDLK_w)
        assert self.layout.hatch_released and not self.layout.induction
        yield from self.walk((6520,2006))
        self.expect_room('kiln')
        yield from self.shot('retainer-return')
        print('PASS earth first, fins, descending harness, clamp return')

    def cross_transformer(self):
        self.level.finish_power_entry()
        yield from self.walk((2010,1352))
        yield from self.jump((2140,1236))
        yield from self.walk((2780,1236))
        yield from self.jump((2900,1136))
        yield from self.walk((3040,1136))
        yield from self.jump((3200,1060))
        yield from self.walk((4100,1236))
        self.expect_room('core')
        yield from self.walk((4160,1236))
        yield from self.jump((4270,1120))
        yield from self.walk((4350,1120))
        yield from self.jump((4460,1016))
        yield from self.walk((5400,1016))
        self.expect_room('balcony')
        yield from self.walk((4350,1120),(4140,1236))
        yield from self.move_to(4300)
        yield .45
        yield from self.walk((4700,1506))
        assert 'MISSING' in self.layout.interaction_hint(self.character)
        yield from self.shot('transformer-window')
        for x in (4160,4370,4110,4360,4150):
            yield from self.move_to(x)
            yield .55
        yield from self.walk((3940,2136))
        yield from self.jump((3850,2066))
        yield from self.walk((3730,2136))
        self.expect_room('ring')
        yield from self.move_to(3370)
        yield 1
        self.expect_room('braid')
        print('PASS supply intake, upper winding, middle tap, lower PFC and solder side')

    def check_capacitor(self):
        self.level.finish_power_entry()
        actor = self.character
        actor.x, actor.y = self.author_point(5840, 790)
        self.layout.induction = actor.induction_jump = True
        yield .14
        self.expect_room('balcony')
        yield from self.jump((5750, 674), (5840, 520))
        launch_y = actor.y
        push_key(pico.SDLK_SPACE)
        yield from self.wait_until(lambda: actor.y >= launch_y + 124, expected='피드백 보드 아래 첫 점프')
        push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
        yield 0
        push_key(pico.SDLK_SPACE)
        yield from self.wait_until(lambda: actor.induction_spent, expected='보조 권선 추가 점프')
        yield .05
        target_x, _ = self.author_point(5938, 576, 'porcelain')
        push_key(pico.SDLK_d)
        yield from self.wait_until(lambda: actor.x >= target_x, expected='피드백 보드')
        push_key(pico.SDLK_d, pico.SDL_KEYUP)
        push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
        yield from self.land_at(576)
        self.expect_room('porcelain')
        yield from self.walk((5900,576))
        yield from self.jump((5730,462))
        yield from self.walk((5680,462))
        yield from self.jump((5560,350))
        yield from self.walk((5500,350))
        yield from self.tap(pico.SDLK_w)
        assert self.layout.buffer_cell
        print('PASS feedback slot, two returns, capacitor')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path)
    parser.add_argument('--visible', action='store_true', help='실제 창을 열고 실시간으로 실행')
    scenario = parser.add_mutually_exclusive_group()
    scenario.add_argument('--encounters-only', action='store_true', help='일반 몬스터 전투만 검사')
    scenario.add_argument('--boss-only', action='store_true', help='보스부터 출력까지 검사')
    scenario.add_argument('--ground-first', action='store_true', help='접지부터 진행해 동쪽 해치를 반대쪽에서 연다')
    scenario.add_argument('--capacitor', action='store_true', help='추가 점프로 피드백 기판의 선택 보상을 얻는다')
    scenario.add_argument('--transformer', action='store_true', help='팬에서 변압기 창의 상·중·하부를 거쳐 기판 아래로 내려간다')
    scenario.add_argument('--intake-only', action='store_true', help='흡기 팬·고체 턱 양방향 착지·출구 왕복만 검사')
    scenario.add_argument('--layout-only', action='store_true', help='변경된 발판의 실제 입력 점프·착지만 검사')
    args = parser.parse_args()
    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=True)
    scene = PowerSupplySmoke(args.output_dir, encounters_only=args.encounters_only, boss_only=args.boss_only,
                             ground_first=args.ground_first, capacitor=args.capacitor, transformer=args.transformer,
                             intake_only=args.intake_only, layout_only=args.layout_only)
    engine = Engine(*DEFAULT_SIZE)
    if args.visible:
        engine.run(scene)
    else:
        os.environ.update(SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SDL_RENDER_DRIVER='software')
        # 프레임 시작과 대기 직전에 읽는 두 시각으로 60Hz 간격을 재현한다.
        with (patch('engine.loop.perf_counter', count(0, 1 / 120).__next__),
              patch('engine.loop.sleep', lambda _: None)):
            engine.run(scene)
    assert scene.passed


if __name__ == '__main__':
    main()
