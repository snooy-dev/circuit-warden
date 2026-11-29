"""타이틀·오프닝·네 구역의 실제 로딩 경로와 파일 해시를 확인한다."""
import argparse
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import random
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.environ.update(SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SDL_RENDER_DRIVER='software')
spec = importlib.util.spec_from_file_location('survey', ROOT / 'scripts/survey-levels.py')
survey = importlib.util.module_from_spec(spec)
spec.loader.exec_module(survey)

from game_framework import ImageStore
from game import scene as entry
from game.title import DISPLAY_FONT, MENU_FONT

class Entrypoint:
    def run(self, scene):
        self.scene = scene

class Trace(survey.RoomSurvey):
    def capture(self, scene, area, key, label, variant, scenery):
        survey.clear_frame()
        scene.draw()
        assert scenery.current_room() == key
        self.rows.append((area, key, variant))

    def draw(self):
        entrypoint = Entrypoint()
        with patch.object(sys, 'argv', ['main.py']), patch.object(entry, 'Engine', return_value=entrypoint):
            entry.main()
        title = entrypoint.scene
        for scene in (title, title.new_game()):
            scene.enter(self.engine)
            try:
                survey.clear_frame()
                scene.draw()
                if scene is not title:
                    for dt in (.5, 1.3, .6, 2.55):
                        scene.update(dt)
                        scene.draw()
            finally:
                scene.exit()
        for area in self.areas:
            random.seed(70017)
            self.survey(area)
        self.engine.stop()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--size', nargs=2, type=int, default=entry.DEFAULT_SIZE)
    args = parser.parse_args()
    loaded = {DISPLAY_FONT, MENU_FONT}
    load = ImageStore.load

    def record(store, path):
        result = load(store, path)
        loaded.add(result.path)
        return result

    trace = Trace(None, survey.AREAS)
    with patch.object(ImageStore, 'load', record):
        survey.Engine(*args.size).run(trace)
    rooms = len({(area, key) for area, key, _ in trace.rows})
    assert rooms == 39, rooms
    assets = {path.relative_to(ROOT).as_posix(): sha256(path.read_bytes()).hexdigest()
              for path in sorted(loaded)}
    args.output.write_text(json.dumps({
        'traced_images': [path for path in assets if path.endswith('.png')],
        'traced_asset_sha256': assets,
        'rooms': rooms,
        'views': len(trace.rows),
    }, indent=2) + '\n', encoding='utf-8')
    print(f'Traced {len(assets)} assets in {rooms} rooms at {len(trace.rows)} viewpoints')

if __name__ == '__main__':
    main()
