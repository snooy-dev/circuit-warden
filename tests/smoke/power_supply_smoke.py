"""실제 SDL 입력으로 전원 구역의 분기·복구·보스 공간·출력 동선을 검사한다."""

import argparse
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
from game.scene import DEFAULT_SIZE, CharacterScene
from tests.smoke.character_smoke import CharacterSmoke, push_key


class PowerSupplySmoke(CharacterScene):
    capture = CharacterSmoke.capture

    def __init__(self, output_dir, *, encounters_only=False, boss_only=False, ground_first=False, capacitor=False):
        super().__init__(power_supply=True)
        self.output_dir = output_dir
        self.elapsed = self.next_step = 0
        self.rooms = []
        self.screenshot = None
        self.passed = False
        self.encounters_only = encounters_only
        self.boss_only = boss_only
        self.ground_first = ground_first
        self.capacitor = capacitor

    def enter(self, engine):
        super().enter(engine)
        if self.capacitor:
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
        return (self.character.x + self.layout.half_width,
                self.layout.half_height - self.character.y)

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
        direction = 1 if x >= self.feet[0] else -1
        key = pico.SDLK_d if direction > 0 else pico.SDLK_a
        if jump:
            yield from self.wait_until(lambda: self.character.grounded, expected='점프 전 착지')
            push_key(pico.SDLK_SPACE)
        distance = abs(self.feet[0] - x)
        if distance > .05:
            push_key(key)
        if jump:
            yield from self.wait_until(lambda: not self.character.grounded, expected='이륙')
        if distance > .05:
            deadline = self.elapsed + distance / SPEED + 8
            next_hit = 0
            while direction * (self.feet[0] - x) < -.05:
                assert self.elapsed < deadline and self.character.hp, (x, self.feet, self.active_room)
                if not jump and self.elapsed >= next_hit and any(
                        enemy.hp and abs(enemy.x-self.character.x) < 150
                        and abs(enemy.y-self.character.y) < 90 for enemy in self.level.enemies):
                    push_key(pico.SDLK_j)
                    push_key(pico.SDLK_j, pico.SDL_KEYUP)
                    next_hit = self.elapsed + .36
                yield 0
            push_key(key, pico.SDL_KEYUP)
        if jump:
            yield from self.wait_until(lambda: self.character.grounded, expected='점프 후 착지')
            push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
        yield 0

    def land_at(self, y):
        yield from self.wait_until(lambda: self.character.grounded, expected=('착지', y))
        assert isclose(self.feet[1], y, abs_tol=.01), (y, self.feet, self.active_room, tuple(self.rooms))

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

    def fight_boss(self):
        boss, actor = self.level.boss, self.character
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
            move = toward if abs(gap) > 122 else -toward if abs(gap) < 99 else 0
            danger = boss.state in ('jump_windup', 'leap', 'slam') and abs(actor.x - boss.landing) < 180
            if danger:
                can_go_right = boss.landing + 180 < self.layout.rooms['load-test-chamber'][2] - 24
                move = 1 if actor.x > boss.landing and can_go_right else -1
            if direction != move:
                if direction:
                    push_key(pico.SDLK_d if direction > 0 else pico.SDLK_a, pico.SDL_KEYUP)
                if move:
                    push_key(pico.SDLK_d if move > 0 else pico.SDLK_a)
                direction = move
            bolt_close = (boss.bolt is not None
                          and 0 <= (actor.x - boss.bolt[0]) * boss.facing < 150)
            lash_close = (boss.state == 'lash_windup' and boss.state_remaining < .25
                          and toward != boss.facing and abs(gap) < 185)
            if jump_started is not None and actor.grounded and self.elapsed - jump_started > .2:
                push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
                jump_started = None
            elif jump_started is None and actor.grounded and (bolt_close or lash_close):
                push_key(pico.SDLK_SPACE)
                jump_started = self.elapsed
            elif (boss.state == 'recover' and boss.state_remaining > .24 and 92 < abs(gap) < 143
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
        self.character.x, self.character.y = self.layout._point(2440, 632)
        yield 0
        yield from self.fight_boss()
        yield from self.walk((360, 632))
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
        actor.x, actor.y = self.layout._point(1880, 1240)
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
        yield from self.tap(pico.SDLK_r)
        assert self.active_room == 'intake' and self.character.hp == self.character.MAX_HP
        assert all(enemy.hp == enemy.MAX_HP for enemy in self.level.enemies)
        print('몬스터 SDL: 검 적중, 팬 예고·비행, 콘덴서 예고·방전 피해, R 초기화', flush=True)

    def enter_lower_duct(self):
        self.level.finish_power_entry()
        yield from self.walk((884,1352))
        assert 'MISSING' in self.layout.interaction_hint(self.character)
        yield from self.shot('unpowered-contact')
        yield from self.walk((1540,1352))
        yield from self.move_to(1770)
        yield .8
        yield from self.move_to(1470)
        yield 1

    def exercise(self):
        actor = self.character
        yield from self.enter_lower_duct()
        yield from self.walk((1150,2072))
        self.expect_room('archive')
        yield from self.move_to(850)
        yield .9
        yield from self.move_to(590)
        yield 1.1
        yield from self.walk((475,2582))
        yield from self.walk((552,2582))
        yield from self.tap(pico.SDLK_w)
        assert self.layout.induction and actor.induction_jump
        yield from self.shot('winding-core')
        yield from self.move_to(220)
        yield .9
        yield from self.move_to(62)
        yield .8
        yield from self.walk((220,2792))
        yield from self.tap(pico.SDLK_w)
        self.expect_room('archive')
        assert self.feet==(270,1960)
        yield from self.tap(pico.SDLK_w)
        self.expect_room('spindle')
        yield from self.walk((1860,2792),(2780,2792),(3940,2792))
        yield from self.ground_bus()
        yield from self.walk((220,2792))
        yield from self.tap(pico.SDLK_w)
        yield from self.walk((656,2072))
        push_key(pico.SDLK_d)
        push_key(pico.SDLK_SPACE)
        yield .40
        push_key(pico.SDLK_SPACE,pico.SDL_KEYUP)
        yield 0
        push_key(pico.SDLK_SPACE)
        yield .13
        assert actor.induction_spent
        push_key(pico.SDLK_LSHIFT)
        yield .49
        push_key(pico.SDLK_LSHIFT,pico.SDL_KEYUP)
        push_key(pico.SDLK_SPACE,pico.SDL_KEYUP)
        yield from self.wait_until(lambda:self.feet[0]>=1030,expected='절연 단층 횡단')
        push_key(pico.SDLK_d,pico.SDL_KEYUP)
        yield from self.land_at(2072)
        yield from self.walk((1440,2072),(1690,2072))
        yield from self.jump((1744,1948))
        yield from self.walk((1925,1948))
        yield from self.jump((1990,1830))
        yield from self.walk((1970,1830))
        yield from self.jump((1900,1712))
        yield from self.walk((1760,1712))
        yield from self.jump((1690,1594))
        yield from self.walk((1700,1594))
        yield from self.jump((1770,1476))
        yield from self.walk((1932,1476))
        yield from self.jump((2010,1360))
        yield from self.move_to(1880,jump=True)
        yield from self.land_at(1240)
        yield from self.walk((1570,1352),(884,1352))
        yield from self.tap(pico.SDLK_w)
        self.expect_room('breaker')
        push_key(pico.SDLK_TAB)
        yield from self.shot('explored-map')
        push_key(pico.SDLK_TAB,pico.SDL_KEYUP)
        yield from self.walk((2480,632))
        yield from self.fight_boss()
        yield from self.walk((360,632))
        assert self.layout.reached_output and self.layout.boss_defeated
        yield from self.shot('output')
        yield from self.tap(pico.SDLK_r)
        assert not self.layout.induction and not self.layout.power_restored and not self.layout.reached_output
        print('PASS: cold contact, core, reciprocal winding, grounding, rift ascent, roof, boss, output, reset',flush=True)


    def ground_bus(self):
        yield from self.walk((3996,2792))
        yield from self.jump((4080,2670))
        yield from self.walk((4198,2670))
        yield from self.jump((4336,2584))
        yield from self.walk((4480,2584))
        yield from self.jump((4626,2674))
        yield from self.walk((4890,2792))
        yield from self.walk((6078,2792))
        yield from self.tap(pico.SDLK_w)
        assert self.layout.power_restored
        yield from self.shot('earth-lug')

    def ascend(self, center, floor):
        # 좌우에 번갈아 체결한 지지대를 밟아 윗기판의 슬롯으로 나온다.
        yield from self.walk((center + 55, floor))
        for step in range(1, 6):
            x = center - 62 if step % 2 else center + 92
            yield from self.jump((x, floor - 120*step))
        yield from self.jump((center - 177, floor-720))

    def explore_east(self):
        yield from self.enter_lower_duct()
        yield from self.move_to(2000)
        yield 1.2
        yield from self.walk((2780,2792), (3940,2792))
        yield from self.ground_bus()
        assert not self.layout.induction
        yield from self.ascend(5540,2792)
        self.expect_room('kiln')
        yield from self.clear_slot(5540)
        yield from self.walk((5820,2072))
        yield from self.ascend(6032,2072)
        self.expect_room('balcony')
        yield from self.clear_slot(6032)
        yield from self.move_to(7270)
        yield 1.4
        yield from self.walk((6522,2072))
        self.expect_room('pocket')
        yield from self.tap(pico.SDLK_w)
        assert self.layout.hatch_released and not self.layout.induction
        yield from self.walk((6280,2072))
        self.expect_room('kiln')
        yield from self.shot('cable-retainer-return')
        print('PASS: earth first, two PCB slots, harness drop, release from far side, return', flush=True)

    def clear_slot(self, center):
        yield from self.move_to(center - 143)
        push_key(pico.SDLK_d)
        push_key(pico.SDLK_SPACE)
        yield .32
        push_key(pico.SDLK_LSHIFT)
        yield .5
        push_key(pico.SDLK_LSHIFT, pico.SDL_KEYUP)
        push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
        yield from self.wait_until(lambda: self.feet[0] >= center + 160, expected='기판 슬롯 횡단')
        push_key(pico.SDLK_d, pico.SDL_KEYUP)
        yield 0

    def check_capacitor(self):
        # 독립 시나리오는 권선을 얻은 뒤 2차측 필터의 마지막 지지대에서 시작한다.
        self.level.finish_power_entry()
        actor = self.character
        actor.x, actor.y = self.layout._point(5574, 872)
        self.layout.induction = actor.induction_jump = True
        yield .12
        yield from self.land_at(872)
        push_key(pico.SDLK_SPACE)
        yield .33
        push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
        yield 0
        push_key(pico.SDLK_SPACE)
        push_key(pico.SDLK_d)
        yield from self.wait_until(lambda: self.feet[0] >= 5624, expected='피드백 기판 우측 단면')
        push_key(pico.SDLK_d, pico.SDL_KEYUP)
        push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
        yield from self.land_at(632)
        self.expect_room('porcelain')
        yield from self.jump((5546,516))
        yield from self.jump((5650,408))
        yield from self.walk((5784,408))
        yield from self.jump((5902,304))
        yield from self.walk((5960,304))
        yield from self.tap(pico.SDLK_w)
        assert self.layout.buffer_cell
        yield from self.shot('feedback-capacitor')
        print('PASS: additional jump through isolation slot, three ledges, optional filter capacitor', flush=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path)
    parser.add_argument('--visible', action='store_true', help='실제 창을 열고 실시간으로 실행')
    scenario = parser.add_mutually_exclusive_group()
    scenario.add_argument('--encounters-only', action='store_true', help='일반 몬스터 전투만 검사')
    scenario.add_argument('--boss-only', action='store_true', help='보스부터 출력까지 검사')
    scenario.add_argument('--ground-first', action='store_true', help='접지부터 진행해 동쪽 해치를 반대쪽에서 연다')
    scenario.add_argument('--capacitor', action='store_true', help='추가 점프로 피드백 기판의 선택 보상을 얻는다')
    args = parser.parse_args()
    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=True)
    scene = PowerSupplySmoke(args.output_dir, encounters_only=args.encounters_only, boss_only=args.boss_only,
                             ground_first=args.ground_first, capacitor=args.capacitor)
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
