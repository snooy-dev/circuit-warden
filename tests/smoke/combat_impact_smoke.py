"""실제 SDL 입력·전투·화면을 함께 검사한다."""
import argparse
from pathlib import Path

import pico2d.pico2d as pico

from engine import Engine
from game.character import GROUND_Y
from game.impact_effects import FallenEnemy
from game.scene import DEFAULT_SIZE
from tests.smoke.character_smoke import push_key
from tests.smoke.combat_reimplementation_smoke import CombatSmoke


class ImpactSmoke(CombatSmoke):
    def enter(self, engine):
        # 부모의 일반 이동 검사는 실행하지 않는다.
        from game.scene import CharacterScene
        CharacterScene.enter(self, engine)
        self.scenario = self.exercise()

    def prepare(self, side=1, hp=3):
        self.level.reset_combat()
        self.character.x, self.character.y = 0, GROUND_Y
        self.character.facing = side
        self.level.enemy.x = side * 70
        self.level.enemy.x_limits = (-500, 500)
        self.level.enemy.hp = hp

    def exercise(self):
        for side, label in ((1, 'right'), (-1, 'left')):
            self.prepare(side)
            push_key(pico.SDLK_j)
            yield from self.wait_until(lambda: self.level.enemy.hp < 3)
            assert self.level.impact_clock.profile is None
            assert self.level.impact_shake.duration == .16
            yield from self.wait_until(lambda: any(self.level.impact_shake.offset))
            self.screenshot = f'impact-{label}'
            push_key(pico.SDLK_j, pico.SDL_KEYUP)
            yield .18
            assert self.character.x * side < 0
            yield .35

        self.prepare(hp=1)
        push_key(pico.SDLK_j)
        yield from self.wait_until(lambda: self.level.enemy.hp == 0)
        assert self.level.enemy.level is None
        assert any(isinstance(obj, FallenEnemy) for obj in self.level.objects)
        self.screenshot = 'impact-kill'
        push_key(pico.SDLK_j, pico.SDL_KEYUP)
        yield .12
        self.screenshot = 'impact-corpse'
        yield .5

        self.prepare()
        enemy = self.level.enemy
        enemy.state, enemy.state_remaining, enemy.facing = 'charge', .28, -1
        enemy._charge_id += 1
        yield from self.wait_until(lambda: self.character.hp < 5)
        assert self.level.impact_clock.profile is not None
        self.screenshot = 'impact-hurt-freeze'
        yield .34
        self.screenshot = 'impact-hurt-recoil'
        yield .35

        self.prepare()
        self.character.y = GROUND_Y + 140
        self.character._begin_fall()
        self.level.enemy.x = 0
        push_key(pico.SDLK_s)
        push_key(pico.SDLK_j)
        yield from self.wait_until(lambda: self.level.enemy.hp < 3)
        assert self.character.velocity_y > 0
        assert self.level.impact_shake.duration == .16
        self.screenshot = 'impact-down'
        push_key(pico.SDLK_s, pico.SDL_KEYUP)
        push_key(pico.SDLK_j, pico.SDL_KEYUP)
        yield .12
        self.screenshot = 'impact-pogo'
        yield .45


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    scene = ImpactSmoke(args.output_dir)
    Engine(*DEFAULT_SIZE).run(scene)
    assert scene.passed
    print('PASS: left/right hit, kill, hurt, downstrike and rendered feedback')


if __name__ == '__main__':
    main()
