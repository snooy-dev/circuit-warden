"""시작 연출을 실제 SDL 창에서 재생하거나 20fps PNG로 캡처한다."""

import argparse
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from engine import Engine
from game.scene import CharacterScene, DEFAULT_SIZE
from game.story_intro import HANDOFF_AT
from tests.smoke.layered_environment_smoke import read_frame


CAPTURE_FPS = 20
SIMULATION_FPS = 60


class OpeningCapture(CharacterScene):
    def __init__(self, output_dir):
        super().__init__(power_supply=True, story_intro=True)
        self.output_dir = output_dir
        self.frame = 0

    def update(self, dt):
        # 캡처 시간은 PNG 저장 속도와 무관하게 60Hz 게임 스텝으로 흐른다.
        if self.frame:
            for _ in range(SIMULATION_FPS // CAPTURE_FPS):
                super().update(1 / SIMULATION_FPS)

    def draw(self):
        super().draw()
        read_frame(self.engine.output_size, self.output_dir / f'frame-{self.frame:03}.png')
        self.frame += 1
        if self.frame == round((HANDOFF_AT + 1) * CAPTURE_FPS):
            assert self.opening is None, '캡처가 조작 인계 전에 끝났습니다.'
            self.engine.stop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--play', action='store_true', help='실제 창에서 시작 연출과 조작을 확인')
    parser.add_argument('--native', action='store_true', help='캡처에도 실제 SDL 창 사용')
    parser.add_argument('--output-dir', type=Path, help='캡처 PNG를 저장할 폴더')
    parser.add_argument('--width', type=int, choices=(1280, 1024), default=DEFAULT_SIZE[0])
    args = parser.parse_args()

    if args.play:
        scene = CharacterScene(power_supply=True, story_intro=True)
    else:
        if args.output_dir is None:
            parser.error('캡처에는 --output-dir이 필요합니다.')
        if not args.native:
            os.environ.update(SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy',
                              SDL_RENDER_DRIVER='software')
        args.output_dir.mkdir(parents=True, exist_ok=True)
        scene = OpeningCapture(args.output_dir)
    Engine(args.width, DEFAULT_SIZE[1]).run(scene)
    if not args.play:
        print(f'Saved {scene.frame} frames at {CAPTURE_FPS} fps to {args.output_dir}')


if __name__ == '__main__':
    main()
