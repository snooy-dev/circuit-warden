"""실제 SDL 입력으로 고정 접점 제거와 남는 점프·전하 이동을 확인한다."""
from ctypes import byref
from pathlib import Path
import argparse

import pico2d.pico2d as pico
from engine import Engine
from game.character import BODY_HEIGHT
from game.scene import DEFAULT_SIZE
from tests.smoke.character_smoke import push_key
from tests.smoke.power_supply_smoke import PowerSupplySmoke


class VerifyRemovedContacts(PowerSupplySmoke):
    def place(self, center):
        actor = self.character
        actor.x, actor.y = center[0], center[1] - BODY_HEIGHT / 2
        actor.velocity_y = 0.0
        self.active_room = None
        self._follow_camera(0, actor.x)
        actor.view_bounds = self.transform.bounds

    def exercise(self):
        driver = pico.SDL_GetCurrentVideoDriver()
        assert driver and driver not in (b'dummy', b'offscreen'), driver
        print('real SDL driver:', driver, self.engine.output_size, flush=True)
        self.level.finish_power_entry()
        for enemy in tuple(self.level.enemies):
            enemy.destroy()

        actor = self.character
        self.place(self.layout.stations['pickup'][1])
        assert actor.grounded
        yield from self.tap(pico.SDLK_w)
        assert actor.induction_jump
        assert self.layout.notice == 'WINDING CORE  /  SPACE IN AIR'
        yield from self.shot('pickup')

        for room, x, y in (
            ('intake', 2000, 1758.5), ('breaker', 5560, 1038.5),
            ('spindle', 470, 3062.5), ('archive', 1910, 2446.5),
            ('core', 8380, 1912.5), ('crown', 8510, 922.5),
        ):
            center = self.layout._point(x, y)
            self.place(center)
            assert actor.center == center
            assert self.active_room == room, (self.active_room, room)
            assert self.layout.interaction_hint(actor) is None
            assert actor.induction_jump
            self.w_sample = (room, center)
            yield from self.tap(pico.SDLK_w)
            assert self.w_sample is None
            assert self.active_room == room
            yield from self.shot(room)
            print('PASS', room, 'no interaction hint or W movement', flush=True)

        yield from self.tap(pico.SDLK_TAB)
        assert self.map_open
        yield from self.shot('map')
        yield from self.tap(pico.SDLK_TAB)

        x, y = self.layout.player_start
        self.place((x, y + BODY_HEIGHT / 2))
        assert actor.grounded
        push_key(pico.SDLK_SPACE)
        yield from self.wait_until(lambda: actor.y > y + 40, expected='first jump')
        push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
        yield 0
        push_key(pico.SDLK_SPACE)
        yield from self.wait_until(lambda: actor.induction_spent, expected='extra jump')
        assert actor.velocity_y > 0
        push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
        yield from self.shot('extra-jump')
        print('PASS Space extra jump from acquired winding core', flush=True)

        charge = self.level.charges[0]
        self.place((x, y + BODY_HEIGHT / 2))
        charge.position = x + 130, y + BODY_HEIGHT / 2 + 40
        yield from self.wait_until(lambda: charge.active, expected='nearby charge activation')
        assert self.engine.window_size == self.engine.output_size
        mouse_x, mouse_y = self.transform.point(*charge.position)
        event = pico.SDL_Event()
        event.type = pico.SDL_MOUSEBUTTONDOWN
        event.button.button = pico.SDL_BUTTON_LEFT
        event.button.x, event.button.y = round(mouse_x), round(mouse_y)
        self.click_target = charge.position
        assert pico.SDL_PushEvent(byref(event)) == 1
        yield from self.wait_until(lambda: charge.spent, expected='left-click charge teleport')
        assert self.click_target is None
        yield from self.shot('charge-click')
        print('PASS left-click charge teleport', flush=True)

    def handle_event(self, event):
        sample = getattr(self, 'w_sample', None)
        if sample and event.type == pico.SDL_KEYDOWN and event.key == pico.SDLK_w:
            before = self.active_room, self.character.center
            assert before == sample, (before, sample)
            super().handle_event(event)
            assert (self.active_room, self.character.center) == before
            self.w_sample = None
            return
        super().handle_event(event)
        if getattr(self, 'click_target', None) and event.type == pico.SDL_MOUSEBUTTONDOWN:
            assert self.character.center == self.click_target
            self.click_target = None


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    scene = VerifyRemovedContacts(args.output_dir)
    Engine(*DEFAULT_SIZE).run(scene)
    assert scene.passed
