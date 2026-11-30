"""실제 SDL 창과 키·마우스 이벤트로 PSU 기믹의 동작을 검사한다."""

import argparse
from ctypes import byref
import json
from pathlib import Path
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pico2d.pico2d as pico

from engine import Engine
from game.character import BODY_HEIGHT, SPEED
from game.level_gimmicks import COVER_BOUNDS, COVER_KEY, WIND_BOUNDS, WIND_SPEED
from game.region_scene import RegionScene
from game.scene import CharacterScene
from game_framework.collision import overlaps
from tests.smoke.character_smoke import push_key, push_restart
from tests.smoke.layered_environment_smoke import read_frame


def release(key):
    push_key(key, pico.SDL_KEYUP)


def tap(key):
    push_key(key)
    release(key)


class GimmickSmoke:
    def enter(self, engine):
        super().enter(engine)
        self.driver = pico.SDL_GetCurrentVideoDriver().decode()
        assert self.driver not in ('dummy', 'offscreen'), self.driver
        assert pico.SDL_GetWindowFlags(pico.window) & pico.SDL_WINDOW_SHOWN
        self.started = monotonic()
        self.elapsed = 0.
        self.results, self.captures = [], []
        self.passed = False
        self.steps = self.exercise()

    @property
    def layout(self):
        return self.level.layout

    def update(self, dt):
        assert monotonic() - self.started < 90, self.area
        super().update(dt)
        self.elapsed += dt
        self.dt = dt

    def draw(self):
        super().draw()
        try:
            next(self.steps)
        except StopIteration:
            self.passed = True
            self.engine.stop()

    def exit(self):
        width = self.engine.window_size[0]
        summary = dict(area=self.area, driver=self.driver, window=self.engine.window_size,
                       output=self.engine.output_size, world_buffer=self._pixel_size,
                       passed=self.passed, results=self.results, captures=self.captures)
        (self.output / f'{self.area}-{width}.json').write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        super().exit()

    def capture(self, stage, *, observation_only=False):
        width, height = self.engine.output_size
        assert self._pixel_size == (round(width * 360 / height), 360), self._pixel_size
        path = self.output / f'{self.area}-{stage}-{width}.png'
        read_frame(self.engine.output_size, path)
        self.captures.append(dict(file=path.name, stage=stage, time=round(self.elapsed, 3),
                                  position=self.character.collision_position, camera=self.camera_center,
                                  hp=self.character.hp, observation_only=observation_only))

    def wait(self, condition, label, timeout=5):
        deadline = self.elapsed + timeout
        while not condition():
            assert self.elapsed < deadline, (self.area, label, self.elapsed, self.character.collision_position)
            yield

    def place(self, x, y, *, room=None):
        # 검증 시작 좌표만 준비한다. 기믹 타이머와 개폐 상태는 게임 루프에서 갱신한다.
        self.level.mode.clear_input()
        if room is not None:
            self.level.enter_room(room)
        actor = self.character
        actor.view_bounds = self.transform.bounds
        actor.arrive_at_charge((x, y + BODY_HEIGHT / 2))
        self.active_room = None
        self._follow_camera(0, x)
        actor.view_bounds = self.transform.bounds
        assert actor.grounded and actor.can_place_center(actor.center), (self.area, actor.collision_position)

    def click(self, position):
        assert self.engine.window_size == self.engine.output_size
        mouse_x, mouse_y = self.transform.point(*position)
        event = pico.SDL_Event()
        event.type = pico.SDL_MOUSEBUTTONDOWN
        event.button.button = pico.SDL_BUTTON_LEFT
        event.button.x, event.button.y = round(mouse_x), round(mouse_y)
        assert pico.SDL_PushEvent(byref(event)) == 1


class ContactSmoke(GimmickSmoke, CharacterScene):
    area = 'sump'

    def __init__(self, output):
        super().__init__(power_supply=True)
        self.output = output

    def exercise(self):
        self.level.finish_power_entry()
        actor, layout = self.character, self.layout
        self.place(1720, -1400)
        assert self.active_room == 'sump'
        yield
        self.capture('installed', observation_only=True)
        enemies = [type(enemy).__name__ for enemy in self.level.enemies
                   if layout.room_at(enemy.collision_position) == 'sump']
        assert enemies
        self.place(1690, -1400)
        yield from self.wait(lambda: layout.contact_phase == 'active', '설치 화면 방전 상태')
        assert actor.hp == actor.MAX_HP
        self.capture('installed-active', observation_only=True)
        # 적·기믹의 피해를 분리한다. 위 설치 화면은 원래 적 배치를 포함한다.
        for enemy in self.level.enemies:
            enemy.destroy()
        yield from self.wait(lambda: layout.contact_phase == 'idle', '피해 검사 시작 주기')
        hp = actor.hp
        assert layout.contact_phase == 'idle' and self.level.residual_charge is None
        yield from self.wait(lambda: layout.contact_phase == 'warning', '방전 예고')
        self.capture('warning')
        push_key(pico.SDLK_d)
        yield from self.wait(lambda: actor.x >= 1780, '예고 중 접점 진입')
        release(pico.SDLK_d)
        assert layout.contact_phase == 'warning' and actor.hp == hp
        assert any(overlaps(actor.hurt_box, area) for area in layout.contact_damage_regions)
        assert self.level.residual_charge is None
        yield from self.wait(lambda: actor.hp < hp, '실제 방전 피해')
        assert layout.contact_phase == 'active' and actor.hp == hp - 1 and actor.state == 'hurt'
        assert self.level.residual_charge is None
        self.capture('active')
        push_key(pico.SDLK_d)
        yield from self.wait(lambda: actor.state != 'hurt', '피격 경직 종료')
        yield from self.wait(lambda: actor.x >= 1780, '밀려난 위치에서 전하 도달 거리로 복귀')
        release(pico.SDLK_d)
        yield from self.wait(lambda: layout.contact_phase == 'recovery', '방전 휴지')
        charge = self.level.residual_charge
        assert charge and charge.position == layout.residual_position
        yield from self.wait(lambda: charge.active, '휴지 전하 활성화')
        yield from self.wait(lambda: charge.value >= .8, '기존 이동 전하 가시화')
        self.capture('recovery')
        self.click(charge.position)
        yield from self.wait(lambda: charge.spent, '마우스로 안전 발판 전하 사용')
        assert actor.center == charge.position and actor.grounded
        assert self.level.mode.teleport_link.end == charge.position
        self.capture('charge-used')
        yield from self.wait(lambda: layout.contact_phase == 'idle', '다음 주기 진입')
        assert actor.hp == hp - 1 and self.level.residual_charge is None
        assert charge not in self.level.charges
        self.results.append(dict(check='예고 무피해·방전 1피해·휴지 전하 사용', hp=[hp, actor.hp],
                                 destination=charge.position, installed_enemies=enemies,
                                 isolated_run_enemies_removed=True))

        shutters = set(layout.closed_shutters)
        relay_x, relay_y = layout.stations['relay'][1]
        self.place(relay_x, relay_y - BODY_HEIGHT / 2)
        assert not layout.power_restored and layout.interaction_hint(actor)
        tap(pico.SDLK_w)
        yield from self.wait(lambda: layout.power_restored, '접지 복구 키')
        assert set(layout.closed_shutters) < shutters and layout.boss_gate in layout.closed_shutters
        self.place(1820, -1400)
        until = self.elapsed + 4.25
        while self.elapsed < until:
            assert layout.contact_phase == 'grounded' and self.level.residual_charge is None
            assert actor.hp == hp - 1
            yield
        self.results.append(dict(check='접지 복구 뒤 한 주기 동안 접점 피해·전하 없음',
                                 boss_shutter_kept=True))


class RegionGimmickSmoke(GimmickSmoke, RegionScene):
    def __init__(self, area, output):
        super().__init__('cooling' if area == 'C04' else 'storage')
        self.area = area
        self.output = output

    def exercise(self):
        if self.area == 'C04':
            yield from self.wind()
        else:
            yield from self.cover()

    def wind(self):
        actor, layout = self.character, self.layout
        left, floor, right, _ = WIND_BOUNDS
        hp, falls = actor.hp, self.level.pits.recovery_serial
        assert 'C04-wide' not in {pit['id'] for pit in self.level.pits.rooms['C04']}
        for direction, x, target, key, side in ((1, 360, 770, pico.SDLK_d, 'left'),
                                                 (-1, 770, 360, pico.SDLK_a, 'right')):
            self.place(x, floor, room='C04')
            assert not self.level.enemies
            yield from self.wait(lambda: layout.wind_phase == 'warning', '횡풍 예고')
            if direction == 1:
                self.capture('warning-left')
            yield from self.wait(lambda: layout.wind_phase == 'active', '횡풍 시작')
            until = self.elapsed + .15
            while self.elapsed < until:
                assert actor.x == x and actor.grounded and actor.hp == hp
                yield
            if direction == -1:
                self.capture('active-right')
            push_key(key)
            speeds = []
            captured = False
            deadline = self.elapsed + 4
            while direction * (target - actor.x) > 0:
                last_x, phase = actor.x, layout.wind_phase
                yield
                assert self.elapsed < deadline and actor.grounded and actor.hp == hp
                assert self.level.pits.recovery_serial == falls
                assert direction * (actor.x - last_x) > 0
                if (phase == layout.wind_phase == 'active' and left + 26 < min(last_x, actor.x)
                        and max(last_x, actor.x) < right - 26):
                    speed = (actor.x - last_x) / self.dt
                    assert abs(speed - (direction * SPEED + WIND_SPEED)) < 1, speed
                    speeds.append(speed)
                    if direction == 1 and not captured:
                        self.capture('active-crossing')
                        captured = True
            release(key)
            assert speeds, side
            self.results.append(dict(check='횡풍 가장자리 정지 및 보행 통과', from_side=side,
                                     active_speed=round(sum(speeds) / len(speeds), 1),
                                     samples=len(speeds), hp=actor.hp, position=actor.collision_position))
            yield

    def cover(self):
        layout = self.layout
        for side, x, direction, key in (('left', 967, 1, pico.SDLK_d),
                                        ('right', 1182, -1, pico.SDLK_a)):
            actor = self.character
            self.place(x, COVER_BOUNDS[3], room='S04')
            assert not self.level.enemies
            assert COVER_KEY not in layout.opened and COVER_BOUNDS not in layout.physical_terrain
            hp, falls = actor.hp, self.level.pits.recovery_serial
            push_key(key)
            yield from self.wait(lambda: actor.facing == direction, '고정쇠 방향 맞추기')
            release(key)
            yield
            self.capture(f'closed-{side}')
            tap(pico.SDLK_j)
            yield from self.wait(lambda: COVER_KEY in layout.opened, '검격으로 고정쇠 절단')
            assert layout.cover_fraction < 1 and COVER_BOUNDS not in layout.physical_terrain
            if direction == 1:
                yield from self.wait(lambda: layout.cover_fraction >= .35, '덮개 낙하 중간')
                assert layout.cover_fraction < 1
                self.capture('falling')
            yield from self.wait(lambda: layout.cover_fraction == 1, '덮개 착지')
            assert COVER_BOUNDS in layout.physical_terrain
            edge = COVER_BOUNDS[2] if direction == 1 else COVER_BOUNDS[0]
            push_key(key)
            yield from self.wait(lambda: abs(actor.x - 1100) < 24, '덮개 위 보행')
            assert actor.grounded and actor.y == COVER_BOUNDS[3]
            if direction == 1:
                self.capture('bridge')
            yield from self.wait(lambda: direction * (actor.x - edge) > 25, '반대편 보행 도착')
            assert actor.grounded and actor.hp == hp and self.level.pits.recovery_serial == falls
            self.results.append(dict(check='고정쇠 공격 및 다리 통과', from_side=side,
                                     position=actor.collision_position, hp=actor.hp))

            if direction == 1:
                yield from self.wait(lambda: layout.room_id == 'S05', 'D로 S05 진입')
                release(key)
                yield
                push_key(pico.SDLK_a)
                yield from self.wait(lambda: layout.room_id == 'S04', 'A로 S04 복귀')
                release(pico.SDLK_a)
                assert COVER_KEY in layout.opened and layout.cover_fraction == 1
                assert COVER_BOUNDS in layout.physical_terrain
                self.results.append(dict(check='SDL 보행 S04→S05→S04 열린 다리 보존'))
                yield

            push_restart()
            yield from self.wait(lambda: self.character is not actor, 'Esc 재시작')
            assert layout.room_id == 'S01' and COVER_KEY not in layout.opened
            self.results.append(dict(check='Esc 재시작 뒤 덮개 초기화', from_side=side))

        self.place(967, COVER_BOUNDS[3], room='S04')
        assert layout.cover_fraction == 0 and COVER_BOUNDS not in layout.physical_terrain


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--width', type=int, choices=(1024, 1280), default=1280)
    parser.add_argument('--area', choices=('sump', 'C04', 'S04'), nargs='+', default=('sump', 'C04', 'S04'))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for area in args.area:
        scene = ContactSmoke(args.output) if area == 'sump' else RegionGimmickSmoke(area, args.output)
        Engine(args.width, 720).run(scene)
        assert scene.passed, area
        print('PASS', area, args.width, scene.driver, len(scene.results), flush=True)
