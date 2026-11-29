"""전체 방의 접지 가능한 시점을 순회하고 배치 목록·실제 SDL 화면을 저장한다."""

import argparse
import csv
import json
from dataclasses import asdict
import os
from pathlib import Path
import random
import sys

if __name__ == '__main__' and '--native' not in sys.argv:
    os.environ.update(SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SDL_RENDER_DRIVER='software')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from engine import Engine, Scene
from game.character import BODY_HEIGHT
from game.environment_compositions import COVERS, HANGERS
from game.environment_dust import deposits
from game.region_scene import RegionScene
from game.scene import CharacterScene, DEFAULT_SIZE
from game.training_map import TrainingMap
from tests.smoke.layered_environment_smoke import clear_frame, prepare, read_frame


AREAS = ('power', 'storage', 'cooling', 'training')
TRAINING_LABELS = {'left': 'T01', 'center': 'T02', 'right': 'T03'}


def scene_for(area):
    if area in ('storage', 'cooling'):
        return RegionScene(area)
    return CharacterScene(power_supply=area == 'power')


def grounded_candidates(room, colliders, scene, room_at):
    left, bottom, right, top = room
    actor = scene.character
    for a, _, c, y in colliders:
        lo, hi = max(a + 32, left + 32), min(c - 32, right - 32)
        if lo > hi or y < bottom or y + BODY_HEIGHT + 5 > top:
            continue
        for step in range(9):
            x = lo + (hi - lo) * step / 8
            if not room_at((x, y + BODY_HEIGHT / 2)):
                continue
            actor.x, actor.y = x, y
            if not actor.grounded:
                continue
            if any(a1 < x + 25 and c1 > x - 25 and b1 < y + BODY_HEIGHT and d1 > y + 1
                   for a1, b1, c1, d1 in colliders):
                continue
            yield (x, y)


def camera(scene, area, room, point):
    left, bottom, right, top = room
    x, y = point
    if area == 'training':
        left, bottom, right, top = scene.level.world_bounds
    viewport_width, viewport_height = scene.transform.viewport[2:]
    half_width = min((right - left) / 2, scene.view_height * viewport_width / viewport_height / 2)
    half_height = min((top - bottom) / 2, scene.view_height / 2)
    if area == 'training':
        target_y = 0
    elif area == 'power' and scene.level.layout.start_room == scene.level.layout.room_at((x, y + BODY_HEIGHT / 2)):
        layout = scene.level.layout
        target_y = max(layout.start_camera_y, y) + min(0, y - layout.player_start[1])
    else:
        target_y = y + BODY_HEIGHT / 2
    camera_x = min(max(x, left + half_width), right - half_width)
    camera_y = min(max(target_y, bottom + half_height), top - half_height)
    if area == 'power':
        # 실제 추적 카메라도 방 끝에서는 몸통과 착지면에 24의 여유를 남긴다.
        view_half_width = scene.view_height * viewport_width / viewport_height / 2
        body_l, feet, body_r, head = scene.character.body.bounds
        camera_x = min(max(camera_x, x+body_r+24-view_half_width), x+body_l-24+view_half_width)
        camera_y = min(max(camera_y, y+head+24-scene.view_height/2), y+feet-24+scene.view_height/2)
    return camera_x, camera_y


def placements(scene, area, room, candidates):
    left, bottom, right, top = room
    width, height = right - left, top - bottom
    focus_x = (left + right) / 2
    focus_y = bottom + height * .33
    locations = [(point, camera(scene, area, room, point)) for point in candidates]
    primary = min(locations, key=lambda pair: abs(pair[0][0] - focus_x) / width +
                  abs(pair[0][1] - focus_y) / height)
    alternate = max(locations, key=lambda pair: abs(pair[1][0] - primary[1][0]) +
                    abs(pair[1][1] - primary[1][1]))
    yield 'main', primary
    if alternate[1] != primary[1]:
        yield 'alt', alternate


class RoomSurvey(Scene):
    def __init__(self, output_dir, areas):
        self.output_dir = output_dir
        self.areas = areas
        self.rows = []
        self.inventory = []

    def enter(self, engine):
        self.engine = engine

    def capture(self, scene, area, key, label, variant, scenery):
        clear_frame()
        scene.draw()
        filename = f'{area}-{key}-{variant}.png'
        read_frame(self.engine.output_size, self.output_dir / filename)
        assert scenery.current_room() == key, (area, key, scenery.current_room())
        self.rows.append((area, key, label, variant, *scene.camera_center,
                          scene.character.x, scene.character.y, filename))

    def survey(self, area):
        scene = scene_for(area)
        scene.enter(self.engine)
        try:
            if area == 'power':
                scene.level.finish_power_entry()
                layout = scene.level.layout
                scenery = layout.scenery
                colliders = [collider.bounds for collider in layout.colliders]
                room_at = layout.room_at
            elif area == 'training':
                layout = next(obj for obj in scene.level.objects if isinstance(obj, TrainingMap))
                scenery = layout.scenery
                colliders = [collider.bounds for collider in layout.colliders]
                room_at = lambda point: 'left' if point[0] < -640 else 'right' if point[0] >= 640 else 'center'
            else:
                layout = scene.level.layout
                scenery = layout.scenery
                room_at = layout.room_at
            for key, room in scenery.rooms.items():
                if area in ('storage', 'cooling'):
                    scene.level.enter_room(key)
                    colliders = layout.room.terrain
                    label = f'{key} {layout.room.name}'
                elif area == 'power':
                    label = layout.room_names[key]
                else:
                    label = f'{TRAINING_LABELS[key]} {key}'
                candidates = set(grounded_candidates(room, colliders, scene,
                                                     lambda point: room_at(point) == key))
                if not candidates:
                    raise ValueError((area, key, room))
                scene.character.x, scene.character.y = sorted(candidates)[0]
                if area == 'power':
                    layout._last_room = key
                visible_solids = scenery.terrain() if callable(scenery.terrain) else scenery.terrain
                visible_solids = tuple(getattr(c, 'bounds', c) for c in visible_solids)
                entry = {'area': area, 'room': key, 'name': label, 'bounds': room,
                         'composition': asdict(scenery.compositions[key]),
                         'cover': COVERS.get((area,key)), 'hanger': HANGERS.get((area,key)),
                         'solids': [rect for rect in colliders if rect[0] < room[2] and rect[2] > room[0]
                                    and rect[1] < room[3] and rect[3] > room[1]],
                         'deposits': deposits(area,key,room,visible_solids,
                                    tuple(scenery.ceiling_faces.get(key,())),
                                    tuple(scenery.platform_footprints.get(key,()))),
                         'charge_centers': [c.position for c in scene.level.charges
                                            if room_at(c.position) == key],
                         'enemies': [{'kind': type(e).__name__, 'position': (e.x,e.y),
                                      'x_limits': e.x_limits} for e in scene.level.enemies
                                     if room_at((e.x,e.y+20)) == key]}
                if area == 'power':
                    entry['stations'] = [{'definition': info, 'world_center': point}
                                         for info, point in layout.stations.values() if room_at(point) == key]
                    entry['devices'] = [(kind, rect) for kind, rect in layout.devices
                                        if rect[0] < room[2] and rect[2] > room[0]
                                        and rect[1] < room[3] and rect[3] > room[1]]
                    entry['openings'] = scenery.openings[key]
                    entry['passages'] = [{'neighbor': second if first == key else first,
                                          'kind': kind, 'bounds': layout.passage_bounds[first,second]}
                                         for first,second,kind,*_ in layout.passages if key in (first,second)]
                    entry['busbar'] = layout.busbar if key == 'sump' else None
                    entry['closed_shutters'] = [rect for rect in layout.closed_shutters
                                                if rect[0] < room[2] and rect[2] > room[0]
                                                and rect[1] < room[3] and rect[3] > room[1]]
                elif area in ('storage','cooling'):
                    entry['exits'] = layout.room.exits
                    entry['closed_shutters'] = layout.closed_shutters
                mouths = layout.mouths if area in ('storage','cooling') else scene.level.service_mouths()
                entry['service_mouths'] = [asdict(m) for m in mouths]
                self.inventory.append(entry)
                views = list(placements(scene, area, room, sorted(candidates)))
                seen = {(round(c[0]/240),round(c[1]/150)) for _,(_,c) in views}
                for point in sorted(candidates):
                    center = camera(scene,area,room,point)
                    cell = (round(center[0]/240),round(center[1]/150))
                    if cell not in seen:
                        seen.add(cell)
                        views.append((f'sweep{len(views):02}',(point,center)))
                for variant, (point, center) in views:
                    scene.character.x, scene.character.y = point
                    scene.active_room = key
                    scene.camera_center = center
                    scene.character.view_bounds = scene.transform.bounds
                    self.capture(scene, area, key, label, variant, scenery)
        finally:
            scene.exit()

    def draw(self):
        # S02 matches a freshly entered layered_environment_smoke scene.
        if 'storage' in self.areas:
            random.seed(70017)
            scene = scene_for('storage')
            scene.enter(self.engine)
            try:
                scenery = prepare(scene, 'storage')
                self.capture(scene, 'storage', 'S02', 'S02 축 바깥창', 'smoke', scenery)
            finally:
                scene.exit()
        for area in self.areas:
            random.seed(70017)
            self.survey(area)
        expected = {'power': 20, 'storage': 8, 'cooling': 8, 'training': 3}
        room_count = sum(expected[area] for area in self.areas)
        assert sum(row[3] == 'main' for row in self.rows) == room_count
        with (self.output_dir / 'captures.csv').open('w', encoding='utf-8-sig', newline='') as file:
            writer = csv.writer(file)
            writer.writerow(('area', 'room', 'label', 'variant', 'camera x', 'camera y',
                             'actor x', 'actor y', 'file'))
            writer.writerows(self.rows)
        (self.output_dir/'inventory.json').write_text(json.dumps(self.inventory,ensure_ascii=False,indent=2),encoding='utf-8')
        print(f'Captured {len(self.rows)} SDL frames including {room_count} primary room views')
        self.engine.stop()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--native',action='store_true',help='실제 SDL 창에서 같은 전체 방 검사를 실행')
    parser.add_argument('output_dir', type=Path)
    parser.add_argument('--areas', nargs='+', choices=AREAS, default=AREAS)
    parser.add_argument('--size', nargs=2, type=int, default=DEFAULT_SIZE)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    Engine(*args.size).run(RoomSurvey(args.output_dir, args.areas))
