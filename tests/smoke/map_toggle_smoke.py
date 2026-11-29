"""실제 SDL 큐에서 Tab 토글·키 반복·입력 정리를 확인한다."""
from ctypes import byref
from pathlib import Path
import argparse

import pico2d.pico2d as pico

from engine import Engine
from game.scene import CharacterScene


class MapToggleSmoke(CharacterScene):
    def __init__(self, output):
        super().__init__(power_supply=True)
        self.tick = 0
        self.output = output

    def update(self, dt):
        super().update(dt)
        self.tick += 1
        expected = {65: True, 75: True, 85: True, 95: False, 105: False, 115: True, 125: False}
        if self.tick in expected:
            assert self.map_open == expected[self.tick], (self.tick, self.map_open)
        actions = {60: (pico.SDL_KEYDOWN, 0), 70: (pico.SDL_KEYDOWN, 1),
                   80: (pico.SDL_KEYUP, 0), 90: (pico.SDL_KEYDOWN, 0),
                   100: (pico.SDL_KEYUP, 0), 110: (pico.SDL_KEYDOWN, 0)}
        if self.tick in actions:
            kind, repeat = actions[self.tick]
            event = pico.SDL_Event()
            event.type = kind
            event.key.keysym.sym = pico.SDLK_TAB
            event.key.repeat = repeat
            assert pico.SDL_PushEvent(byref(event)) == 1
        if self.tick == 120:
            event = pico.SDL_Event()
            event.type = pico.SDL_WINDOWEVENT
            event.window.event = pico.SDL_WINDOWEVENT_FOCUS_LOST
            assert pico.SDL_PushEvent(byref(event)) == 1
        if self.tick == 130:
            self.engine.stop()

    def draw(self):
        super().draw()
        if self.tick not in (85, 105):
            return
        width, height = self.engine.output_size
        surface = pico.SDL_CreateRGBSurfaceWithFormat(0, width, height, 32, pico.SDL_PIXELFORMAT_RGBA32)
        try:
            assert pico.SDL_RenderReadPixels(pico.renderer, None, pico.SDL_PIXELFORMAT_RGBA32,
                                             surface.contents.pixels, surface.contents.pitch) == 0
            target = self.output / f'warden-map-toggle-{self.tick}.png'
            assert pico.IMG_SavePNG(surface, str(target).encode('utf-8')) == 0
            print(target)
        finally:
            pico.SDL_FreeSurface(surface)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-dir', type=Path, required=True)
    output = parser.parse_args().output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    Engine().run(MapToggleSmoke(output))
    print('PASS: SDL Tab toggle, repeat suppression, key release, focus loss.')
