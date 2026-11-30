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
from game.level_gimmicks import BOARD_BOUNDS, BOARD_DELAY, FAN_OPENING, PIN_BOUNDS, WIND_BOUNDS
from game.region_scene import RegionScene
from game.scene import CharacterScene
from game_framework.collision import overlaps
from tests.smoke.character_smoke import push_key, push_restart
from tests.smoke.layered_environment_smoke import read_frame


AREAS = ('sump', 'C03', 'S02', 'S06', 'S04', 'C07', 'C04')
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

    def wait(self, condition, label, timeout=5):
        deadline = self.elapsed + timeout
        while not condition():
            assert self.elapsed < deadline, (self.area, label, self.elapsed, self.character.collision_position)
            yield

    def walk(self, key, condition, label, timeout=5):
        push_key(key)
        yield from self.wait(condition, label, timeout)
        release(key)
        yield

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

    def record(self, check, **evidence):
        self.results.append(dict(check=check, position=self.character.collision_position,
                                 hp=self.character.hp, **evidence))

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
        left, floor, right, top = layout.contact_bounds
        assert 65 <= right - left <= 80
        self.place(left - 42, floor)
        assert self.active_room == 'sump'
        enemies = [type(enemy).__name__ for enemy in self.level.enemies
                   if layout.room_at(enemy.collision_position) == 'sump']
        assert enemies
        yield from self.wait(lambda: layout.contact_phase == 'active', '정상 적 포함 방전 배치')
        assert actor.hp == actor.MAX_HP
        self.capture('installed', observation_only=True)
        self.isolate_enemies()
        self.record('정상 적 배치 화면 및 적을 제거한 동작 검사', installed_enemies=enemies)

        for key, x, target, side in ((RIGHT, left - 42, right + 43, 'left'),
                                     (LEFT, right + 43, left - 42, 'right')):
            self.place(x, floor)
            yield from self.wait(lambda: layout.contact_phase != 'active', '새 방전 대기')
            yield from self.wait(lambda: layout.contact_phase == 'active', '점프할 방전')
            hp = actor.hp
            path = yield from self.jump(key, target, stage=f'jump-{side}')
            assert actor.y == floor and actor.hp == hp
            assert (actor.x > right if key == RIGHT else actor.x < left), (
                side, actor.collision_position, path[-5:], self.focus_losses)
            overhead = [y for x, y in path
                        if left - 24 < x < right + 24]
            assert overhead and min(overhead) >= top, (side, overhead)
            self.record('방전 경계 위 기본 점프와 반대편 착지', side=side,
                        minimum_crossing_feet=round(min(overhead), 1))

        self.place(left - 42, floor)
        yield from self.wait(lambda: layout.contact_phase == 'warning', '접점 도보 실패 준비')
        hp = actor.hp
        yield from self.walk(RIGHT, lambda: actor.x >= (left + right) / 2 + 7, '예고 중 접점 진입')
        assert layout.contact_phase == 'warning' and actor.hp == hp
        assert any(overlaps(actor.hurt_box, area) for area in layout.contact_damage_regions)
        self.capture('warning')
        yield from self.wait(lambda: actor.hp == hp - 1, '실제 방전 피해')
        assert layout.contact_phase == 'active' and self.level.residual_charge is None
        self.capture('active-hit')
        self.record('경보에서는 안전하고 통전 중 도보는 1피해')

        yield from self.wait(lambda: layout.contact_phase == 'recovery', '방전 휴지')
        charge = self.level.residual_charge
        assert charge and charge.position == layout.residual_position
        yield from self.wait(lambda: charge.active and charge.value >= .8, '잔류 전하 활성')
        self.capture('recovery')
        self.click(charge.position)
        yield from self.wait(lambda: charge.spent, '마우스로 안전 발판 전하 사용')
        assert actor.center == charge.position and actor.grounded
        assert self.level.mode.teleport_link.end == charge.position
        self.record('잔류 전하 클릭과 안전 턱 이동', destination=charge.position)
        yield from self.wait(lambda: layout.contact_phase == 'idle', '다음 주기 진입')
        assert actor.hp == hp - 1 and charge not in self.level.charges

        shutters = set(layout.closed_shutters)
        relay_x, relay_y = layout.stations['relay'][1]
        self.place(relay_x, relay_y - BODY_HEIGHT / 2)
        tap(pico.SDLK_w)
        yield from self.wait(lambda: layout.power_restored, '접지 복구 키')
        assert set(layout.closed_shutters) < shutters and layout.boss_gate in layout.closed_shutters
        self.place((left + right) / 2, floor)
        until = self.elapsed + 4.25
        while self.elapsed < until:
            assert layout.contact_phase == 'grounded' and self.level.residual_charge is None
            assert actor.hp == hp - 1
            yield
        self.record('접지 복구 뒤 한 주기 무피해와 보스 셔터 보존')
        yield from self.restart()
        assert layout.contact_phase == 'idle' and not layout.power_restored
        self.record('재시작 뒤 접지 및 방전 주기 초기화')


class RegionGimmickSmoke(GimmickSmoke, RegionScene):
    def __init__(self, area, output):
        super().__init__('storage' if area.startswith('S') else 'cooling')
        self.area = area
        self.output = output

    def prepare(self, x, y, *, observation=False):
        self.place(x, y, room=self.area)
        if observation:
            enemies = [type(enemy).__name__ for enemy in self.level.enemies]
            yield
            self.capture('installed', observation_only=True)
            self.record('기존 배치 화면 및 적을 제거한 동작 검사', installed_enemies=enemies)
        self.isolate_enemies()

    def exercise(self):
        exercise = {'C03': self.wind, 'S02': self.spring, 'S06': self.board,
                    'S04': self.pins, 'C07': self.fan, 'C04': self.restored_gap}
        yield from exercise[self.area]()

    def wind(self):
        actor, layout = self.character, self.layout
        assert {pit['id'] for pit in self.level.pits.rooms['C04']} == {'C04-wide', 'C04-medium'}
        yield from self.prepare(352, 305, observation=True)
        hp = actor.hp
        assert layout.wind_phase == 'idle'
        quiet_path = yield from self.jump(RIGHT, 565, stage='wind-quiet')
        assert actor.y == 305 and actor.hp == hp, (actor.collision_position, layout.wind_phase)
        self.record('그친 바람에서 같은 출발점 기본 점프는 아래턱에 복귀')

        yield from self.prepare(352, 305)
        yield from self.wait(lambda: layout.wind_phase == 'active', '상하 핀 사이 횡풍 시작')
        wind_path = yield from self.jump(RIGHT, 566, stage='wind-ascending')
        assert actor.y == 435 and actor.x > 522 and actor.hp == hp, actor.collision_position
        assert any(WIND_BOUNDS[0] < x < WIND_BOUNDS[2] for x, _ in wind_path)
        assert quiet_path and wind_path
        self.capture('wind-landed')
        self.record('같은 출발점에서 횡풍을 타고 다음 핀 턱 착지', origin=(352, 305), landing=435)

        yield from self.prepare(550, 435)
        yield from self.wait(lambda: layout.wind_phase == 'active', '역방향 풍압')
        yield from self.walk(LEFT, lambda: actor.grounded and actor.y == 305 and actor.x < 490,
                             '역방향 아래턱 착지')
        assert actor.hp == hp
        self.record('역방향 보행 낙하로 아래턱 복귀')

    def spring(self):
        actor, layout = self.character, self.layout
        yield from self.prepare(920, 182, observation=True)
        yield from self.prepare(997, 85)
        hp = actor.hp
        path = yield from self.jump(RIGHT, 1150)
        ordinary_apex = max(y for _, y in path)
        assert ordinary_apex < 312 and actor.y == 85 and actor.hp == hp
        assert layout.spring_fraction == 0
        self.record('일반 점프만으로는 312 높이 턱 도달 실패', apex=round(ordinary_apex, 1))

        self.place(997, 85, room=self.area)
        ordinary_enemies = [type(enemy).__name__ for enemy in self.level.enemies]
        assert ordinary_enemies
        push_key(JUMP)
        yield from self.wait(lambda: actor.y >= 200, '스프링 위 제자리 점프')
        yield from self.wait(lambda: actor.velocity_y < 0 and actor.y <= 164, '스프링 방향 하강')
        release(JUMP)
        push_key(pico.SDLK_s)
        tap(pico.SDLK_j)
        yield from self.wait(lambda: actor.downstrike_impact, '스프링 하향 검격 반동')
        release(pico.SDLK_s)
        assert layout.spring_fraction > 0 and actor.velocity_y > 0
        self.capture('spring-rebound')
        yield from self.wait(lambda: actor.y > 320, '스프링 타고 높은 턱보다 상승')
        yield from self.walk(RIGHT, lambda: actor.x >= 1110, '높은 턱 위로 이동')
        yield from self.wait(lambda: actor.grounded, '스프링 경로 높은 턱 착지')
        assert actor.y == 312 and actor.hp == hp
        self.capture('spring-landed')
        self.record('정상 적 배치에서 공중 S+J 반동 후 오른쪽 312 높이 턱 착지',
                    live_enemies=ordinary_enemies)
        yield from self.restart()
        assert layout.room_id == self.level.start_room and layout.spring_fraction == 0
        self.record('재시작 뒤 스프링 상태 초기화')

    def board(self):
        actor, layout = self.character, self.layout
        yield from self.prepare(795, 260, observation=True)
        hp = actor.hp
        assert BOARD_BOUNDS in layout.physical_terrain
        yield from self.jump(RIGHT, 899)
        assert actor.grounded and actor.y == BOARD_BOUNDS[3], actor.collision_position
        yield from self.wait(lambda: layout.board_load >= BOARD_DELAY * .65, '기판 밟기 예고')
        assert layout.board_fraction == 0 and BOARD_BOUNDS in layout.physical_terrain
        self.capture('board-warning')
        yield from self.wait(lambda: .12 < layout.board_fraction < .9, '임계 밟기 후 기판 낙하')
        assert BOARD_BOUNDS not in layout.physical_terrain
        self.capture('board-falling')
        yield from self.wait(lambda: actor.grounded and actor.y == 180, '기판 아래 안전층 착지')
        assert actor.hp == hp
        yield from self.wait(lambda: layout.board_fraction == 1, '기판 완전 하강')
        self.capture('board-below')

        clear_delay = self.elapsed + 2.5
        yield from self.wait(lambda: self.elapsed >= clear_delay, '안전층에서 복귀 지연 확인')
        assert layout.board_fraction == 1 and BOARD_BOUNDS not in layout.physical_terrain
        self.record('하중 예고·붕괴·아래층 무피해 및 점유 중 복귀 유예')

        yield from self.jump(LEFT, 800)
        assert actor.y == 260 and actor.hp == hp, actor.collision_position
        yield from self.wait(lambda: BOARD_BOUNDS in layout.physical_terrain, '안전층 이탈 뒤 충돌 복귀')
        assert layout.board_fraction == 0
        yield from self.jump(RIGHT, 903)
        assert actor.y == BOARD_BOUNDS[3] and layout.board_load < BOARD_DELAY
        yield from self.jump(RIGHT, 1120)
        assert actor.y == 450 and actor.hp == hp, actor.collision_position
        self.capture('board-upper-exit')
        self.record('안전층에서 복귀하고 기판을 짧게 딛어 450 높이 턱 도달')

        self.place(170, 165)
        yield from self.walk(LEFT, lambda: layout.room_id == 'S02', 'S06→S02 실제 출구')
        yield from self.walk(RIGHT, lambda: layout.room_id == 'S06', 'S02→S06 실제 복귀')
        assert BOARD_BOUNDS in layout.physical_terrain and layout.board_fraction == 0
        self.record('리셋 없이 방 왕복 후 기판과 출구 정상')

    def pins(self):
        actor, layout = self.character, self.layout
        assert {pit['id'] for pit in self.level.pits.rooms['S04']} == {'S04-short'}
        for x, target, key, side in ((1016, 1190, RIGHT, 'left'), (1182, 1015, LEFT, 'right')):
            yield from self.prepare(x, PIN_BOUNDS[1], observation=key == RIGHT)
            hp, falls = actor.hp, self.level.pits.recovery_serial
            path = yield from self.jump(key, target, stage=f'pins-jump-{side}')
            assert actor.grounded and actor.y == PIN_BOUNDS[1]
            assert actor.hp == hp and self.level.pits.recovery_serial == falls
            assert (actor.x > PIN_BOUNDS[2] if key == RIGHT else actor.x < PIN_BOUNDS[0]), (
                side, actor.collision_position)
            crossing = [y for x, y in path if PIN_BOUNDS[0] - 24 < x < PIN_BOUNDS[2] + 24]
            assert crossing and min(crossing) >= PIN_BOUNDS[3], (side, crossing)
            self.record('노출 핀을 기본 점프로 넘어 반대편 평지 착지', side=side)
        yield from self.prepare(1016, 172)
        hp, falls = actor.hp, self.level.pits.recovery_serial
        yield from self.walk(RIGHT, lambda: actor.hp != hp, '노출 핀 도보 피해')
        assert actor.hp == hp - 1 and self.level.pits.recovery_serial == falls
        self.capture('pins-hit')
        self.record('노출 핀 도보 접촉 1피해와 낙하 없음')

    def fan(self):
        actor, layout = self.character, self.layout
        floor = FAN_OPENING[1]
        for x, target, key, side in ((970, 1130, RIGHT, 'left'), (1130, 970, LEFT, 'right')):
            yield from self.prepare(x, floor, observation=key == RIGHT)
            hp = actor.hp
            assert layout.fan_phase == 'idle' and layout.fan_angle == 0
            push_key(key)
            if key == RIGHT:
                yield from self.wait(lambda: actor.x >= 1050, '정지한 날개 사이 진입')
                self.capture('fan-stopped')
            condition = lambda: actor.x >= target if key == RIGHT else actor.x <= target
            yield from self.wait(condition, '정지한 날개 사이로 통과')
            release(key)
            yield
            assert layout.fan_phase == 'idle' and actor.hp == hp and actor.grounded
            self.record('팬 정지 틈을 양쪽에서 도보 통과', side=side)

        yield from self.prepare(970, floor)
        hp = actor.hp
        yield from self.wait(lambda: layout.fan_phase == 'warning', '날개 회전 예고')
        self.capture('fan-warning')
        yield from self.walk(RIGHT, lambda: actor.x >= 1050, '경보 중 열린 창 중앙 진입')
        assert actor.hp == hp and layout.fan_phase == 'warning'
        yield from self.wait(lambda: actor.hp < hp, '회전 날개 접촉 피해')
        assert actor.hp == hp - 1 and layout.fan_phase == 'active'
        self.capture('fan-hit')
        self.record('회전 중 아래 창은 1피해')

        yield from self.prepare(765, floor)
        hp = actor.hp
        yield from self.jump(RIGHT, 903)
        assert actor.y == 280 and actor.hp == hp, actor.collision_position
        yield from self.jump(RIGHT, 1010)
        assert actor.y == 375 and actor.hp == hp, actor.collision_position
        if layout.fan_phase != 'active':
            yield from self.wait(lambda: layout.fan_phase == 'active', '팬 위 우회 시작')
        yield from self.walk(RIGHT, lambda: actor.x >= 1070, '회전 창 위 통과')
        assert layout.fan_phase == 'active' and actor.y == 375 and actor.hp == hp
        self.capture('fan-bypass')
        yield from self.walk(RIGHT, lambda: actor.x >= 1220 and actor.grounded and actor.y == 280,
                             '오른쪽 280 높이 턱 착지')
        self.capture('fan-bypass-landing')
        yield from self.walk(RIGHT, lambda: actor.x >= 1330 and actor.grounded and actor.y == floor,
                             '우회로 반대편 바닥 착지')
        assert actor.hp == hp
        self.record('회전 중 고정 프레임 280→375→280을 지나 평지 무피해 착지')
        yield from self.restart()
        assert layout.room_id == self.level.start_room and layout.fan_phase == 'idle'
        self.record('재시작 뒤 날개 주기 초기화')

    def restored_gap(self):
        actor = self.character
        pit = next(pit for pit in self.level.pits.rooms['C04'] if pit['id'] == 'C04-wide')
        left, right, floor = pit['left'], pit['right'], pit['top']
        assert right - left == 160
        for key, x, target, side in ((RIGHT, left - 37, right + 26, 'left'),
                                     (LEFT, right + 37, left - 26, 'right')):
            yield from self.prepare(x, floor, observation=key == RIGHT)
            hp, falls = actor.hp, self.level.pits.recovery_serial
            yield from self.jump(key, target)
            reached = lambda: actor.x >= target if key == RIGHT else actor.x <= target
            yield from self.walk(key, reached, '복원한 갭의 건너편에 몸 전체 안착')
            assert actor.grounded and actor.y == floor and actor.hp == hp
            assert self.level.pits.recovery_serial == falls and self.layout.wind_elapsed == 0
            self.record('C04에 복원한 160폭 갭 기본 점프로 무피해 통과', side=side)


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
