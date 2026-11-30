"""실제 SDL 창에서 F8 입력·보스전 화면·반복 진입을 확인한다."""
from pathlib import Path
import ctypes

import pico2d.pico2d as pico

from engine import Engine
from game.scene import CharacterScene
from tests.smoke.layered_environment_smoke import read_frame


class BossTestEngine(Engine):
    def __init__(self):
        super().__init__(1280, 720)
        self.entries = 0
        self.frames = 0

    def change_scene(self, scene):
        self.entries += 1
        assert scene.boss_test
        original_update, original_draw = scene.update, scene.draw

        def update(dt):
            original_update(dt)
            self.frames += 1
            assert scene.level.layout.room_at(scene.character.center) == scene.level.boss.room
            if self.frames == 20:
                push_f8()
            if self.frames >= 40:
                assert self.entries == 2
                self.stop()

        def draw():
            original_draw()
            if self.frames == 8:
                read_frame(self.output_size, Path('art/boss-test-hotkey.png'))

        scene.update, scene.draw = update, draw
        super().change_scene(scene)


def push_f8():
    event = pico.SDL_Event()
    event.type = pico.SDL_KEYDOWN
    event.key.keysym.sym = pico.SDLK_F8
    assert pico.SDL_PushEvent(ctypes.byref(event)) == 1


if __name__ == '__main__':
    Path('art').mkdir(exist_ok=True)
    initial = CharacterScene(power_supply=True, story_intro=True)
    enter = initial.enter

    def start(engine):
        enter(engine)
        assert pico.SDL_GetCurrentVideoDriver() == b'windows'
        push_f8()

    initial.enter = start
    app = BossTestEngine()
    app.run(initial)
    assert app.entries == 2 and app.frames == 40
    print('PASS: real SDL F8 from opening, boss room draw and repeated fresh entry')
