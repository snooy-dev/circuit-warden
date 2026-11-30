"""실제 SDL 창의 전원 구역에서 일반 적 5종을 확인한다."""

import argparse
from pathlib import Path
from time import monotonic

import pico2d.pico2d as pico

from engine import Engine, Scene
from game.character import BODY_HEIGHT
from game.enemy import CHARGE_SPEED, ENEMY_TYPES, CoilSentry, CoolingFan, LeakingCapacitor
from game.scene import CharacterScene
from game_framework import Collider, GameObject, RenderItem, draw_rect
from tests.smoke.layered_environment_smoke import read_frame


KINDS = ('metal_dust', 'cooling_fan', 'leaking_capacitor', 'diode_hopper', 'coil_sentry')
STEP = 1 / 60


class SightWall(GameObject):
    def __init__(self, bounds):
        super().__init__()
        self.colliders = (Collider(bounds, 'terrain', blocks={'player', 'enemy'}),)

    def render_items(self):
        return (RenderItem(self.draw, 2),)

    def draw(self, transform, opacity):
        draw_rect(transform, self.colliders[0].bounds, (105, 120, 148), opacity)


class EnemyAISmoke(Scene):
    def __init__(self, output):
        self.output = output
        self.play = None
        self.capture = None
        self.captured = set()
        self.passed = False

    def enter(self, engine):
        assert pico.SDL_GetCurrentVideoDriver().decode() == 'windows'
        assert pico.SDL_GetWindowFlags(pico.window) & pico.SDL_WINDOW_SHOWN
        self.engine = engine
        self.deadline = monotonic() + 50
        self.play = CharacterScene(power_supply=True)
        self.play.enter(engine)
        self.play.level.finish_power_entry()
        self.steps = self.exercise()

    def place_player(self, position):
        actor = self.play.character
        actor.x, actor.y = position
        self.play.active_room = None
        self.play._follow_camera(0, actor.x)
        actor.view_bounds = self.play.transform.bounds

    def positions_for(self, kind):
        level = self.play.level
        actor = level.player
        layout = level.layout
        enemy_type = ENEMY_TYPES[kind]
        for enemy in level.enemies:
            if type(enemy) is not enemy_type:
                continue
            positions = {}
            for gap in (-120, 120, -108, 108, -136, 136):
                actor.x, actor.y = enemy.x + gap, enemy.y
                if layout.room_at(actor.center) != enemy.room or not actor.can_place_center(actor.center):
                    continue
                if kind != 'cooling_fan' and not actor.grounded:
                    continue
                if enemy._can_see(actor):
                    positions[1 if gap > 0 else -1] = actor.collision_position
            if len(positions) != 2:
                continue
            for direction, position in positions.items():
                if isinstance(enemy, CoolingFan):
                    available = enemy.horizontal_distance(direction * CHARGE_SPEED * enemy.TIMINGS['charge'])
                    if abs(available) < enemy.body.bounds[2] - enemy.body.bounds[0]:
                        continue
                return enemy, direction, position, positions[-direction]
        raise AssertionError(f'{kind}: 양쪽에서 시야가 열린 배치를 찾지 못함')

    def leave_room(self, enemy):
        level = self.play.level
        actor = level.player
        layout = level.layout
        actor.x, actor.y = layout.player_start
        if layout._visible_room() != enemy.room:
            return
        for room, parts in layout.footprints.items():
            if room != enemy.room:
                left, bottom, right, top = parts[0]
                actor.x = (left + right) / 2
                actor.y = (bottom + top - BODY_HEIGHT) / 2
                if layout._visible_room() != enemy.room:
                    return
        raise AssertionError(f'{enemy.room}: 다른 방을 찾지 못함')

    def patrol_setup(self):
        level = self.play.level
        actor = level.player
        for enemy in level.enemies:
            if type(enemy) is not ENEMY_TYPES['metal_dust'] or enemy.state != 'idle':
                continue
            edge = enemy.x_limits[0 if enemy.facing < 0 else 1]
            distance = edge - enemy.x
            if not 15 <= abs(distance) <= 160 or abs(enemy.horizontal_distance(distance) - distance) > 1e-6:
                continue
            offsets = ((0, 130), (-100, 130), (100, 130), (0, -130), (-100, -130),
                       (100, -130), (-310, 0), (310, 0))
            for dx, dy in offsets:
                actor.x, actor.y = enemy.x + dx, enemy.y + dy
                if (level.layout.room_at(actor.center) == enemy.room
                        and actor.can_place_center(actor.center)):
                    return enemy, edge, actor.collision_position
        raise AssertionError('금속 먼지: 같은 방의 탐지 범위 밖에서 순찰을 볼 위치 없음')

    def check_patrol(self):
        enemy, edge, target = self.patrol_setup()
        self.place_player(target)
        facing, turning = enemy.facing, False
        for _ in range(round(5 / STEP)):
            enemy.update(STEP)
            assert enemy.state not in ('windup', 'charge'), enemy.state
            if enemy.state == 'turn' and not turning:
                assert abs(enemy.x - edge) < 1e-6, (enemy.room, enemy.x, edge)
                assert enemy.facing == facing
                self.capture = 'metal_dust-patrol-turn'
                turning = True
            elif turning and enemy.state == 'patrol' and (enemy.x - edge) * -facing >= 2:
                assert enemy.facing == -facing
                self.capture = 'metal_dust-patrol-resumed'
                yield
                print('metal_dust: 순찰 경계에서 멈춘 뒤 반대 방향으로 재개', flush=True)
                return
            yield
        raise AssertionError(f'금속 먼지 순찰 대기 초과: {enemy.room}, {enemy.state}')

    def wait_for_state(self, enemy, state):
        for _ in range(180):
            if enemy.state == state:
                return
            enemy.update(STEP)
            yield
        raise AssertionError(f'{type(enemy).__name__}: {state} 대기 초과, 현재 {enemy.state}')

    def exercise(self):
        for kind in KINDS:
            enemy, direction, near, opposite = self.positions_for(kind)
            self.place_player(near)
            x = (enemy.x + near[0]) / 2
            y = enemy.y
            wall = self.play.level.spawn(SightWall((x - 3, y - 1, x + 3, y + BODY_HEIGHT + 40)))
            for _ in range(27):
                enemy.update(STEP)
                assert enemy.state not in ('windup', 'charge'), (kind, enemy.state)
                assert all(motion[3] is None for motion in enemy.motion), kind
                assert not enemy.extra_attacks, kind
                yield
            self.capture = f'{kind}-occluded'
            yield
            wall.destroy()

            yield from self.wait_for_state(enemy, 'windup')
            attack_id, facing, position = enemy._charge_id, enemy.facing, enemy.collision_position
            if not isinstance(enemy, LeakingCapacitor):
                assert facing == direction, (kind, facing, direction)
            self.place_player(opposite)
            enemy.update(.05)
            assert (enemy.state, enemy.facing, enemy.collision_position) == ('windup', facing, position), kind
            self.capture = f'{kind}-locked'
            yield

            hp = enemy.hp
            self.leave_room(enemy)
            enemy.update(STEP)
            assert (enemy.state, enemy.hp) == ('idle', hp), kind
            assert not enemy.motion and not enemy.extra_attacks, kind
            self.place_player(near)
            yield from self.wait_for_state(enemy, 'windup')
            assert enemy._charge_id > attack_id, kind
            self.capture = f'{kind}-reacquired'
            yield
            yield from self.wait_for_state(enemy, 'charge')
            for _ in range(6):
                enemy.update(STEP)
                yield
            if isinstance(enemy, CoilSentry):
                assert enemy.bolt is not None and enemy.extra_attacks, kind
            else:
                assert any(motion[3] == enemy._charge_id for motion in enemy.motion), kind
            self.capture = f'{kind}-active'
            yield
            yield from self.wait_for_state(enemy, 'recover')
            self.capture = f'{kind}-recover'
            yield
            print(f'{kind}: 차폐, 방향 고정, 방 왕복, 새 예고, 공격, 회복', flush=True)
        yield from self.check_patrol()
        self.passed = True

    def update(self, dt):
        if monotonic() >= self.deadline:
            raise AssertionError('적 AI 실제 창 검사 제한 시간 초과')
        try:
            next(self.steps)
        except StopIteration:
            self.engine.stop()

    def draw(self):
        self.play.draw()
        if self.capture is not None:
            read_frame(self.engine.output_size, self.output / f'{self.capture}.png')
            self.captured.add(self.capture)
            self.capture = None

    def exit(self):
        if self.play is not None:
            self.play.exit()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--width', type=int, default=1280)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    scene = EnemyAISmoke(args.output)
    Engine(args.width, 720).run(scene)
    assert scene.passed and len(scene.captured) == 5 * len(KINDS) + 2, sorted(scene.captured)
