"""실제 SDL 입력으로 v8 세 공격의 양방향과 소멸을 캡처한다."""
import argparse
from pathlib import Path

import pico2d.pico2d as pico

from engine import Engine
from game.character import GROUND_Y
from game.scene import CharacterScene, DEFAULT_SIZE
from tests.smoke.character_smoke import push_key
from tests.smoke.combat_reimplementation_smoke import CombatSmoke


class ElectricSlashSmoke(CombatSmoke):
    def enter(self, engine):
        CharacterScene.enter(self, engine)
        self.level.enemy.destroy()
        self.scenario = self.exercise()

    def exercise(self):
        actor = self.character
        for kind in ('ground', 'air', 'down'):
            for side, label in ((1, 'right'), (-1, 'left')):
                actor.x, actor.y = 0, GROUND_Y
                actor.facing = side
                if kind != 'ground':
                    push_key(pico.SDLK_SPACE)
                    yield from self.wait_until(lambda: actor.y >= GROUND_Y + 125)
                if kind == 'down':
                    push_key(pico.SDLK_s)
                push_key(pico.SDLK_j)
                yield from self.wait_until(lambda: actor.state in ('attack', 'downstrike')
                                          and actor.player.elapsed >= .06)
                assert actor.attack_facing == side
                self.screenshot = f'electric-{kind}-{label}'
                push_key(pico.SDLK_j, pico.SDL_KEYUP)
                push_key(pico.SDLK_s, pico.SDL_KEYUP)
                push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
                yield .065
                self.screenshot = f'electric-{kind}-{label}-tail'
                yield from self.wait_until(lambda: actor.state not in ('attack', 'downstrike'))
                self.screenshot = f'electric-{kind}-{label}-end'
                yield from self.wait_until(lambda: actor.grounded)
                yield .45


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    scene = ElectricSlashSmoke(args.output_dir)
    Engine(*DEFAULT_SIZE).run(scene)
    assert scene.passed
    print('PASS: six directional attacks, recovery and end rendered with SDL input')


if __name__ == '__main__':
    main()
