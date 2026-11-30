"""실제 SDL의 비네팅 합성·중앙 보존·UI 순서·자원 수명을 검사한다."""
import argparse
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack

from engine import Engine, Scene
from game import scene as scene_module
from game.region_scene import RegionScene
from game.scene import CharacterScene
from tests.smoke.layered_environment_smoke import clear_frame, prepare, read_frame


class VignetteSmoke(Scene):
    def __init__(self, output):
        self.output = output

    def enter(self, engine):
        self.engine = engine

    def draw(self):
        width, height = self.engine.output_size
        for area in ('training', 'power', 'storage', 'cooling', 'opening'):
            scene = (RegionScene(area) if area in ('storage', 'cooling') else
                     CharacterScene(power_supply=area != 'training', story_intro=area == 'opening'))
            scene.enter(self.engine)
            ref = scene.vignette
            try:
                if area not in ('opening', 'cooling'):
                    prepare(scene, area)
                def capture(label):
                    clear_frame()
                    scene.draw()
                    return read_frame((width, height), self.output / f'{area}-{label}.png')
                with patch.object(scene_module, 'draw_image'):
                    before = capture('before')
                image_count = len(scene.images._images)
                after = capture('after')
                center = [y * width + x for y in range(height * 4 // 10, height * 6 // 10, 3)
                          for x in range(width * 4 // 10, width * 6 // 10, 3)]
                assert all(before[i] == after[i] for i in center), area
                def luminance(pixel):
                    return sum((pixel >> shift) & 255 for shift in (0, 8, 16))
                edge = [y * width + x for y in range(height // 5, height * 4 // 5, 4)
                        for x in (*range(0, width // 8, 4), *range(width * 7 // 8, width, 4))]
                visible = [i for i in edge if luminance(before[i]) > 30]
                assert len(visible) > 20, (area, len(visible))
                assert sum(luminance(after[i]) for i in visible) < .9 * sum(luminance(before[i]) for i in visible), area
                assert len(scene.images._images) == image_count
                order = []
                real_draw = scene_module.draw_image
                def mask(*args, **kwargs):
                    order.append('mask')
                    assert args[1] == (0, 0, width, height)
                    return real_draw(*args, **kwargs)
                real_ui = scene.renderer.draw_ui
                def marker(*args):
                    order.append('ui')
                    return real_ui(*args)
                with ExitStack() as stack:
                    stack.enter_context(patch.object(scene_module, 'draw_image', side_effect=mask))
                    stack.enter_context(patch.object(scene.renderer, 'draw_ui', side_effect=marker))
                    if area == 'power':
                        scene.map_open = True
                        real_map = scene.level.layout.draw_map
                        def draw_map(*args):
                            order.append('map')
                            return real_map(*args)
                        stack.enter_context(patch.object(scene.level.layout, 'draw_map', side_effect=draw_map))
                    scene.level.impact_shake.trigger(hurt=True)
                    scene.pause_menu.show()
                    capture('menu')
                assert order[0] == 'mask' and 'ui' in order[1:], (area, order)
                if area == 'power':
                    assert order.index('mask') < order.index('map') < order.index('ui')
                assert scene.vignette is ref
            finally:
                scene.exit()
            assert ref.closed, area
            print(f'PASS {area}: center preserved, edges darkened, UI follows mask, texture closed')
        self.engine.stop()

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--size', type=int, nargs=2, default=(1280, 720))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    Engine(*args.size).run(VignetteSmoke(args.output_dir))
