"""공통 HUD의 실제 SDL 출력·R 입력·피격·재시작을 표적으로 검사한다."""
import argparse
from pathlib import Path
from unittest.mock import patch

import pico2d.pico2d as pico

from engine import Engine, Scene, poll_events
from game.region_scene import RegionScene
from game.scene import CharacterScene, CAST_COOLDOWN
from tests.smoke.character_smoke import push_key, push_restart
from tests.smoke.layered_environment_smoke import clear_frame, prepare, read_frame


class HudSmoke(Scene):
    def __init__(self, output):
        self.output = output

    def enter(self, engine):
        self.engine = engine

    def capture(self, scene, name):
        clear_frame()
        scene.draw()
        pixels = read_frame(self.engine.output_size, self.output / f'{name}.png')
        if not scene.pause_menu.visible and not scene.map_open and scene.opening is None:
            width = self.engine.output_size[0]
            for index in range(5):
                pixel = pixels[60 * width + 114 + index * 48]
                rgb = tuple((pixel >> shift) & 255 for shift in (0, 8, 16))
                assert rgb == ((108, 222, 248) if index < scene.character.hp else (26, 42, 56)), (name, index, rgb)
        if name == 'training-full':
            self.save_hud()
        pico.SDL_RenderPresent(pico.renderer)
        return pixels

    def save_hud(self, name='hud-only'):
        # 화면을 다시 그리거나 이미지 편집하지 않고 실제 HUD 출력 영역을 읽는다.
        rect = pico.SDL_Rect(12, 12, 352, 104)
        surface = pico.SDL_CreateRGBSurfaceWithFormat(0, rect.w, rect.h, 32, pico.SDL_PIXELFORMAT_RGBA32)
        assert surface
        try:
            assert pico.SDL_RenderReadPixels(pico.renderer, rect, pico.SDL_PIXELFORMAT_RGBA32,
                                            surface.contents.pixels, surface.contents.pitch) == 0
            assert pico.IMG_SavePNG(surface, str(self.output / f'{name}.png').encode('utf-8')) == 0
        finally:
            pico.SDL_FreeSurface(surface)

    @staticmethod
    def dispatch(scene):
        for event in poll_events():
            if event.type == pico.SDL_KEYDOWN and event.key == pico.SDLK_ESCAPE:
                scene.handle_escape()
            elif event.type in (pico.SDL_KEYDOWN, pico.SDL_KEYUP):
                scene.handle_event(event)

    def draw(self):
        for area in ('training', 'power', 'storage', 'cooling'):
            scene = (RegionScene(area) if area in ('storage', 'cooling') else
                     CharacterScene(power_supply=area == 'power'))
            scene.enter(self.engine)
            refs = tuple(scene.level.charge_art.frames[0][0:1])
            try:
                if area != 'cooling':
                    prepare(scene, area)
                scene.character.view_bounds = scene.transform.bounds
                for enemy in scene.level.enemies:
                    enemy.destroy()
                full = self.capture(scene, area + '-full')
                before_images = len(scene.images._images)
                if area == 'training':
                    for frame in range(24):
                        scene.level.update(.05)
                        self.capture(scene, f'fx-{frame:02}')
                for remaining in (2, 1, 0):
                    push_key(pico.SDLK_r)
                    push_key(pico.SDLK_r, pico.SDL_KEYUP)
                    self.dispatch(scene)
                    assert scene.level.cast_charges == remaining, (area, remaining)
                    pixels = self.capture(scene, f'{area}-stock-{remaining}')
                    assert pixels != full
                push_key(pico.SDLK_r)
                push_key(pico.SDLK_r, pico.SDL_KEYUP)
                self.dispatch(scene)
                assert scene.level.cast_charges == 0
                scene.pause_menu.show()
                timer = scene.level._cast_cooldown
                hud_time = scene.level.hud_effects.time
                scene.update(1.)
                assert scene.level._cast_cooldown == timer
                assert scene.level.hud_effects.time == hud_time
                self.capture(scene, area + '-pause')
                scene.pause_menu.hide()
                scene.level.update(CAST_COOLDOWN)
                assert scene.level.cast_charges == 1
                self.capture(scene, area + '-recharged')
                assert scene.character.take_hit(1)
                assert scene.character.hp == 4
                hurt = self.capture(scene, area + '-hurt')
                assert hurt != full
                scene.character.hp = 0
                self.capture(scene, area + '-dead')
                push_restart()
                self.dispatch(scene)
                assert scene.character.hp == 5 and scene.level.cast_charges == 3
                self.capture(scene, area + '-restart')
                assert scene.level.hud_effects.time == 0
                assert not scene.level.hud_effects.hurt
                assert scene.level.hud_effects.battery_flash == 0
                if area == 'training':
                    for enemy in scene.level.enemies:
                        enemy.destroy()
                    for frame in range(75):
                        if frame == 4:
                            scene.level.cast_charge()
                            scene.level.cast_charge()
                        if frame in (12, 22):
                            assert scene.character.take_hit(0)
                        scene.level.update(.15)
                        clear_frame()
                        scene.draw()
                        self.save_hud(f'animation-{frame:02}')
                        pico.SDL_RenderPresent(pico.renderer)
                    assert scene.level.cast_charges == 2
                    assert scene.character.hp == 3
                if area == 'power':
                    scene.map_open = True
                    with patch('game.scene.draw_gameplay_hud') as draw:
                        self.capture(scene, area + '-map')
                        draw.assert_not_called()
                assert len(scene.images._images) == before_images
            finally:
                scene.exit()
            assert all(frame.image.closed for frame in refs)
            print(f'PASS {area}: SDL R x3, empty rejection, pause, refill, HP, restart, image lifetime')
        scene = CharacterScene(power_supply=True, story_intro=True)
        scene.enter(self.engine)
        try:
            with patch('game.scene.draw_gameplay_hud') as draw:
                self.capture(scene, 'opening')
                draw.assert_not_called()
        finally:
            scene.exit()
        self.engine.stop()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--width', type=int, default=1280)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    Engine(args.width, 720).run(HudSmoke(args.output_dir))
