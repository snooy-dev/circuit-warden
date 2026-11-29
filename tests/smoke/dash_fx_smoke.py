"""실제 SDL에서 승인 대시 효과의 지상·공중·좌우 합성을 캡처한다."""
import argparse
from ctypes import byref
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import pico2d.pico2d as pico
from engine import Engine
from game.scene import CharacterScene, DEFAULT_SIZE
from game.effects import DashEffect


class DashSmoke(CharacterScene):
    def __init__(self, output, airborne, facing):
        super().__init__()
        self.output, self.airborne, self.facing = output, airborne, facing
        self.tick = 0

    def enter(self, engine):
        super().enter(engine)
        for enemy in self.level.enemies:
            enemy.destroy()
        actor = self.character
        actor.facing = self.facing
        if self.airborne:
            actor.y += 200
            actor.jump_phase = 'fall'

    def update(self, dt):
        if self.tick == 3:
            self.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_LSHIFT))
        super().update(1 / 60)
        self.tick += 1
        if self.tick == 15:
            effects = [obj for obj in self.level.objects if isinstance(obj, DashEffect)]
            assert len(effects) == 1
            assert effects[0].facing == self.facing
            assert abs(effects[0].player.elapsed - effects[0].front.elapsed) < 1e-9
        if self.tick == 40:
            assert not any(isinstance(obj, DashEffect) for obj in self.level.objects)
            self.engine.stop()

    def draw(self):
        super().draw()
        if self.tick not in (12, 15, 18, 23):
            return
        width, height = self.engine.output_size
        surface = pico.SDL_CreateRGBSurfaceWithFormat(0, width, height, 32, pico.SDL_PIXELFORMAT_RGBA32)
        try:
            assert pico.SDL_RenderReadPixels(pico.renderer, None, pico.SDL_PIXELFORMAT_RGBA32,
                                             surface.contents.pixels, surface.contents.pitch) == 0
            name = f'{"air" if self.airborne else "ground"}-{self.facing}-{self.tick}.png'
            assert pico.IMG_SavePNG(surface, str(self.output / name).encode('utf-8')) == 0
        finally:
            pico.SDL_FreeSurface(surface)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-dir', type=Path, required=True)
    output = parser.parse_args().output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    for airborne in (False, True):
        for facing in (-1, 1):
            scene = DashSmoke(output, airborne, facing)
            Engine(*DEFAULT_SIZE).run(scene)
            assert scene.engine is None and scene.level.objects == ()
    print('PASS: ground/air left/right, layer clock, expiry, scene cleanup; 16 SDL captures.')
