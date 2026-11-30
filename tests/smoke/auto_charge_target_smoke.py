"""우클릭 예고 대상과 실제 소비 대상의 SDL 화면 확인."""
from pathlib import Path
from types import SimpleNamespace
import pico2d.pico2d as pico
from engine import Engine, Scene
from game.scene import CharacterScene
from tests.smoke.layered_environment_smoke import clear_frame, read_frame

class Preview(Scene):
    def enter(self, engine):
        self.engine = engine
    def draw(self):
        scene = CharacterScene()
        scene.enter(self.engine)
        out = Path('docs/figures/gameplay-hud/auto-target')
        out.mkdir(parents=True, exist_ok=True)
        try:
            for enemy in scene.level.enemies:
                enemy.destroy()
            scene.character.view_bounds = scene.transform.bounds
            x, y = scene.character.center
            for i, charge in enumerate(scene.level.charges):
                charge.position = (x + 100 + i * 65, y + 70)
            scene.level.update(.2)
            target = scene.level.mode.automatic_target
            assert target is not None
            for name in ('before', 'after'):
                clear_frame()
                scene.draw()
                read_frame(self.engine.output_size, out / (name + '.png'))
                pico.SDL_RenderPresent(pico.renderer)
                if name == 'before':
                    assert scene.level.automatic_charge_target is target
                    scene.handle_event(SimpleNamespace(type=pico.SDL_MOUSEBUTTONDOWN,
                                                       button=pico.SDL_BUTTON_RIGHT, x=0, y=0))
                    assert target.spent
                    assert scene.level.mode.automatic_target is not target
                    scene.level.update(.2)
            print('PASS: displayed target consumed by RMB; next target updated')
        finally:
            scene.exit()
        self.engine.stop()

if __name__ == '__main__':
    Engine(1280,720).run(Preview())
