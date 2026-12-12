"""커서 검격과 다중 전하를 실제 SDL 입력·화면으로 확인한다."""
import argparse
from ctypes import byref
from pathlib import Path

import pico2d.pico2d as pico

from engine import Engine
from game.character import GROUND_Y
from game.scene import CharacterScene, DEFAULT_SIZE
from tests.smoke.character_smoke import push_key
from tests.smoke.charge_smoke import window_point
from tests.smoke.combat_reimplementation_smoke import CombatSmoke


class MouseCombatSmoke(CombatSmoke):
    def enter(self, engine):
        CharacterScene.enter(self, engine)
        self.scenario = self.exercise()

    def click(self, point):
        event = pico.SDL_Event()
        event.type = pico.SDL_MOUSEBUTTONDOWN
        event.button.button = pico.SDL_BUTTON_LEFT
        event.button.x, event.button.y = window_point(self, point)
        assert pico.SDL_PushEvent(byref(event)) == 1

    def exercise(self):
        for side, label in ((-1, 'left'), (1, 'right')):
            self.level.reset_combat()
            actor = self.character
            for enemy in self.level.enemies:
                enemy.destroy()
            for charge in self.level.charges:
                charge.spend()
            actor.x, actor.y = 0, GROUND_Y
            yield .02
            move = pico.SDLK_d if side < 0 else pico.SDLK_a
            push_key(move)
            self.click((actor.x + 150 * side, actor.center[1]))
            yield from self.wait_until(lambda: actor.state == 'attack')
            assert actor.attack_facing == side and actor.move_direction == -side
            assert self.level.impact_shake.extent == 0
            self.screenshot = f'mouse-{label}'
            yield .05
            push_key(move, pico.SDL_KEYUP)
            yield .4

        push_key(pico.SDLK_SPACE)
        yield .2
        x, y = actor.center
        self.click((x, y - 120))
        yield from self.wait_until(lambda: actor.state == 'downstrike')
        yield .05
        self.screenshot = 'mouse-down'
        push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
        yield .5

        self.level.reset_combat()
        actor = self.character
        for enemy in self.level.enemies:
            enemy.destroy()
        yield .02
        pico.SDL_WarpMouseInWindow(pico.window, *window_point(self, (self.character.x + 180, self.character.center[1] + 130)))
        push_key(pico.SDLK_r)
        yield .05
        charges = tuple(self.level.skill_charges)
        assert 2 <= len(charges) <= 3
        self.screenshot = 'ability-charges'
        push_key(pico.SDLK_r, pico.SDL_KEYUP)
        target = next(c for c in charges if c.active)
        self.click(target.position)
        yield .05
        assert target.spent and target.level is None
        assert len(self.level.skill_charges) == len(charges) - 1
        self.screenshot = 'ability-teleport'
        yield .2


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    scene = MouseCombatSmoke(args.output_dir)
    Engine(*DEFAULT_SIZE).run(scene)
    assert scene.passed
    print('PASS: mouse left/right against movement, downstrike, cast and consume')


if __name__ == '__main__':
    main()
