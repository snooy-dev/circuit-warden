"""네 플레이 장면의 SDL 출력에서 층별 가시성과 실제 시차를 측정한다."""

import argparse
from ctypes import string_at
from pathlib import Path

import pico2d.pico2d as pico
import game.layered_environment as environment

from engine import Engine, Scene
from engine.rendering.drawing import _sdl
from game.region_scene import RegionScene
from game.scene import CharacterScene, DEFAULT_SIZE
from game.training_map import TrainingMap


LAYERS = tuple(environment.ORDER)
CAMERA_STEP = 100


def read_frame(size, path=None):
    width, height = size
    surface = pico.SDL_CreateRGBSurfaceWithFormat(0, width, height, 32, pico.SDL_PIXELFORMAT_RGBA32)
    if not surface:
        raise RuntimeError(pico.SDL_GetError())
    try:
        raw = surface.contents
        _sdl(pico.SDL_RenderReadPixels(pico.renderer, None, pico.SDL_PIXELFORMAT_RGBA32,
                                       raw.pixels, raw.pitch))
        if path is not None:
            _sdl(pico.IMG_SavePNG(surface, str(path).encode('utf-8')))
        assert raw.pitch == width * 4
        return memoryview(string_at(raw.pixels, raw.pitch * height)).cast('I')
    finally:
        pico.SDL_FreeSurface(surface)


def clear_frame():
    _sdl(pico.SDL_SetRenderDrawColor(pico.renderer, 0, 0, 0, 255))
    _sdl(pico.SDL_RenderClear(pico.renderer))


def measured_shift(first, second, size, scale, camera_step=CAMERA_STEP):
    """서로 다른 색의 수평 경계만 추적해 빈 배경 픽셀의 영향을 없앤다."""
    width, height = size
    limit = round(camera_step * scale * 1.4)
    samples = [i for y in range(1, height - 1, 2)
               for i in range(y * width + limit + 2, (y + 1) * width - 1, 3)
               if first[i] != first[i - 1]]
    assert len(samples) >= 12, f'추적할 경계 부족: {len(samples)}'
    scores = [sum(first[i] == second[i - dx] and first[i - 1] == second[i - dx - 1]
                  for i in samples) for dx in range(limit + 1)]
    dx = max(range(len(scores)), key=scores.__getitem__)
    assert scores[dx] >= .40 * len(samples), (dx, scores[dx], len(samples))
    return dx


def prepare(scene, area):
    actor = scene.character
    if area == 'power':
        scene.level.finish_power_entry()
        layout = scene.level.layout
        # 수직 경로가 양 모서리를 쓰는 변압기 방 대신 흡기 입구에서 여섯 층을 본다.
        actor.x, actor.y = layout.player_start
        scene._follow_camera(0, actor.x)
        return layout.scenery
    if area == 'training':
        return next(obj.scenery for obj in scene.level.objects if isinstance(obj, TrainingMap))
    if area == 'storage':
        scene.level.enter_room('S02', 'S01')
        actor.x, actor.y = 1160, 287
    else:
        scene.level.enter_room('C03', 'C02')
        actor.x, actor.y = 806, 570
        assert actor.grounded and actor.can_place_center(actor.center)
    scene._follow_camera(0, actor.x)
    actor.view_bounds = scene.transform.bounds
    return scene.level.layout.scenery


class LayerSmoke(Scene):
    def __init__(self, output_dir):
        self.output_dir = output_dir

    def enter(self, engine):
        self.engine = engine

    def capture(self, name):
        path = self.output_dir / (name + '.png') if self.output_dir else None
        return read_frame(self.engine.output_size, path)

    def draw(self):
        for area in ('power', 'storage', 'cooling', 'training'):
            scene = (RegionScene(area) if area in ('storage', 'cooling')
                     else CharacterScene(power_supply=area == 'power'))
            scene.enter(self.engine)
            try:
                clear_frame()
                scene.draw()
                self.capture(area + '-entry')
                scenery = prepare(scene, area)
                self.verify(scene, scenery, area)
            finally:
                scene.exit()
        self.engine.stop()

    def verify(self, scene, scenery, area):
        cx, cy = scene.camera_center
        # 1.2배 정비대에서도 각 층의 이동이 출력 정수 픽셀이 되게 한다.
        camera_step = 125 if area == 'training' else CAMERA_STEP
        try:
            clear_frame()
            scene.draw()
            composed = self.capture(area + '-composite')
            focus = environment.soften_backdrop
            try:
                environment.soften_backdrop = lambda buffer, radius: None
                clear_frame()
                scene.draw()
                sharp = read_frame(self.engine.output_size)
            finally:
                environment.soften_backdrop = focus
            changed = sum(a != b for a, b in zip(composed, sharp))
            cyan = [i for i, color in enumerate(sharp)
                    if (color & 255) < 24 and ((color >> 8) & 255) > 75 and ((color >> 16) & 255) > 100]
            stable = sum(composed[i] == sharp[i] for i in cyan)
            assert changed > 1000 and len(cyan) > 30, (area, changed, len(cyan))
            assert stable >= len(cyan)*.98, (area, '플레이 요소 초점 보존', stable, len(cyan))
            print(f'{area} focus: {changed} backdrop pixels changed, {stable}/{len(cyan)} cyan pixels preserved', flush=True)
            shifts = []
            for layer, item in zip(LAYERS, scenery.items, strict=True):
                # 높은 경로를 비우기 위해 정비대 양 끝의 전경 케이블을 모두 뺐다.
                if area == 'training' and layer == 'front':
                    for room in scenery.rooms.values():
                        scene.camera_center = (room[0] + room[2]) / 2, cy
                        clear_frame()
                        empty = read_frame(self.engine.output_size)
                        item.drawable(scene.transform, 1.)
                        assert empty == read_frame(self.engine.output_size), (area, layer, room)
                    scene.camera_center = cx, cy
                    continue
                scenery.visible_layers.remove(layer)
                clear_frame()
                scene.draw()
                hidden = read_frame(self.engine.output_size)
                changed = sum(left != right for left, right in zip(composed, hidden))
                assert changed >= 100, (area, layer, '합성에 기여한 픽셀', changed)
                scenery.visible_layers.add(layer)

                clear_frame()
                item.drawable(scene.transform, 1.)
                before = self.capture(f'{area}-{layer}')
                scene.camera_center = cx + camera_step, cy
                clear_frame()
                item.drawable(scene.transform, 1.)
                after = read_frame(self.engine.output_size)
                shift = measured_shift(before, after, self.engine.output_size, scene.transform.scale, camera_step)
                scene.camera_center = cx, cy
                shifts.append(shift)
                print(f'{area} {layer}: {changed} visible pixels, {shift}px displacement', flush=True)
            far, mid, near, backing, terrain = shifts[:5]
            pixel_step = camera_step * scene.transform.scale
            assert 0 < far < mid < near < backing < terrain and abs(terrain - pixel_step) <= 2, (area, shifts)
            if area != 'training':
                assert shifts[5] > terrain, (area, shifts)
        finally:
            scenery.visible_layers.update(LAYERS)
            scene.camera_center = cx, cy


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path)
    args = parser.parse_args()
    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=True)
    Engine(*DEFAULT_SIZE).run(LayerSmoke(args.output_dir))
