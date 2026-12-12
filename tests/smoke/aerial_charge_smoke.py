"""R 공중 생성·누적·좌클릭 연계를 실제 SDL 창에서 확인한다."""
import argparse
from ctypes import byref
from itertools import combinations
from math import dist
from pathlib import Path

import pico2d.pico2d as pico

from engine import Engine, Scene, poll_events
from game.region_scene import RegionScene
from game.scene import CharacterScene, CAST_SPACING
from tests.smoke.character_smoke import push_key
from tests.smoke.charge_smoke import window_point
from tests.smoke.layered_environment_smoke import clear_frame, prepare, read_frame


class AerialChargeSmoke(Scene):
    def __init__(self, output):
        self.output = output

    def enter(self, engine):
        self.engine = engine

    @staticmethod
    def dispatch(scene):
        for event in poll_events():
            if event.type in (pico.SDL_KEYDOWN, pico.SDL_KEYUP, pico.SDL_MOUSEBUTTONDOWN):
                scene.handle_event(event)

    def tap(self, scene, key):
        push_key(key)
        push_key(key, pico.SDL_KEYUP)
        self.dispatch(scene)

    def capture(self, scene, name):
        clear_frame()
        scene.draw()
        read_frame(self.engine.output_size, self.output / f'{name}.png')
        pico.SDL_RenderPresent(pico.renderer)

    def draw(self):
        for area in ('training', 'power', 'storage', 'cooling'):
            for airborne in (False, True):
                scene = (RegionScene(area) if area in ('storage', 'cooling') else
                         CharacterScene(power_supply=area == 'power'))
                scene.enter(self.engine)
                try:
                    if area != 'cooling':
                        prepare(scene, area)
                    for enemy in scene.level.enemies:
                        enemy.destroy()
                    actor, level = scene.character, scene.level
                    actor.view_bounds = scene.transform.bounds
                    actor.facing = -1 if airborne else 1
                    if airborne:
                        push_key(pico.SDLK_SPACE)
                        self.dispatch(scene)
                        scene.update(.18)
                        assert not actor.grounded, area
                    origin = actor.center
                    self.capture(scene, f'{area}-{airborne}-before')
                    for cast, dx in enumerate((160, -160, 0)):
                        left, bottom, right, top = actor.view_bounds
                        dx = max(left + 10 - origin[0], min(dx, right - 10 - origin[0]))
                        dy = min(100, top - 10 - origin[1])
                        aim = origin[0] + dx, origin[1] + dy
                        pico.SDL_WarpMouseInWindow(pico.window, *window_point(scene, aim))
                        pico.SDL_PumpEvents()
                        before = tuple(level.skill_charges)
                        action = actor.center, actor.state
                        stock = level.cast_charges
                        self.tap(scene, pico.SDLK_r)
                        added = [charge for charge in level.skill_charges if charge not in before]
                        assert len(added) <= 3 and (added or cast), (area, airborne, cast)
                        assert level.cast_charges == stock - bool(added)
                        assert (actor.center, actor.state) == action
                        assert all(charge.level is level for charge in before)
                        previous = origin
                        for charge in added:
                            assert charge.can_activate(previous)
                            x, y = charge.position
                            assert (x - previous[0]) * dx + (y - previous[1]) * dy > 0, (
                                area, origin, aim, level.mode._cursor_world(), previous, charge.position)
                            previous = charge.position
                    for a, b in combinations(level.charges, 2):
                        if a in level.skill_charges or b in level.skill_charges:
                            assert dist(a.position, b.position) >= CAST_SPACING
                    current = tuple(level.skill_charges)
                    if level.cast_charges == 0:
                        self.tap(scene, pico.SDLK_r)
                        assert tuple(level.skill_charges) == current
                    scene.update(.1)
                    self.capture(scene, f'{area}-{airborne}-three-casts')
                    target = next(charge for charge in level.skill_charges if charge.active)
                    event = pico.SDL_Event()
                    event.type = pico.SDL_MOUSEBUTTONDOWN
                    event.button.button = pico.SDL_BUTTON_LEFT
                    event.button.x, event.button.y = window_point(scene, target.position)
                    assert pico.SDL_PushEvent(byref(event)) == 1
                    self.dispatch(scene)
                    assert target.spent and target.level is None
                    assert actor.center == target.position and not actor.grounded
                    self.capture(scene, f'{area}-{airborne}-arrival')
                    print(f'PASS {area} airborne={airborne}: {len(current)} charges, stock {level.cast_charges}, airborne arrival')
                finally:
                    scene.exit()
        self.engine.stop()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--width', type=int, default=1280)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    Engine(args.width, 720).run(AerialChargeSmoke(args.output_dir))
