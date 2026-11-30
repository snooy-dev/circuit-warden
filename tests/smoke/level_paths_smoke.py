"""실제 표시된 SDL 창과 키 이벤트로 변경 경로의 점프·낙하 복귀를 확인한다."""

import argparse
import json
from pathlib import Path
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pico2d.pico2d as pico

from engine import Engine
from game.character import BODY_HEIGHT
from game.region_scene import RegionScene
from game_framework.collision import overlaps
from tests.smoke.character_smoke import push_key
from tests.smoke.layered_environment_smoke import read_frame


ROOM_VIEWS = {'S05': (910, 336), 'S06': (1100, 90),
              'C01': (950, 102), 'C02': (1070, 105), 'C06': (1030, 92)}


class PathsSmoke(RegionScene):
    def __init__(self, region, output, rooms, rooms_only=False):
        super().__init__(region)
        self.region, self.output, self.capture_rooms = region, output, rooms
        self.rooms_only = rooms_only
        self.frames, self.results, self.captures = [], [], []
        self.frame = 0
        self.elapsed = 0.
        self.case = None
        self.passed = False

    def enter(self, engine):
        super().enter(engine)
        self.driver = pico.SDL_GetCurrentVideoDriver().decode()
        assert self.driver not in ('dummy', 'offscreen'), self.driver
        assert pico.SDL_GetWindowFlags(pico.window) & pico.SDL_WINDOW_SHOWN
        self.started = monotonic()
        self.steps = self.exercise()

    def update(self, dt):
        assert monotonic() - self.started < 90
        super().update(dt)
        self.elapsed += dt
        self.frame += 1
        if self.case:
            actor = self.character
            clear = not any(overlaps(actor.hurt_box, rect) for rect in self.level.layout.physical_terrain)
            assert clear, (self.case, actor.collision_position)
            self.frames.append(dict(frame=self.frame, case=self.case, dt=dt,
                                    position=actor.collision_position, hp=actor.hp,
                                    grounded=actor.grounded, clear=clear,
                                    camera=self.camera_center))

    def draw(self):
        super().draw()
        try:
            next(self.steps)
        except StopIteration:
            self.passed = True
            self.engine.stop()

    def capture(self, stage):
        path = self.output / f'{self.case}-{stage}.png'
        read_frame(self.engine.output_size, path)
        self.captures.append(dict(case=self.case, stage=stage, frame=self.frame,
                                  position=self.character.collision_position, file=path.name))

    def wait(self, condition, label, timeout=3):
        deadline = self.elapsed + timeout
        while not condition():
            assert self.elapsed < deadline, (self.case, label, self.character.collision_position)
            yield

    def place(self, room, x, y):
        self.level.mode.clear_input()
        self.level.enter_room(room)
        actor = self.character
        actor.hp = actor.MAX_HP
        actor.invulnerability_remaining = 0
        actor.arrive_at_charge((x, y + BODY_HEIGHT / 2))
        self.level.pits.reset()
        self.active_room = None
        self._follow_camera(0, x)
        actor.view_bounds = self.transform.bounds
        assert actor.grounded and actor.can_place_center(actor.center), (room,x,y,actor.collision_position)

    def exercise(self):
        data = json.loads(Path('assets/levels/pits.json').read_text(encoding='utf-8'))
        for room, pits in (() if self.rooms_only else data[self.region].items()):
            for pit in pits:
                for side in ('left', 'right'):
                    direction = 1 if side == 'left' else -1
                    key = pico.SDLK_d if direction == 1 else pico.SDLK_a
                    edge = pit[side]
                    destination = pit['right' if direction == 1 else 'left']
                    for action in ('jump', 'fall'):
                        self.case = f"{pit['id']}-{side}-{action}"
                        self.place(room, edge - direction * 30, pit['top'])
                        actor = self.character
                        yield
                        self.capture('prepared')
                        l, b, r, t = self.transform.bounds
                        visible = l <= destination <= r and b <= pit['top'] <= t
                        assert visible, (self.case, self.transform.bounds)
                        hp, serial, first = actor.hp, self.level.pits.recovery_serial, self.frame
                        push_key(key)
                        if action == 'jump':
                            push_key(pico.SDLK_SPACE)
                            yield from self.wait(lambda: not actor.grounded, 'takeoff')
                            yield from self.wait(lambda: actor.velocity_y <= 0, 'apex')
                            self.capture('apex')
                            yield from self.wait(lambda: actor.grounded, 'landing')
                            push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
                            assert direction * (actor.x - destination) > -24, (self.case, actor.x)
                            yield from self.wait(lambda: direction * (actor.x-destination) >= 24,
                                                 'fully supported landing')
                            push_key(key, pico.SDL_KEYUP)
                            assert actor.grounded
                            assert actor.hp == hp and self.level.pits.recovery_serial == serial
                            self.capture('landed')
                        else:
                            yield from self.wait(lambda: not actor.grounded and direction * (actor.x-edge) >= 26,
                                                 'walk into gap')
                            push_key(key, pico.SDL_KEYUP)
                            self.capture('falling')
                            yield from self.wait(lambda: self.level.pits.recovery_serial > serial, 'recovery')
                            assert actor.hp == hp-1 and self.level.pits.recovery_serial == serial+1
                            assert actor.collision_position == tuple(pit['respawn_'+side])
                            assert actor.grounded
                            yield
                            self.capture('recovered')
                        self.results.append(dict(case=self.case, start_frame=first, end_frame=self.frame,
                                                 hp_before=hp, hp_after=actor.hp, destination_visible=visible,
                                                 position=actor.collision_position, passed=True))
                        self.case = None
                        yield
        if self.capture_rooms:
            for room, (x,y) in ROOM_VIEWS.items():
                if room.startswith('S') != (self.region == 'storage'):
                    continue
                self.case = room + '-combat'
                self.place(room,x,y)
                self.character.invulnerability_remaining = 10
                yield
                self.capture('view')
                self.case = None
            for room, position in (('S06',(1100,450)), ('C06',(779,310))):
                if room.startswith('S') != (self.region == 'storage'):
                    continue
                self.place(room,*position)
                yield
                checked = []
                for charge, variants in zip(self.level.charges,self.level.environment_sites):
                    actor = self.character
                    original = charge.position
                    for position in variants:
                        charge.position = tuple(position)
                        assert actor.can_place_center(charge.position), (room,charge.position)
                        assert actor.can_teleport(charge.position), (room,charge.position)
                        assert charge.can_activate(actor.center), (room,charge.position)
                        checked.append(charge.position)
                    charge.position = original
                self.results.append(dict(case=room+'-charges', passed=True,
                                         destinations=checked))

    def exit(self):
        summary = dict(region=self.region, window=self.engine.window_size, driver=self.driver,
                       passed=self.passed, results=self.results, captures=self.captures, frames=self.frames)
        (self.output / f'{self.region}-summary.json').write_text(
            json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        super().exit()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--width', type=int, default=1280)
    parser.add_argument('--rooms', action='store_true')
    parser.add_argument('--rooms-only', action='store_true', help='피트 재실행 없이 교전 화면·전하만 확인')
    args = parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    for region in ('storage','cooling'):
        scene = PathsSmoke(region,args.output,args.rooms or args.rooms_only,args.rooms_only)
        Engine(args.width,720).run(scene)
        assert scene.passed
