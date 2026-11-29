"""실제 SDL 창에서 전투 조작과 플랫폼 훈련장을 검사한다."""

import argparse
from math import isclose
from pathlib import Path

import pico2d.pico2d as pico

from engine import Engine
from game.character import GROUND_Y, JUMP_HEIGHT
from game.downstrike import REACH, WINDUP
from game.effects import SpriteEffect
from game.scene import CharacterScene, DEFAULT_SIZE
from game.training_map import LOW_WALL, PLATFORMS, REJOIN_ENCOUNTER
from tests.smoke.character_smoke import push_restart, CharacterSmoke, push_key


class CombatSmoke(CharacterScene):
    capture = CharacterSmoke.capture

    def __init__(self, output_dir, *, power_supply=False, downstrike_only=False):
        super().__init__(power_supply=power_supply)
        self.output_dir = output_dir
        self.elapsed = self.next_step = 0.0
        self.screenshot = None
        self.passed = False
        self.downstrike_only = downstrike_only

    def enter(self, engine):
        super().enter(engine)
        if self.downstrike_only:
            self.scenario = self.downstrike_exercise()
        else:
            self.level.enemy.destroy()
            self.scenario = self.exercise()

    def update(self, dt):
        super().update(dt)
        self.elapsed += dt
        if self.elapsed >= self.next_step:
            try:
                self.next_step = self.elapsed + next(self.scenario)
            except StopIteration:
                self.passed = True
                self.engine.stop()

    def draw(self):
        super().draw()
        if self.screenshot:
            self.capture(self.screenshot)
            self.screenshot = None

    def wait_until(self, condition):
        deadline = self.elapsed + 3
        while not condition():
            assert self.elapsed < deadline, '훈련장 검사에서 예상 상태에 도달하지 못했습니다.'
            yield 0

    def running_jump(self, short):
        actor = self.character
        actor.x = 0
        push_key(pico.SDLK_d)
        push_key(pico.SDLK_SPACE)
        if short:
            yield .035
            push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
        yield from self.wait_until(lambda: actor.velocity_y > 0)
        yield from self.wait_until(lambda: actor.velocity_y <= 0)
        height = actor.y - GROUND_Y
        yield from self.wait_until(lambda: actor.grounded)
        assert actor.state == 'run' and actor.jump_phase is None
        distance = actor.x
        push_key(pico.SDLK_d, pico.SDL_KEYUP)
        push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
        yield .25
        return height, distance

    def exercise(self):
        actor = self.character
        yield .08
        push_key(pico.SDLK_d)
        yield .1
        assert 0 < self.camera_center[0] < actor.x
        start = actor.x
        push_key(pico.SDLK_j)
        yield from self.wait_until(lambda: actor.state == 'attack' and actor.player.elapsed >= .14)
        assert actor.x > start and actor.attack_facing == 1, (start, actor.x, actor.attack_facing, actor.pressed)
        self.screenshot = 'ground-moving-swing-right'
        start = actor.x
        push_key(pico.SDLK_d, pico.SDL_KEYUP)
        push_key(pico.SDLK_a)
        yield .055
        assert actor.state == 'attack' and actor.x < start and actor.attack_facing == 1
        yield from self.wait_until(lambda: actor.state == 'run' and actor.x < start)
        assert actor.facing == -1
        push_key(pico.SDLK_j, pico.SDL_KEYUP)
        yield .035
        start = actor.x
        push_key(pico.SDLK_j)
        yield from self.wait_until(lambda: actor.state == 'attack' and actor.player.elapsed >= .14)
        assert actor.x < start and actor.attack_facing == -1
        self.screenshot = 'ground-moving-swing-left'
        push_key(pico.SDLK_j, pico.SDL_KEYUP)
        push_key(pico.SDLK_a, pico.SDL_KEYUP)
        yield from self.wait_until(lambda: actor.state == 'attack' and actor.player.elapsed >= .155)
        push_key(pico.SDLK_d)
        push_key(pico.SDLK_LSHIFT)
        yield from self.wait_until(lambda: actor.state == 'dash')
        assert actor.dash_facing == 1 and actor.attack_facing == -1
        start = actor.x
        yield from self.wait_until(lambda: actor.dash_phase == 'dash' and actor.x > start)
        self.screenshot = 'recovery-dash-right'
        push_key(pico.SDLK_LSHIFT, pico.SDL_KEYUP)
        push_key(pico.SDLK_d, pico.SDL_KEYUP)
        yield from self.wait_until(lambda: actor.state != 'dash')

        short = yield from self.running_jump(short=True)
        long = yield from self.running_jump(short=False)
        assert 65 < short[0] < 105 and 161 < long[0] <= JUMP_HEIGHT + 1e-6, (short, long)
        assert long[1] > short[1] + 40
        print(f'점프 높이 / 거리: 짧게 {short[0]:.1f} / {short[1]:.1f}, '
              f'길게 {long[0]:.1f} / {long[1]:.1f}', flush=True)

        actor.x = 0
        push_key(pico.SDLK_SPACE)
        yield from self.wait_until(lambda: actor.jump_phase == 'fall')
        push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
        yield from self.wait_until(lambda: actor.y <= GROUND_Y + 65)
        assert not actor.grounded
        push_key(pico.SDLK_SPACE)
        for _ in self.wait_until(lambda: actor.jump_phase == 'rise'):
            assert not actor.grounded, '선입력 재점프가 착지에서 멈췄습니다.'
            yield 0
        self.screenshot = 'buffered-jump-takeoff'
        yield .05
        assert actor.y > GROUND_Y
        push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
        yield from self.wait_until(lambda: actor.jump_phase == 'land')
        yield .19
        print('착지 직전 Space 선입력으로 즉시 재이륙', flush=True)

        actor.x = PLATFORMS[3][0] - 75
        push_key(pico.SDLK_d)
        push_key(pico.SDLK_SPACE)
        yield from self.wait_until(lambda: actor.y > GROUND_Y + 123)
        push_key(pico.SDLK_j)
        yield from self.wait_until(lambda: actor.state == 'attack' and actor.player.elapsed >= .15)
        self.screenshot = 'air-swing-over-platform'
        push_key(pico.SDLK_j, pico.SDL_KEYUP)
        yield from self.wait_until(lambda: actor.grounded)
        assert isclose(actor.y, PLATFORMS[3][3]), actor.y
        self.screenshot = 'on-platform'
        push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
        push_key(pico.SDLK_d, pico.SDL_KEYUP)
        yield .25

        actor.x, actor.y = LOW_WALL[0] - 77, GROUND_Y
        self.camera_center = (LOW_WALL[0] - 240, 0)
        push_key(pico.SDLK_d)
        wall_contact = LOW_WALL[0] - actor.body.bounds[2]
        yield from self.wait_until(lambda: isclose(actor.x, wall_contact))
        self.screenshot = 'wall-blocked'
        yield from self.wait_until(lambda: self.camera_center == self.camera_rig.target)
        assert self.camera_rig.velocity == (0, 0)
        assert isclose(actor.x, wall_contact) and self.transform.bounds[0] < actor.x < self.transform.bounds[2]
        camera_x = self.camera_center[0]
        push_key(pico.SDLK_d, pico.SDL_KEYUP)
        push_restart()
        yield .05
        assert self.character is not actor and self.camera_center == (0, 0)
        print(f'벽 접촉 x={wall_contact}, 추적 정지 x={camera_x:.1f}', flush=True)
        yield from self.downstrike_exercise()
        yield from self.training_routes()

    def training_routes(self):
        actor = self.character
        self.level.enemy.destroy()
        _, encounter = self.level.enemies
        actor.x, actor.y, actor.velocity_y = PLATFORMS[3][0] - 68, GROUND_Y, 0
        yield .25
        for left, _, right, top in PLATFORMS[3:6]:
            push_key(pico.SDLK_d)
            push_key(pico.SDLK_SPACE)
            yield from self.wait_until(lambda: not actor.grounded)
            yield from self.wait_until(lambda: actor.x >= left + 54)
            push_key(pico.SDLK_d, pico.SDL_KEYUP)
            yield from self.wait_until(lambda: actor.grounded)
            assert isclose(actor.y, top), (actor.x, actor.y, top)
            push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
            self.screenshot = f'training-deck-{left}'
            if right < PLATFORMS[5][2]:
                push_key(pico.SDLK_d)
                yield from self.wait_until(lambda: actor.x >= right - 26)
                push_key(pico.SDLK_d, pico.SDL_KEYUP)
            yield .04

        actor.x, actor.y, actor.velocity_y = LOW_WALL[0] - 80, GROUND_Y, 0
        yield .2
        push_key(pico.SDLK_SPACE)
        push_key(pico.SDLK_d)
        yield from self.wait_until(lambda: actor.x >= LOW_WALL[2] + 30)
        yield from self.wait_until(lambda: actor.grounded and actor.y == GROUND_Y)
        yield from self.wait_until(lambda: actor.x >= REJOIN_ENCOUNTER[1][0] - 70)
        push_key(pico.SDLK_d, pico.SDL_KEYUP)
        push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
        yield from self.wait_until(lambda: encounter.state == 'windup')
        assert encounter.x >= REJOIN_ENCOUNTER[1][0]
        self.screenshot = 'training-lower-rejoin'
        yield .04
        print('교정대 동쪽 세 발판과 아래쪽 칸막이 통과, 합류 쪽 금속 먼지 확인', flush=True)

    def downstrike_exercise(self):
        actor, enemy = self.character, self.level.enemies[0]
        enemy.state, enemy.state_remaining = 'recover', 2
        actor.x, actor.y, actor.velocity_y = enemy.x, enemy.hurt_box[3] + REACH + 12, -90
        actor.air_dash_used = True
        push_key(pico.SDLK_s)
        push_key(pico.SDLK_j)
        yield from self.wait_until(lambda: actor.state == 'downstrike' and actor.downstrike_elapsed >= WINDUP)
        self.screenshot = 'downstrike-blade'
        yield from self.wait_until(lambda: enemy.hp == enemy.MAX_HP - 1)
        assert actor.jump_phase == 'rise' and actor.velocity_y > 0 and not actor.air_dash_used
        assert any(isinstance(obj, SpriteEffect) for obj in self.level.objects)
        self.screenshot = 'downstrike-rebound'
        push_key(pico.SDLK_j, pico.SDL_KEYUP)
        push_key(pico.SDLK_s, pico.SDL_KEYUP)
        yield .08


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--downstrike-only', action='store_true')
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    scene = CombatSmoke(args.output_dir, downstrike_only=args.downstrike_only)
    Engine(*DEFAULT_SIZE).run(scene)
    assert scene.passed, 'SDL 창이 검사를 마치기 전에 닫혔습니다.'
    print('PASS: combat reimplementation smoke', flush=True)


if __name__ == '__main__':
    main()
