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
from game.character import BODY_HEIGHT
from game.level_gimmicks import CONTACT_CYCLE, PIN_BOUNDS
from game.region_scene import RegionScene
from game.scene import CharacterScene
from game_framework.collision import overlaps
from tests.smoke.character_smoke import push_key, push_restart
from tests.smoke.layered_environment_smoke import read_frame


AREAS = ('sump', 'C03', 'S02', 'S06', 'S04', 'S07', 'S08', 'C07', 'C04')
LEFT, RIGHT, JUMP = pico.SDLK_a, pico.SDLK_d, pico.SDLK_SPACE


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
        self.focus_losses = []
        self.results, self.captures = [], []
        self.passed = False
        self.steps = self.exercise()

    @property
    def layout(self):
        return self.level.layout

    def handle_event(self, event):
        if event.type == pico.SDL_WINDOWEVENT and event.event == pico.SDL_WINDOWEVENT_FOCUS_LOST:
            self.focus_losses.append(round(self.elapsed, 3))
        super().handle_event(event)

    def update(self, dt):
        assert monotonic() - self.started < 90, self.area
        super().update(dt)
        self.elapsed += dt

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
                       passed=self.passed, results=self.results, captures=self.captures,
                       focus_losses=self.focus_losses)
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

    def wait(self, condition, label, timeout=5, *, held=None):
        deadline = self.elapsed + timeout
        observed_losses = len(self.focus_losses)
        while not condition():
            assert self.elapsed < deadline, (self.area, label, self.elapsed, self.character.collision_position)
            if held is not None and len(self.focus_losses) > observed_losses:
                push_key(held)
                observed_losses = len(self.focus_losses)
            yield

    def walk(self, key, condition, label, timeout=5):
        push_key(key)
        yield from self.wait(condition, label, timeout, held=key)
        release(key)
        yield

    def go(self, x, *, combat=False):
        actor = self.character
        direction = 1 if x >= actor.x else -1
        key = RIGHT if direction > 0 else LEFT
        deadline = self.elapsed + abs(x - actor.x) / 130 + 5
        next_attack = self.elapsed
        observed_losses = len(self.focus_losses)
        push_key(key)
        while direction * (x - actor.x) > 0:
            assert actor.hp and self.elapsed < deadline, (self.area, x, actor.collision_position)
            if len(self.focus_losses) > observed_losses:
                # 포커스 이탈이 지운 이동 입력을 새 SDL 키로 다시 전달한다.
                push_key(key)
                observed_losses = len(self.focus_losses)
            if combat and self.elapsed >= next_attack and any(
                enemy.level is self.level and enemy.hp and 0 < direction * (enemy.x - actor.x) < 135
                and abs(enemy.y - actor.y) < 90 for enemy in self.level.enemies
            ):
                tap(pico.SDLK_j)
                next_attack = self.elapsed + .42
            yield
        release(key)
        yield

    def land(self, y):
        yield from self.wait(lambda: self.character.grounded, f'높이 {y}에 착지')
        assert abs(self.character.y - y) < .01, (self.area, y, self.character.collision_position)

    def cross(self, key, room):
        yield from self.walk(key, lambda: self.active_room == room, f'{room} 출구 통과')

    def jump(self, key=None, stop_x=None, *, stage=None):
        actor = self.character
        assert actor.grounded
        origin_y = actor.y
        if key is not None:
            push_key(key)
        push_key(JUMP)
        yield from self.wait(lambda: actor.y > origin_y + 2, '점프 이륙')
        path = []
        while not actor.grounded:
            path.append(actor.collision_position)
            if stage and actor.velocity_y <= 0:
                self.capture(stage)
                stage = None
            if key is not None and stop_x is not None:
                reached = actor.x >= stop_x if key == RIGHT else actor.x <= stop_x
                if reached:
                    release(key)
                    key = None
            assert len(path) < 180, (self.area, '점프 착지', actor.collision_position)
            yield
        if key is not None:
            release(key)
        release(JUMP)
        yield
        return path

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

    def record(self, check, *, observation_only=False, **evidence):
        self.results.append(dict(check=check, position=self.character.collision_position,
                                 hp=self.character.hp, observation_only=observation_only, **evidence))

    def isolate_enemies(self):
        for enemy in self.level.enemies:
            enemy.destroy()

    def restart(self):
        actor = self.character
        push_restart()
        yield from self.wait(lambda: self.character is not actor, 'Esc 메뉴 재시작')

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
        left, bottom, right, _ = layout.contact_bounds
        platform_left, _, platform_right, platform_y = next(
            (l, b, r, t) for l, b, r, t in layout.raw_terrain
            if left < l < r < right and t - bottom == 180)
        middle = (platform_left + platform_right) / 2
        bank = -1260
        assert right - left == 320 and platform_right - platform_left == 44
        assert platform_y == bank + 40
        self.place(right + 28, bank)
        assert self.active_room == 'sump'
        enemies = [type(enemy).__name__ for enemy in self.level.enemies
                   if layout.room_at(enemy.collision_position) == 'sump']
        assert enemies
        yield from self.wait(lambda: layout.contact_phase == 'active', '실장대 사이 긴 방전')
        self.capture('installed', observation_only=True)
        self.record('양쪽 실장 공간·긴 방전 홈·중앙 짧은 발판 설치 화면',
                    observation_only=True, installed_enemies=enemies, gap=right - left,
                    platform=(platform_left, platform_y, platform_right))
        self.isolate_enemies()

        self.place(940, -1330)
        assert self.active_room == 'braid'
        hp = actor.hp
        yield from self.go(1363)
        assert self.active_room == 'sump'
        yield from self.jump(RIGHT, 1510)
        yield from self.land(bank)
        yield from self.go(left - 24)
        yield from self.wait(lambda: layout.contact_phase == 'active', '왼안에서 위험 확인')
        yield from self.jump(RIGHT, middle)
        yield from self.land(platform_y)
        assert platform_left < actor.x < platform_right and actor.hp == hp
        yield from self.go(middle)
        central_landing = actor.collision_position
        yield from self.wait(lambda: layout.contact_phase == 'active', '중앙 발판 아래 방전 확인')
        self.capture('center-platform')
        yield from self.jump(RIGHT, right + 28)
        yield from self.land(bank)
        assert actor.x >= right + 24 and actor.hp == hp
        self.capture('right-bank')
        yield from self.cross(RIGHT, 'earth')
        self.record('braid에서 중앙 발판에 착지한 뒤 오른 실장대를 거쳐 earth로 통과',
                    route=('braid', 'sump', 'earth'), center_landing=central_landing)

        yield from self.go(2190)
        yield from self.land(-1400)
        yield from self.jump(LEFT, 2045)
        yield from self.land(bank)
        yield from self.go(right + 24)
        yield from self.jump(LEFT, middle)
        yield from self.land(platform_y)
        assert platform_left < actor.x < platform_right
        yield from self.go(middle)
        yield from self.jump(LEFT, left - 28)
        yield from self.land(bank)
        assert actor.x <= left - 24 and actor.hp == hp
        yield from self.cross(LEFT, 'braid')
        self.record('earth에서 중앙 발판과 왼 실장대를 거쳐 braid로 무피해 귀환',
                    route=('earth', 'sump', 'braid'))

        self.place(middle, platform_y)
        yield from self.wait(lambda: layout.contact_phase == 'warning'
                             and layout.contact_elapsed % CONTACT_CYCLE[-1] <= CONTACT_CYCLE[0] + .12,
                             '새 경보에서 짧은 발판 이탈')
        yield from self.go(right - 62)
        yield from self.wait(lambda: actor.y < bank - 32, '방전 홈으로 낙하')
        assert not actor.grounded and actor.hp == hp and platform_right < actor.x < right
        self.capture('trench-fall')
        yield from self.wait(lambda: actor.hp == hp - 1, '홈 바닥 방전 1피해')
        assert layout.contact_phase == 'active' and actor.y < bank
        assert any(overlaps(actor.hurt_box, area) for area in layout.contact_damage_regions)
        self.capture('trench-hit')
        self.record('중앙 발판에서 떨어져 넓은 홈의 방전에 1피해')

        yield from self.wait(lambda: layout.contact_phase == 'recovery', '잔류 전하 생성')
        yield from self.land(bottom)
        charge = self.level.residual_charge
        assert charge and charge.position == layout.residual_position and charge.active
        yield from self.wait(lambda: charge.value >= .8, '홈에서 잔류 전하 표시')
        self.capture('trench-recovery')
        yield from self.jump(RIGHT, right + 28)
        yield from self.land(bank)
        assert actor.x >= right + 24 and actor.hp == hp - 1
        self.record('실패 뒤 홈에서 기본 점프로 오른 안전면 회수')
        assert charge.active and not charge.spent
        self.click(charge.position)
        yield from self.wait(lambda: charge.spent, '휴지기 잔류 전하 클릭')
        assert actor.center == charge.position and actor.grounded
        self.record('오른 실장대의 휴지기 잔류 전하 소비')
        yield from self.wait(lambda: self.level.mode.teleport_link is None, '전하 이동 종료')

        shutters = set(layout.closed_shutters)
        relay_x, relay_y = layout.stations['relay'][1]
        self.place(relay_x, relay_y - BODY_HEIGHT / 2)
        tap(pico.SDLK_w)
        yield from self.wait(lambda: layout.power_restored, '접지 복구')
        assert layout.contact_phase == 'grounded' and self.level.residual_charge is None
        assert set(layout.closed_shutters) < shutters and layout.boss_gate in layout.closed_shutters
        yield from self.restart()
        assert layout.contact_phase == 'idle' and not layout.power_restored
        self.record('접지 복구·보스 셔터 보존·재시작 초기화')


class RegionGimmickSmoke(GimmickSmoke, RegionScene):
    def __init__(self, area, output):
        super().__init__('storage' if area.startswith('S') else 'cooling')
        self.area = area
        self.output = output

    def installed(self):
        enemies = [type(enemy).__name__ for enemy in self.level.enemies if enemy.level is self.level]
        self.capture('installed', observation_only=True)
        self.record('정상 적과 현재 잠금 상태의 설치 화면', observation_only=True,
                    installed_enemies=enemies, shutters=self.layout.closed_shutters)

    def exercise(self):
        exercise = {'C03': self.ravine, 'S02': self.spring, 'S06': self.fixed_platforms,
                    'S04': self.pins, 'S07': self.floor_pins, 'S08': self.harness_pins,
                    'C07': self.exhaust_link, 'C04': self.restored_gap}
        yield from exercise[self.area]()

    def ravine(self):
        actor = self.character
        self.place(1445, 105, room='C02')
        yield from self.cross(RIGHT, 'C03')
        yield from self.go(312)
        self.installed()
        assert not hasattr(self.layout, 'wind_phase')
        self.isolate_enemies()
        hp = actor.hp
        for launch, x, y, key in ((312, 445, 305, RIGHT), (469, 588, 435, RIGHT),
                                  (658, 770, 575, RIGHT), (755, 590, 715, LEFT)):
            yield from self.go(launch)
            yield from self.jump(key, x)
            yield from self.land(y)
        self.capture('fanless-upper')
        yield from self.cross(LEFT, 'C04')
        yield from self.cross(LEFT, 'C03')
        assert actor.grounded and actor.y == 715 and actor.hp == hp
        self.record('C02에서 횡풍 없는 네 단차로 C04 출구 도달 및 귀환',
                    route=('C02', 'C03', 'C04', 'C03'), heights=(305, 435, 575, 715))

    def spring(self):
        actor, layout = self.character, self.layout
        self.place(866, 105, room='S02')
        yield
        self.installed()
        shelf_y = 360
        attempts = []
        for x, y, key, target in ((590, 205, RIGHT, 1065), (882, 105, RIGHT, 1065),
                                  (997, 85, RIGHT, 1065), (1490, 85, LEFT, 1410)):
            self.place(x, y, room='S02')
            self.isolate_enemies()
            assert not actor.induction_jump and not self.level.skill_charges
            path = yield from self.jump(key, target)
            assert not layout.spring_fraction and actor.y < shelf_y
            assert not any(1040 <= x <= 1450 and y >= shelf_y for x, y in path)
            attempts.append((x, y, round(max(y for _, y in path), 1)))
        self.record('주변 네 출발면 일반 점프의 높은 길 도달 실패',
                    attempts=attempts, induction=False, charge_used=False)

        self.place(1330, 155, room='S01')
        yield from self.cross(RIGHT, 'S02')
        enemies = [type(enemy).__name__ for enemy in self.level.enemies]
        yield from self.go(588, combat=True)
        yield from self.land(205)
        # 정상 콘덴서의 펄스 위로 건너 저층에서 반동을 준비한다.
        push_key(RIGHT)
        push_key(JUMP)
        yield from self.wait(lambda: actor.x >= 675 and actor.y > 325, '콘덴서 위 대시 출발')
        tap(pico.SDLK_LSHIFT)
        yield from self.wait(lambda: actor.state == 'dash', '공중 대시')
        release(RIGHT)
        release(JUMP)
        yield from self.wait(lambda: actor.state != 'dash', '공중 대시 종료')
        yield from self.land(105)
        yield from self.go(997, combat=True)
        yield from self.land(85)
        assert actor.hp and not actor.induction_jump and not self.level.skill_charges
        push_key(JUMP)
        yield from self.wait(lambda: actor.y >= 200, '반동용 제자리 점프')
        yield from self.wait(lambda: actor.velocity_y < 0 and actor.y <= 164, '스프링 위 하강')
        release(JUMP)
        push_key(pico.SDLK_s)
        tap(pico.SDLK_j)
        yield from self.wait(lambda: actor.downstrike_impact and layout.spring_fraction > 0, '판스프링 아래 베기')
        release(pico.SDLK_s)
        self.capture('spring-rebound')
        yield from self.wait(lambda: actor.y >= shelf_y + 4, '상단 높이까지 도약')
        yield from self.go(1069)
        yield from self.land(shelf_y)
        self.capture('spring-landed')

        yield from self.go(1420)
        yield from self.jump(RIGHT, 1577)
        yield from self.land(372)
        yield from self.cross(RIGHT, 'S06')
        assert layout.locked(layout.gate('S05')) and layout.locked(layout.gate('S07'))
        self.record('정상 적과 S01→S02 반동 높은 길→S06, 정비 걸쇠 보존',
                    route=('S01', 'S02', 'S06'), live_enemies=enemies, landing=shelf_y)
        yield from self.cross(LEFT, 'S02')
        yield from self.go(1500)
        yield from self.land(85)
        self.capture('drop-route')
        yield from self.cross(RIGHT, 'S03')
        self.record('S06에서 되돌아와 상부 끊김 아래 평지를 거쳐 S03 출구',
                    route=('S06', 'S02', 'S03'), drop=287)
        yield from self.cross(LEFT, 'S02')
        yield from self.go(1386, combat=True)
        yield from self.land(85)
        charge = self.level.charges[0]
        push_key(JUMP)
        yield from self.wait(lambda: charge.active, '높은 길 환경 전하 활성')
        self.click(charge.position)
        release(JUMP)
        yield from self.wait(lambda: charge.spent, '환경 전하로 높은 길 우회')
        yield from self.land(shelf_y)
        self.record('S03 저층에서 기존 환경 전하를 소모하여 높은 길 우회',
                    route=('S03', 'S02'), destination=charge.position)

    def fixed_platforms(self):
        actor, layout = self.character, self.layout
        self.place(1574, 372, room='S02')
        yield from self.cross(RIGHT, 'S06')
        yield from self.go(413)
        yield from self.land(90)
        self.installed()
        self.isolate_enemies()
        hp = actor.hp
        steady = (835, 310, 1000, 350)
        assert steady in layout.physical_terrain and not hasattr(layout, 'board_fraction')
        for x, y in ((523, 205), (661, 275), (791, 295), (914, 350)):
            yield from self.jump(RIGHT, x)
            yield from self.land(y)
        until = self.elapsed + 1.1
        while self.elapsed < until:
            assert actor.grounded and actor.y == 350 and steady in layout.physical_terrain
            yield
        self.capture('fixed-platform')
        yield from self.jump(RIGHT, 1090)
        yield from self.land(450)
        assert actor.hp == hp
        self.capture('upper-landing')
        self.record('S02에서 고정 발판에 1.1초 서도 지지되어 높은 턱에 도착',
                    route=('S02', 'S06'), stood_y=350)

        yield from self.go(414)
        yield from self.land(90)
        yield from self.jump(LEFT, 281)
        yield from self.land(165)
        yield from self.cross(LEFT, 'S02')
        yield from self.cross(RIGHT, 'S06')
        assert steady in layout.physical_terrain and layout.locked(layout.gate('S07'))
        assert actor.hp == hp
        self.record('고정 발판과 걸쇠를 유지하며 S06→S02→S06 실제 왕복',
                    route=('S06', 'S02', 'S06'))


    def pins(self):
        actor, layout = self.character, self.layout
        assert {pit['id'] for pit in self.level.pits.rooms['S04']} == {'S04-short'}
        self.place(1375, 192, room='S03')
        yield from self.cross(RIGHT, 'S04')
        hp = actor.hp
        yield from self.go(403)
        yield from self.jump(RIGHT, 566)
        yield from self.land(172)
        yield from self.go(681)
        yield from self.jump(RIGHT, 771)
        yield from self.land(250)
        assert actor.hp == hp
        self.installed()
        dust = self.level.enemies[0]
        assert dust.hp > 0 and dust.level is self.level
        yield from self.wait(lambda: dust.state in ('windup', 'approach', 'charge'), '핀 앞 먼지 활성')
        self.capture('pins-enemy')
        yield from self.go(748)
        yield from self.land(250)
        assert actor.hp == hp and dust.hp
        self.record('S03에서 첫 갭 이후 먼지와 조우, 왼 교전턱에 무피해 후퇴',
                    route=('S03', 'S04'), opponent=dust.state)
        yield from self.go(1008, combat=True)
        yield from self.land(250)
        hp = actor.hp
        yield from self.jump(RIGHT, 1208, stage='pins-jump-right')
        yield from self.land(245)
        assert actor.hp == hp
        yield from self.cross(RIGHT, 'S05')
        yield from self.cross(LEFT, 'S04')
        yield from self.go(1393)
        yield from self.jump(LEFT, 1284)
        yield from self.land(245)
        yield from self.go(1187)
        yield from self.jump(LEFT, 995, stage='pins-jump-left')
        yield from self.land(250)
        assert actor.hp == hp
        self.record('적 통과 뒤 핀 홈 기본 점프와 S05 출구 왕복·역점프',
                    route=('S04', 'S05', 'S04'), exits_y=(250, 245))

        yield from self.go(1092)
        yield from self.wait(lambda: actor.hp == hp - 1, '핀 홈 낙하 시 1피해')
        left, floor, right, _ = PIN_BOUNDS['S04']
        assert left - 24 < actor.x < right + 24
        self.capture('pins-hit')
        yield from self.land(floor)
        yield from self.jump(RIGHT, 1224)
        yield from self.land(245)
        assert actor.hp == hp - 1
        self.record('핀 홈 낙하 피해 뒤 보호 시간 내 반대편 안전턱 회수')

    def floor_pins(self):
        actor, layout = self.character, self.layout
        self.place(1250, 336, room='S05')
        tap(pico.SDLK_w)
        yield from self.wait(lambda: not layout.locked(layout.gate('S06')), '출력부 걸쇠 개방')
        self.place(1555, 344, room='S06')
        yield from self.cross(RIGHT, 'S07')
        left, floor, right, top = layout.pin_bounds
        assert (left, floor, right, top) == (420, 148, 508, 183)
        yield from self.go(left - 45)
        self.installed()
        hp = actor.hp
        yield from self.jump(RIGHT, right + 30)
        yield from self.land(floor)
        yield from self.go(right + 60)
        assert actor.hp == hp
        self.capture('pins-safe')
        self.record('S06 출구에서 S07 평지 핀을 점프로 넘고 적 앞 안전면에 도착',
                    route=('S06', 'S07'), clearance=actor.hurt_box[0] - right)

        self.isolate_enemies()
        yield from self.walk(LEFT, lambda: actor.hp == hp - 1, '후퇴 보행의 핀 접촉')
        self.capture('pins-hit')
        yield from self.land(floor)
        assert actor.x > right + 24 and actor.hp == hp - 1
        yield from self.go(right + 47)
        yield from self.wait(lambda: actor.invulnerability_remaining == 0, '핀 보호 종료')
        yield from self.jump(LEFT, left - 34)
        yield from self.land(floor)
        assert actor.x < left - 24 and actor.hp == hp - 1
        self.capture('pins-escape')
        self.record('핀 위를 후퇴 보행하면 1피해, 보호 종료 뒤 반대 방향 점프로 탈출')

    def harness_pins(self):
        actor, layout = self.character, self.layout
        self.place(1290, 148, room='S07')
        yield from self.cross(RIGHT, 'S08')
        left, floor, right, top = layout.pin_bounds
        assert (left, floor, right, top) == (620, 126, 708, 161)
        yield from self.go(315)
        self.installed()
        self.isolate_enemies()
        hp = actor.hp
        yield from self.jump(RIGHT, 444)
        yield from self.land(265)
        yield from self.go(545)
        yield from self.jump(RIGHT, 693)
        yield from self.land(395)
        assert actor.hp == hp
        self.capture('pins-high-route')
        self.record('S07에서 이어진 하네스 발판을 점프로 연결하여 아래 핀을 회피',
                    route=('S07', 'S08'), landing=395)

        yield from self.jump(LEFT, 543)
        yield from self.land(265)
        yield from self.go(647)
        yield from self.wait(lambda: actor.y < 190, '상부 하네스에서 핀 쪽으로 낙하')
        assert actor.hp == hp and not actor.grounded
        self.capture('pins-fall')
        yield from self.wait(lambda: actor.hp == hp - 1, '하네스 아래 핀 접촉')
        assert actor.y <= top
        self.capture('pins-hit')
        yield from self.land(floor)
        assert actor.x <= left - 24 and actor.hp == hp - 1
        yield from self.wait(lambda: actor.invulnerability_remaining == 0, '핀 보호 종료')
        yield from self.jump(RIGHT, 759)
        yield from self.land(199)
        yield from self.go(760)
        assert actor.x > right + 24 and actor.hp == hp - 1
        self.capture('pins-escape')
        self.record('상부에서 그대로 떨어지면 1피해, 아래 안전면에서 오른 턱 점프로 탈출')

    def exhaust_link(self):
        actor, layout = self.character, self.layout
        self.place(1401, 92, room='C06')
        assert layout.locked(layout.gate('C07'))
        tap(pico.SDLK_w)
        yield from self.wait(lambda: not layout.locked(layout.gate('C07')), '배기 셔터 정상 개방')
        yield from self.cross(RIGHT, 'C07')
        assert not hasattr(layout, 'fan_phase') and not hasattr(actor, 'fan_ejection_elapsed')
        yield from self.go(1020)
        yield from self.land(167)
        self.installed()
        enemy = self.level.enemies[0]
        assert enemy.level is self.level and enemy.hp
        approach = enemy.x_limits[0] - 100
        hp = actor.hp
        yield from self.go(approach)
        yield from self.wait(lambda: enemy.state in ('approach', 'windup', 'charge'), '일반 적 조우')
        self.capture('encounter')
        yield from self.go(approach - 100)
        assert actor.hp == hp and actor.grounded
        self.record('C06 걸쇠를 열고 C07 일반 적에게 접근한 뒤 평지로 무피해 후퇴',
                    route=('C06', 'C07'), enemy=type(enemy).__name__)

        yield from self.go(approach, combat=True)
        deadline = self.elapsed + 5
        while enemy.level is self.level:
            assert self.elapsed < deadline and actor.hp, (self.area, enemy.hp, actor.collision_position)
            tap(pico.SDLK_j)
            until = self.elapsed + .43
            yield from self.wait(lambda: self.elapsed >= until, '일반 검격 간격')
        mouth = next(m for m in layout.mouths if m.destination == 'C08')
        yield from self.go(mouth.x - 45)
        yield from self.cross(RIGHT, 'C08')
        yield from self.cross(LEFT, 'C07')
        assert layout.opened == {'cooling'} and all(enemy.hp == 0 for enemy in self.level.enemies)
        hp = actor.hp
        yield from self.go(1060)
        yield from self.land(167)
        assert actor.hp == hp
        self.capture('return')
        yield from self.go(180)
        yield from self.cross(LEFT, 'C06')
        assert actor.hp == hp and not layout.locked(layout.gate('C07'))
        self.record('일반 교전 뒤 C08 왕복과 C06 복귀, 열린 셔터와 적 처치 상태 보존',
                    route=('C07', 'C08', 'C07', 'C06'))


    def restored_gap(self):
        actor = self.character
        pit = next(pit for pit in self.level.pits.rooms['C04'] if pit['id'] == 'C04-wide')
        left, right, floor = pit['left'], pit['right'], pit['top']
        assert right - left == 160
        self.place(left - 37, floor, room='C04')
        yield
        self.installed()
        hp, falls = actor.hp, self.level.pits.recovery_serial
        for key, x in ((RIGHT, right + 26), (LEFT, left - 26)):
            yield from self.jump(key, x)
            yield from self.go(x)
            yield from self.land(floor)
            assert actor.hp == hp and self.level.pits.recovery_serial == falls
        self.record('C04 복원한 160폭 갭 기본 점프로 왕복')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--width', type=int, choices=(1024, 1280), default=1280)
    parser.add_argument('--area', choices=AREAS, nargs='+', default=AREAS)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for area in args.area:
        scene = ContactSmoke(args.output) if area == 'sump' else RegionGimmickSmoke(area, args.output)
        Engine(args.width, 720).run(scene)
        assert scene.passed, area
        print('PASS', area, args.width, scene.driver, len(scene.results), flush=True)
