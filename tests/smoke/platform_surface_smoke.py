"""실제 발판 PNG의 상면·양끝에 검은 받침이 노출되지 않는지 SDL에서 검사한다."""

from pathlib import Path

from engine import Engine, Scene
from game.environment_platforms import WalkSection, draw_walk_section
from game_framework import WorldTransform, draw_rect
from game_framework.sprites import ImageStore
from tests.smoke.layered_environment_smoke import clear_frame, read_frame


class PlatformSurfaceSmoke(Scene):
    def enter(self, engine):
        self.engine = engine
        self.images = ImageStore(Path(__file__).resolve().parents[2])
        self.image = self.images.load('assets/levels/environment/structure/ledge.png')._borrow()

    def exit(self):
        self.images.close()

    def draw(self):
        samples = 0
        for scale in (1., 1.2, 1.5):
            transform = WorldTransform((0, 0, 800, 600), view_height=600/scale)
            for width, depth, cap in ((60, 26, 24), (220, 36, 35), (370, 76, 35), (480, 180, 19)):
                bounds = (-width/2, -depth, width/2, 0)
                clear_frame()
                draw_rect(transform, bounds, (17, 21, 24), 1.)
                skin = (-width/2, -cap, width/2, 0) if depth == 180 else bounds
                draw_walk_section(skin, WalkSection('terrain', cap),
                                  lambda _: self.image, transform, 1.)
                frame = read_frame(self.engine.output_size)
                # 기존 결함은 실제 충돌 상단과 양끝 안쪽에도 몸체색을 그대로 노출했다.
                for x in (-width/2+8, 0, width/2-8):
                    rows = (-2, -cap/2, skin[1]+2) if x == 0 else (-cap/2,)
                    for y in rows:
                        px, py = transform.point(x, y)
                        rgb = frame[int(py)*800+int(px)] & 0xffffff
                        assert rgb not in (0, 0x181511), (scale, bounds, x, y, hex(rgb))
                        samples += 1
                # 상면 위에는 먼지가 남고, 두꺼운 몸체 때문에 먼지가 확대되지 않는다.
                left, top = transform.point(-width/2, 0)
                right, _ = transform.point(width/2, 0)
                dust = [y for y in range(int(top)-30, int(top))
                        if any(frame[y*800+x] & 0xffffff
                               for x in range(int(left)+1, int(right)-1))]
                assert dust and top-min(dust) <= cap*.27*scale+2, (scale, bounds, dust)
        print(f'PLATFORM SURFACE {samples} metal samples; 12 dust bounds passed')
        self.engine.stop()


if __name__ == '__main__':
    Engine(800, 600).run(PlatformSurfaceSmoke())
