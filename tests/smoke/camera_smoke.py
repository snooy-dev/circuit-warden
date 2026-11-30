"""실제 SDL 창에서 벽 옆의 제자리 점프와 방 전환의 연속 프레임을 기록한다."""

import argparse
import json
from math import dist
from pathlib import Path
from time import monotonic

import pico2d.pico2d as pico

from engine import Engine
from game.character import BODY_HEIGHT, SPEED
from game.region_scene import RegionScene
from game.room_camera import clamp_camera
from game.scene import CharacterScene
from tests.smoke.character_smoke import push_quit, push_key


WALL_JUMPS = {
    'needle-jump': ('needle', 5912, 162, 286),
    'intake-jump': ('intake', -5188, 44, 216),
    'rift-door-jump': ('rift', -4350, 44, 200),
    'rift-shaft-jump': ('rift', -4152, -520, -400),
}
CASES = (*WALL_JUMPS, 'power-horizontal', 'power-vertical', 'region-horizontal', 'gauge-horizontal', 'power-up', 'rift-upper-drop', 'rift-lower-drop')
SIZES = ((1280, 720), (1024, 720))


class CameraCapture:
    def __init__(self, case, size, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.case = case
        self.size = size
        self.elapsed = self.dt = 0.0
        self.segment = None
        self.frames = []
        self.surfaces = []
        self.finished = False

    def enter(self, engine):
        super().enter(engine)
        self.driver = pico.SDL_GetCurrentVideoDriver().decode()
        assert self.driver not in ('dummy', 'offscreen'), self.driver
        assert pico.SDL_GetWindowFlags(pico.window) & pico.SDL_WINDOW_SHOWN
        assert engine.window_size == self.size, engine.window_size
        self.output_size = engine.output_size
        self.started = monotonic()
        if self.level.power_supply:
            self.level.finish_power_entry()
        self.drawn_rooms = set()
        scenery = self.level.layout.scenery
        draw_room = scenery._draw_room

        def record_room(layer, key, transform, opacity):
            self.drawn_rooms.add(key)
            draw_room(layer, key, transform, opacity)

        scenery._draw_room = record_room
        scenarios = {
            'power-horizontal': self.power_horizontal,
            'power-vertical': self.power_vertical,
            'region-horizontal': self.region_horizontal,
            'gauge-horizontal': self.gauge_horizontal,
            'power-up': self.power_up,
            'rift-upper-drop': self.rift_drop,
            'rift-lower-drop': self.rift_drop,
        }
        scenario = self.wall_jump if self.case in WALL_JUMPS else scenarios[self.case]
        self.steps = scenario()

    def place_player(self, x, feet):
        actor = self.character
        actor.arrive_at_charge((x, feet + BODY_HEIGHT / 2))
        self.active_room = None
        self._follow_camera(0, x)
        actor.view_bounds = self.transform.bounds

    def update(self, dt):
        assert monotonic() - self.started < 25, (self.case, self.active_room)
        super().update(dt)
        self.elapsed += dt
        self.dt = dt

    def draw(self):
        self.drawn_rooms.clear()
        super().draw()
        if self.segment is not None:
            self.capture()
        if not self.finished:
            try:
                next(self.steps)
            except StopIteration:
                self.finished = True
                push_quit()

    def capture(self):
        actor = self.character
        transform = self.transform
        width, height = self.engine.output_size
        surface = pico.SDL_CreateRGBSurfaceWithFormat(0, width, height, 32, pico.SDL_PIXELFORMAT_RGBA32)
        assert surface
        self.surfaces.append(surface)
        assert pico.SDL_RenderReadPixels(pico.renderer, None, pico.SDL_PIXELFORMAT_RGBA32,
                                         surface.contents.pixels, surface.contents.pitch) == 0
        center = transform.point(*actor.center)
        feet = transform.point(actor.x, actor.y)
        vx, vy, vw, vh = transform.viewport
        view_margin = min(center[0]-vx, vx+vw-center[0], center[1]-vy, vy+vh-feet[1])
        assert self.drawn_rooms == {self.active_room}, (self.active_room, self.drawn_rooms)
        self.frames.append(dict(frame=len(self.frames), segment=self.segment, dt=self.dt,
                                room=self.active_room, camera=self.camera_center, target=self.camera_rig.target,
                                drawn_rooms=sorted(self.drawn_rooms),
                                camera_velocity=self.camera_rig.velocity, actor=(actor.x, actor.y),
                                actor_center_px=center, actor_feet_px=feet, view_margin=view_margin,
                                grounded=actor.grounded))

    def until(self, condition, label, timeout=3):
        deadline = self.elapsed + timeout
        while not condition():
            assert self.elapsed < deadline, (label, self.active_room, self.character.center)
            yield

    def settle(self, seconds=.20):
        deadline = self.elapsed + seconds
        yield from self.until(lambda: self.elapsed >= deadline, '카메라 추적')

    def wall_jump(self):
        room, x, feet, ledge = WALL_JUMPS[self.case]
        if self.case == 'rift-shaft-jump':
            for enemy in tuple(self.level.enemies):
                enemy.destroy()
        self.place_player(x, feet)
        actor = self.character
        assert actor.grounded and self.active_room == room
        self.segment = 'jump'
        yield
        push_key(pico.SDLK_SPACE)
        yield from self.until(lambda: not actor.grounded, '이륙')
        yield from self.until(lambda: actor.center[1] > ledge + 1, '단면 높이 통과')
        yield from self.until(lambda: actor.grounded, '착지')
        push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
        assert abs(actor.y - feet) < 1e-6 and actor.x == x
        yield from self.settle(.10)
        assert all(frame['room'] == room for frame in self.frames)
        xs = [frame['camera'][0] for frame in self.frames]
        assert max(xs) - min(xs) <= 1, (room, min(xs), max(xs))

    def cross(self, destination, side, label):
        actor = self.character
        assert actor.grounded
        self.segment = label
        yield
        key = pico.SDLK_d if side > 0 else pico.SDLK_a
        deadline = self.elapsed + 3
        while self.active_room != destination:
            assert self.elapsed < deadline, (label, self.active_room, actor.center)
            # 창 포커스 변경이 눌림을 지워도 자동 보행 입력은 계속 유지한다.
            push_key(key)
            yield
        push_key(key, pico.SDL_KEYUP)
        assert actor.grounded
        yield from self.settle(.20)

    def power_horizontal(self):
        layout = self.level.layout
        gate = next(g for g in layout.exit_views['intake'] if g.destination == 'rift')
        self.place_player(gate.edge-450*gate.side, gate.low)
        assert self.active_room == 'intake'
        yield from self.cross('rift', gate.side, 'intake-to-rift')
        yield from self.cross('intake', -gate.side, 'rift-to-intake')
        actor = self.character
        assert abs(actor.y - gate.low) < 1e-6
        approach = [frame['camera'] for frame in self.frames
                    if frame['segment'] == 'intake-to-rift' and frame['room'] == 'intake']
        assert len(set(approach)) == 1, approach
        for a, b in adjacent_frames(self.frames):
            assert abs(a['actor'][0] - b['actor'][0]) <= SPEED * b['dt'] + 1e-5, (a, b)

    def gauge_horizontal(self):
        layout = self.level.layout
        # 이동·카메라 검사는 전투 피격과 분리한다.
        for enemy in tuple(self.level.enemies):
            enemy.destroy()
        layout.power_restored = layout.hatch_released = True
        layout.defeat_boss()
        gate = next(g for g in layout.exit_views['gauge'] if g.destination == 'core')
        self.place_player(gate.edge - 450, gate.low)
        assert self.active_room == 'gauge'
        yield from self.cross('core', 1, 'gauge-to-core')
        yield from self.cross('gauge', -1, 'core-to-gauge')
        approach = [frame['camera'] for frame in self.frames
                    if frame['segment'] == 'gauge-to-core' and frame['room'] == 'gauge']
        assert len(set(approach)) == 1, approach

    def power_vertical(self):
        layout = self.level.layout
        gate = next(g for g in layout.exit_views['rift'] if g.destination == 'catch')
        x = (gate.low + gate.high) / 2
        self.place_player(x, gate.edge - 160*gate.side - BODY_HEIGHT/2)
        assert self.active_room == 'rift' and not self.character.grounded
        # 지면 이동이 필요 없는 낙하 검증을 위해 샤프트 내 하강을 초기 상태로 둔다.
        self.character.velocity_y = -160
        self.segment = 'rift-to-catch'
        yield from self.until(lambda: self.active_room == 'catch', '하강 전환')
        yield from self.until(lambda: self.character.grounded, '샤프트 밑 착지')
        assert self.character.x == x
        yield from self.settle(.18)
        for a, b in adjacent_frames(self.frames):
            if a['room'] != b['room']:
                self.assert_continuous_fall(a, b)

    def rift_drop(self):
        for enemy in tuple(self.level.enemies):
            enemy.destroy()
        feet, landing = (-68, -180) if self.case == 'rift-upper-drop' else (-520, -656)
        self.place_player(-4152, feet)
        assert self.active_room == 'rift' and self.character.grounded
        self.segment = self.case
        yield
        deadline = self.elapsed + 1
        while self.elapsed < deadline:
            push_key(pico.SDLK_a)
            yield
        push_key(pico.SDLK_a, pico.SDL_KEYUP)
        yield from self.until(lambda: self.character.grounded, '샤프트 아래 발판 착지')
        assert self.active_room == 'rift' and abs(self.character.y-landing) < .01
        yield from self.settle(.5)
        assert all(f['room'] == 'rift' for f in self.frames)

    def power_up(self):
        layout = self.level.layout
        for enemy in tuple(self.level.enemies):
            enemy.destroy()
        layout.power_restored = layout.hatch_released = True
        layout.defeat_boss()
        gate = next(g for g in layout.exit_views['earth'] if g.destination == 'kiln')
        # 샤프트 아래 받침에서 실제 Space 점프로 상행 전환을 확인한다.
        self.place_player(3370, -820)
        assert self.active_room == 'earth' and self.character.grounded
        self.segment = 'earth-to-kiln'
        yield
        push_key(pico.SDLK_SPACE)
        yield from self.until(lambda: self.active_room == 'kiln', '상행 전환')
        push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
        yield from self.settle(.1)

    def assert_continuous_fall(self, before, after):
        # 64px 출구 오프셋에 의한 128px 재배치와 정상 낙하 속도를 구분한다.
        assert 0 < before['actor'][1] - after['actor'][1] <= 50 * max(1, 60*after['dt']), (before, after)

    def region_horizontal(self):
        mouth = next(m for m in self.level.layout.mouths if m.destination == 'S02')
        self.place_player(mouth.view(self.character).edge-120*mouth.side, mouth.feet)
        yield from self.cross('S02', mouth.side, 'S01-to-S02')
        yield from self.cross('S01', -mouth.side, 'S02-to-S01')
        for a, b in adjacent_frames(self.frames):
            if a['room'] != b['room']:
                self.assert_region_arrival(a, b)

    def assert_region_arrival(self, before, after):
        room = self.level.layout.environments['storage'].rooms[after['room']]
        _, _, width, height = self.transform.viewport
        half = (self.view_height*width/height/2, self.view_height/2)
        preserved_y = before['camera'][1] + after['actor'][1] - before['actor'][1]
        fitted_y = clamp_camera((after['camera'][0], preserved_y), room, half)[1]
        assert abs(after['camera'][1] - fitted_y) <= 3, (before, after, fitted_y)

    def save(self, directory):
        directory.mkdir(parents=True, exist_ok=True)
        try:
            for i, surface in enumerate(self.surfaces):
                path = directory / f'{i:04d}.png'
                assert pico.IMG_SavePNG(surface, str(path).encode('utf-8')) == 0, path
        finally:
            for surface in self.surfaces:
                pico.SDL_FreeSurface(surface)
            self.surfaces.clear()
            (directory / 'frames.json').write_text(json.dumps(self.frames, indent=2), encoding='utf-8')

    def summary(self):
        assert self.finished and len(self.frames) > 2
        margin = min(frame['view_margin'] for frame in self.frames)
        assert margin >= -1, (self.case, min(self.frames, key=lambda frame: frame['view_margin']))
        cuts = [(a, b) for a, b in adjacent_frames(self.frames) if a['room'] != b['room']]
        expected_cuts = {'power-horizontal': 2, 'region-horizontal': 2, 'power-vertical': 1, 'gauge-horizontal': 2, 'power-up': 1}
        assert len(cuts) == expected_cuts.get(self.case, 0), (self.case, cuts)
        for before, after in cuts:
            assert after['camera'] == after['target'] and after['camera_velocity'] == (0, 0), after
            if self.level.power_supply:
                assert dist(before['camera'], after['camera']) > 40, (before, after)
        comparable = [(a, b) for a, b in adjacent_frames(self.frames) if a['room'] == b['room']]
        steps = [(dist(a['camera'], b['camera']), b['dt']) for a, b in comparable]
        max_step = max(step for step, _ in steps)
        assert all(step <= 40 * max(1, 60*dt) for step, dt in steps), (self.case, max_step)
        rooms = [self.frames[0]['room']]
        for _, frame in adjacent_frames(self.frames):
            if frame['room'] != rooms[-1]:
                rooms.append(frame['room'])
        xs = [frame['camera'][0] for frame in self.frames]
        return dict(case=self.case, window=self.size, output=self.output_size, driver=self.driver,
                    frames=len(self.frames), rooms=rooms, minimum_player_margin_px=margin,
                    largest_in_room_step=max_step, camera_x_span=max(xs)-min(xs),
                    cut_steps=[dist(a['camera'], b['camera']) for a, b in cuts],
                    final_player=self.frames[-1]['actor'], landed=self.frames[-1]['grounded'])


class PowerCameraCapture(CameraCapture, CharacterScene):
    pass


class RegionCameraCapture(CameraCapture, RegionScene):
    pass


def adjacent_frames(frames):
    return zip(frames, frames[1:])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--case', choices=CASES, action='append')
    parser.add_argument('--width', type=int, choices=(1280, 1024))
    args = parser.parse_args()
    output = args.output_dir.resolve()
    summaries = []
    for size in SIZES:
        if args.width is not None and size[0] != args.width:
            continue
        for case in args.case or CASES:
            scene = (RegionCameraCapture(case, size, 'storage') if case == 'region-horizontal'
                     else PowerCameraCapture(case, size, power_supply=True))
            directory = output / f'{size[0]}x{size[1]}' / case
            try:
                Engine(*size).run(scene)
                summary = scene.summary()
            finally:
                scene.save(directory)
            summaries.append(summary)
            print(json.dumps(summary), flush=True)
    (output / 'summary.json').write_text(json.dumps(summaries, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
