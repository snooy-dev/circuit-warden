"""R 생성·발판 전하·Esc 메뉴의 실제 SDL 입력 검사."""

import argparse
from ctypes import byref
from pathlib import Path
from time import monotonic
from types import SimpleNamespace
from unittest.mock import patch

import pico2d.pico2d as pico

from engine import Engine
from game.scene import CharacterScene, DEFAULT_SIZE
from game.title import TitleScene
from tests.smoke.character_smoke import CharacterSmoke, push_key, push_restart
from tests.smoke.charge_smoke import window_point


class ControlsSmoke(CharacterScene):
    capture = CharacterSmoke.capture

    def __init__(self, output):
        super().__init__(power_supply=True)
        self.output_dir = output
        self.passed = False
        self.wait = .1

    def enter(self, engine):
        super().enter(engine)
        self.level.finish_power_entry()
        self.started = self.changed = monotonic()
        self.steps = self.exercise()

    def tap(self, key):
        push_key(key)
        push_key(key, pico.SDL_KEYUP)

    def click(self, x, y):
        for kind in (pico.SDL_MOUSEBUTTONDOWN, pico.SDL_MOUSEBUTTONUP):
            event = pico.SDL_Event()
            event.type = kind
            event.button.button = pico.SDL_BUTTON_LEFT
            event.button.x, event.button.y = round(x), round(y)
            assert pico.SDL_PushEvent(byref(event)) == 1

    def exercise(self):
        actor, layout = self.character, self.level.layout
        actor.x, actor.y = layout._point(620, 1800)
        charge = self.level.charges[0]
        charge.position = layout._point(814, 1638.5)
        self._follow_camera(0, actor.x)
        yield .1
        assert charge.active
        self.capture('platform-charge-active')
        self.click(*window_point(self, charge.position))
        yield .03
        assert charge.spent and actor.x == charge.position[0]
        self.capture('platform-charge-arrival')
        push_restart()
        yield .12
        actor = self.character
        self.tap(pico.SDLK_d)
        yield .05
        aim = (actor.center[0] + 120, actor.center[1] + 80)
        for _ in range(25):
            point = self.cursor_to_world()
            if point is not None and max(abs(a-b) for a,b in zip(point, aim)) < 1:
                break
            pico.SDL_WarpMouseInWindow(pico.window, *window_point(self, aim))
            yield .025
        else:
            raise AssertionError('커서 도달 실패')
        self.tap(pico.SDLK_r)
        yield .04
        assert self.character is actor and self.level.skill_charge is not None
        self.capture('r-charge-created')
        self.tap(pico.SDLK_ESCAPE)
        yield .05
        assert self.pause_menu.visible
        frozen = actor.center, self.level._cast_cooldown, self.level.skill_charge.elapsed
        self.capture('pause-menu')
        yield .25
        assert frozen == (actor.center, self.level._cast_cooldown, self.level.skill_charge.elapsed)
        self.tap(pico.SDLK_DOWN)
        self.tap(pico.SDLK_DOWN)
        self.tap(pico.SDLK_RETURN)
        yield .06
        assert self.pause_menu.settings.panel.visible
        self.capture('pause-settings')
        self.tap(pico.SDLK_DOWN)
        self.tap(pico.SDLK_RETURN)
        yield .12
        assert self.engine.window_size == (1024, 720)
        self.capture('pause-settings-small')
        self.tap(pico.SDLK_ESCAPE)
        yield .05
        self.tap(pico.SDLK_ESCAPE)
        yield .08
        assert not self.pause_menu.visible
        assert self.level._cast_cooldown < frozen[1]
        push_restart()
        yield .10
        assert self.character is not actor and self.level.skill_charge is None
        assert not self.pause_menu.visible
        self.tap(pico.SDLK_ESCAPE)
        yield .05
        # Main Menu is selected with the mouse after the size change.
        transform = self.pause_menu.transform
        width, height = transform.logical_size
        point = transform.point(width / 2 - 170, height / 2 + 140)
        x = point[0] * self.engine.window_size[0] / self.engine.output_size[0]
        y = point[1] * self.engine.window_size[1] / self.engine.output_size[1]
        self.click(x, y)
        yield .15
        raise AssertionError('메인화면 전환 실패')

    def update(self, dt):
        assert monotonic() - self.started < 20
        super().update(dt)

    def draw(self):
        super().draw()
        if monotonic() - self.changed >= self.wait:
            self.wait = next(self.steps)
            self.changed = monotonic()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-dir', required=True, type=Path)
    output = parser.parse_args().output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    scene = ControlsSmoke(output)
    original = TitleScene.draw
    def title_draw(title):
        original(title)
        CharacterSmoke.capture(SimpleNamespace(engine=title.engine, output_dir=output), 'returned-main-menu')
        scene.passed = True
        title.engine.stop()
    with patch.object(TitleScene, 'draw', title_draw):
        Engine(*DEFAULT_SIZE).run(scene)
    assert scene.passed and scene.level.objects == ()
    print('PASS: platform-charge / R-create / pause-freeze / settings-resize / resume / restart / mouse-main-menu / cleanup')
