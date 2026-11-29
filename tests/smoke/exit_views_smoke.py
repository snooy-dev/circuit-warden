"""실제 SDL에서 모든 출구의 지정 위치 구도를 촬영한다. 보행 검사는 별도다."""
import argparse
import json
from pathlib import Path
import pico2d.pico2d as pico
from engine import Engine
from game.character import BODY_HEIGHT
from game.scene import CharacterScene
from game.region_scene import RegionScene
from game.region_rooms import REGIONS
from game.service_passage import power_mouths

class ExitViews:
    def __init__(self, output, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.output = output
        self.records = []

    def enter(self, engine):
        super().enter(engine)
        assert pico.SDL_GetCurrentVideoDriver().decode() == 'windows'
        assert pico.SDL_GetWindowFlags(pico.window) & pico.SDL_WINDOW_SHOWN
        self.output.mkdir(parents=True, exist_ok=True)
        if self.level.power_supply:
            self.level.finish_power_entry()
            self.level.layout.power_restored = self.level.layout.hatch_released = True
            self.level.layout.defeat_boss()
        self.views = self.samples()
        self.current = next(self.views)

    def update(self, dt):
        pass  # 지정 위치의 화면 검사이며 물리 통과 판정과 구분한다.

    def samples(self):
        actor, layout = self.character, getattr(self.level, 'layout', None)
        if isinstance(self, RegionScene):
            layout.opened.update(('storage', 'cooling', 'exhaust-return'))
            layout.completed = True
            routes = []
            for region in REGIONS.values():
                for room in region:
                    self.level.enter_room(room)
                    routes.extend((room, m.view(actor)) for m in layout.mouths)
        elif self.level.power_supply:
            routes = [(room, gate) for room, gates in layout.exit_views.items() for gate in gates]
            end, start = power_mouths(layout)
            routes += [('output-terminal', end.view(actor)), (layout.start_room, start.view(actor))]
        else:
            routes = [('standby', self.level.service_mouths()[0].view(actor))]
        for room, gate in routes:
            if isinstance(self, RegionScene):
                self.level.enter_room(room)
            # 최신 둥근 지형에서 출구 단면의 가장 낮은 값은 통과 가능한 발 높이와 다를 수 있다.
            if gate.axis == 0:
                candidates = [gate.low+BODY_HEIGHT/2+i for i in range(0, int(gate.high-gate.low-BODY_HEIGHT/2)+1, 2)]
            else:
                middle = (gate.low+gate.high)/2
                candidates = sorted((gate.low+i for i in range(24, int(gate.high-gate.low)-23, 2)),
                                    key=lambda x: abs(x-middle))
            across = None
            for candidate in candidates:
                probe = [0., 0.]
                probe[gate.axis] = gate.edge-gate.side
                probe[1-gate.axis] = candidate
                if actor.can_place_center(tuple(probe)):
                    across = candidate
                    break
            assert across is not None, (room, gate, '통과 가능한 출구 표본 없음')
            for distance in (450, 319, 1):
                point = [0., 0.]
                point[gate.axis] = gate.edge-gate.side*distance
                point[1-gate.axis] = across
                actor.x, actor.y = point[0], point[1]-BODY_HEIGHT/2
                actor.velocity_y = 0

                if self.level.power_supply:
                    layout._last_room = room
                self.active_room = None
                self._follow_camera(0, actor.x)
                # 접근 표본이 다른 공극으로 넘어가는 경우도 숨기지 않고 기록한다.
                yield dict(source=room, destination=gate.destination, axis=gate.axis, side=gate.side,
                           distance=distance, active=self.active_room, camera=self.camera_center,
                           target=self.camera_rig.target, zone=self.camera_rig.zone.bounds,
                           actor=actor.center, placeable=actor.can_place_center(actor.center))

    def draw(self):
        super().draw()
        width, height = self.engine.output_size
        surface = pico.SDL_CreateRGBSurfaceWithFormat(0,width,height,32,pico.SDL_PIXELFORMAT_RGBA32)
        try:
            assert pico.SDL_RenderReadPixels(pico.renderer,None,pico.SDL_PIXELFORMAT_RGBA32,
                                             surface.contents.pixels,surface.contents.pitch) == 0
            name=f'{len(self.records):04d}.png'
            assert pico.IMG_SavePNG(surface,str(self.output/name).encode()) == 0
            self.records.append(dict(self.current, file=name))
        finally:
            pico.SDL_FreeSurface(surface)
        try:
            self.current=next(self.views)
        except StopIteration:
            (self.output/'views.json').write_text(json.dumps(self.records,indent=2),encoding='utf-8')
            print(self.output, len(self.records), flush=True)
            self.engine.stop()

class PowerViews(ExitViews, CharacterScene):
    pass
class RegionViews(ExitViews, RegionScene):
    pass

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--width', type=int, choices=(1280,1024), action='append')
    parser.add_argument('--group', choices=('power','region','standby'), action='append')
    args=parser.parse_args()
    for width in args.width or (1280,1024):
        root=args.output_dir/f'{width}x720'
        groups = args.group or ('power','region','standby')
        if 'power' in groups:
            Engine(width,720).run(PowerViews(root/'power',power_supply=True))
        if 'region' in groups:
            Engine(width,720).run(RegionViews(root/'region','storage'))
        if 'standby' in groups:
            Engine(width,720).run(PowerViews(root/'standby'))
