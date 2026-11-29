"""실제 SDL 장면에서 시각 실루엣과 분리된 충돌·발판·출구 이동을 기록한다."""

import argparse
import json
from pathlib import Path
from types import SimpleNamespace

import pico2d.pico2d as pico

from engine import Engine, Scene
from game.region_scene import RegionScene
from game.scene import CharacterScene
from tests.smoke.layered_environment_smoke import clear_frame, read_frame


def key(scene, symbol, down=True):
    scene.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN if down else pico.SDL_KEYUP, key=symbol))


class SilhouettePlay(Scene):
    def __init__(self, output):
        self.output = output
        self.records = []

    def enter(self, engine):
        self.engine = engine

    def place(self, scene, point):
        actor = scene.character
        actor.pressed.clear()
        actor.x, actor.y = point
        actor.velocity_y = 0
        scene.camera_center = (actor.x, scene.camera_center[1])
        scene.active_room = None
        scene._follow_camera(0, actor.x)
        actor.view_bounds = scene.transform.bounds
        assert actor.grounded and actor.can_place_center(actor.center), point

    def frame(self, scene, name, i):
        scene.update(1/60)
        actor = scene.character
        assert actor.can_place_center(actor.center), (name,i,actor.x,actor.y,'지형 침투')
        x,feet = scene.transform.point(actor.x,actor.y)
        _,head = scene.transform.point(actor.x,actor.y+actor.body.bounds[3])
        assert x+24 >= 0 and x-24 <= self.engine.output_size[0] and feet >= 0 and head <= self.engine.output_size[1]
        self.records.append(dict(case=name,frame=i,x=actor.x,y=actor.y,grounded=actor.grounded))
        if i % 6 == 0:
            clear_frame()
            scene.draw()
            read_frame(self.engine.output_size,self.output/f'{name}-{i:03}.png')

    def replay(self, name, scene, point, schedule, frames, expected_y, room=None):
        scene.enter(self.engine)
        try:
            if room:
                scene.level.enter_room(room)
            elif scene.level.power_supply:
                scene.level.finish_power_entry()
            self.place(scene, point)
            for i in range(frames):
                for symbol,down in schedule.get(i, ()):
                    key(scene,symbol,down)
                self.frame(scene,name,i)
            assert scene.character.grounded and abs(scene.character.y-expected_y)<.01, (
                name,scene.character.x,scene.character.y,scene.character.grounded)
            print(name,'PASS',round(scene.character.x,2),scene.character.y)
        finally:
            scene.exit()

    def draw(self):
        a,d,jump = pico.SDLK_a,pico.SDLK_d,pico.SDLK_SPACE
        self.replay('training-down',CharacterScene(),(-1290,147),
                    {0:((d,True),),70:((d,False),)},90,42)
        # 46프레임에 상면 도착을 확인한다. 이후 대기는 새 적의 넉백을 검사하게 된다.
        self.replay('training-return-jump',CharacterScene(),(-1140,42),
                    {0:((a,True),(jump,True)),42:((a,False),),45:((jump,False),)},46,147)
        self.replay('power-jump-land',CharacterScene(power_supply=True),(-6000,164),
                    {0:((a,True),(jump,True)),20:((a,False),),45:((jump,False),)},90,164)
        self.replay('storage-edge-and-step-stop',RegionScene('storage'),(835,395),
                    {0:((d,True),),55:((d,False),),95:((d,True),),140:((d,False),)},155,199,'S08')
        self.replay('storage-continuous-platform-landing',RegionScene('storage'),(835,395),
                    {0:((d,True),),100:((d,False),)},115,329,'S08')
        self.replay('storage-continuous-beyond-platform',RegionScene('storage'),(835,395),
                    {0:((d,True),),145:((d,False),)},170,199,'S08')
        self.replay('cooling-under',RegionScene('cooling'),(960,105),
                    {0:((d,True),),90:((d,False),)},100,105,'C02')

        scene = CharacterScene()
        scene.enter(self.engine)
        try:
            self.place(scene,(-940,42))
            key(scene,d)
            jumped = False
            for i in range(100):
                if not jumped and not scene.character.grounded:
                    key(scene,jump)
                    jumped = True
                if i == 45:
                    key(scene,d,False)
                    key(scene,jump,False)
                self.frame(scene,'training-edge-jump',i)
            samples = [r for r in self.records if r['case']=='training-edge-jump']
            assert jumped and max(r['y'] for r in samples)>92
            assert scene.character.grounded
            print('training-edge-jump PASS')
        finally:
            scene.exit()

        scene = RegionScene('cooling')
        scene.enter(self.engine)
        try:
            scene.level.enter_room('C06')
            for destination in ('C02','C06'):
                mouth = next(m for m in scene.level.layout.mouths if m.destination==destination)
                if scene.level.layout.locked(scene.level.layout.gate(destination)):
                    self.place(scene,(mouth.x,mouth.feet))
                    key(scene,pico.SDLK_w)
                    key(scene,pico.SDLK_w,False)
                    assert not scene.level.layout.locked(scene.level.layout.gate(destination))
                self.place(scene,(mouth.x-mouth.side*74,mouth.feet))
                symbol = a if mouth.side<0 else d
                key(scene,symbol)
                for i in range(200):
                    self.frame(scene,'exit-to-'+destination,i)
                    if scene.level.layout.room_id==destination:
                        break
                key(scene,symbol,False)
                self.frame(scene,'exit-to-'+destination,i+1)
                assert scene.level.layout.room_id==destination
                assert scene.character.grounded
                print('exit-to-'+destination,'PASS')
        finally:
            scene.exit()
        (self.output/'trajectory.json').write_text(json.dumps(self.records,indent=2)+'\n',encoding='utf-8')
        print('PLAY',len(self.records),'frames without terrain penetration')
        self.engine.stop()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-dir',type=Path,required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True,exist_ok=True)
    Engine(1280,720).run(SilhouettePlay(args.output_dir))
