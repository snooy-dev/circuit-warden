"""먼지 크기 보정의 접지·양방향·섬광을 실제 SDL에서 확인한다."""
import argparse
from pathlib import Path

import pico2d.pico2d as pico

from engine import Engine
from game.character import GROUND_Y
from game.scene import CharacterScene, DEFAULT_SIZE
from tests.smoke.character_smoke import push_key
from tests.smoke.combat_reimplementation_smoke import CombatSmoke


class EnemyScaleSmoke(CombatSmoke):
    def enter(self, engine):
        CharacterScene.enter(self, engine)
        self.scenario = self.exercise()

    def exercise(self):
        actor, enemy = self.character, self.level.enemy
        for other in self.level.enemies[1:]:
            other.destroy()
        actor.x, actor.y = 0, GROUND_Y
        enemy.x, enemy.y = 160, GROUND_Y
        enemy.x_limits = (-500, 500)
        enemy.state, enemy.state_remaining = 'recover', 10.
        enemy.DRAW_SCALE = 1.
        yield .03
        self.screenshot = 'enemy-size-before'
        yield .05
        del enemy.DRAW_SCALE
        self.screenshot = 'enemy-size-after'
        yield .05
        for side, label in ((1, 'right'), (-1, 'left')):
            enemy.x = side * 85
            enemy.facing = -side
            actor.x, actor.y, actor.facing = 0, GROUND_Y, side
            push_key(pico.SDLK_j)
            hp = enemy.hp
            yield from self.wait_until(lambda: enemy.hp < hp)
            assert enemy.hurt_box[1] == GROUND_Y
            self.screenshot = f'enemy-size-hit-{label}'
            push_key(pico.SDLK_j, pico.SDL_KEYUP)
            yield .5


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    scene = EnemyScaleSmoke(args.output_dir)
    Engine(*DEFAULT_SIZE).run(scene)
    assert scene.passed
    print('PASS: dust before/after scale, ground pivot, left/right sword contact and flash')


if __name__ == '__main__':
    main()
