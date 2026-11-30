"""변경한 전원부 이동면을 실제 SDL 입력과 렌더로 검사한다."""
import argparse
import json
from pathlib import Path
from itertools import count
from unittest.mock import patch
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import pico2d.pico2d as pico
from engine import Engine
from game.character import BODY_HEIGHT
from game.scene import CharacterScene
from tests.smoke.character_smoke import CharacterSmoke, push_key

# 실제 Character 탐색에서 찾은 출발점·목표 착지구간. 장거리 탐색 결과는 로컬 art에 둔다.
ROUTES = (
    ('core',0,1,(940,-740),1,True,(1017,1233,-618)),
    ('core',1,0,(1017,-618),-1,True,(-156,2145,-740)),
    ('core',17,19,(1015.5,658),1,True,(1167,1476,764)),
    ('core',19,17,(1167,764),-1,True,(936,1095,658)),
    ('ring',4,6,(-2260,-760),1,True,(-2183,-2012,-638)),
    ('ring',6,4,(-2183,-638),-1,True,(-3356,-1799,-760)),
    ('ring',9,13,(-1370,-516),-1,True,(-1991,-1388,-370)),
    ('ring',13,9,(-1689.5,-370),1,False,(-1370,-1199,-516)),
    ('kiln',9,12,(3394,186),1,True,(3493,4576,310)),
    ('kiln',12,9,(3493,310),-1,False,(3358,3478,186)),
    ('balcony',8,9,(2881,728),1,True,(3022,3139,844)),
    ('balcony',9,8,(3022,844),-1,True,(2881,2998,728)),
    ('needle',1,2,(6588,-350),-1,True,(6501,6561,-210)),
    ('needle',2,1,(6501,-210),1,True,(6588,6705,-350)),
    ('pocket',11,12,(6548,-480),1,True,(6589,6706,-350)),
    ('pocket',12,11,(6589,-350),-1,False,(6028,6580,-480)),
)

class PowerPathsSmoke(CharacterScene):
    capture = CharacterSmoke.capture

    def __init__(self, output):
        super().__init__(power_supply=True)
        self.output_dir=output
        self.output_dir.mkdir(parents=True,exist_ok=True)
        self.elapsed=0
        self.records=[]
        self.capture_name=None
        self.passed=False
        self.check_motion=False
        self.motion_frames=0

    def enter(self,engine):
        super().enter(engine)
        self.driver=pico.SDL_GetCurrentVideoDriver().decode()
        assert self.driver not in ('dummy','offscreen'),self.driver
        assert pico.SDL_GetWindowFlags(pico.window) & pico.SDL_WINDOW_SHOWN
        self.level.finish_power_entry()
        for enemy in tuple(self.level.enemies):
            if not (enemy.room=='core' and abs(enemy.x-400)<1): enemy.destroy()
        self.level.layout.hatch_open=True
        self.steps=self.exercise()

    def wait(self, seconds):
        until=self.elapsed+seconds
        while self.elapsed<until: yield

    def exercise(self):
        actor=self.character
        actor.x,actor.y=100,-740
        actor.arrive_at_charge((actor.x,actor.y+BODY_HEIGHT/2))
        self.level.layout._last_room='core'
        self.active_room=None
        yield from self.wait(.35)
        self.assert_body_visible()
        self.capture_name='core-encounter'
        yield
        for enemy in tuple(self.level.enemies): enemy.destroy()
        for room,start,end,origin,sign,jump,target in ROUTES:
            for symbol in (pico.SDLK_a,pico.SDLK_d,pico.SDLK_SPACE):push_key(symbol,pico.SDL_KEYUP)
            yield from self.wait(.05)
            actor.x,actor.y=origin
            actor.arrive_at_charge((actor.x,actor.y+BODY_HEIGHT/2))
            self.level.layout._last_room=room
            # 독립 사례의 시작 위치로 옮긴 뒤 이전 사례 카메라의 보간을 남기지 않는다.
            self.active_room=None
            yield from self.wait(.35)
            self.assert_body_visible()
            self.capture_name=f'{room}-{start}-before'
            yield
            direction=pico.SDLK_d if sign>0 else pico.SDLK_a
            self.check_motion=True
            if jump:
                push_key(pico.SDLK_SPACE)
                deadline=self.elapsed+1
                while actor.grounded:
                    assert self.elapsed<deadline,(room,'takeoff',actor.state)
                    yield
            push_key(direction)
            left,right,height=target
            deadline=self.elapsed+2
            while not (actor.grounded and abs(actor.y-height)<1 and left-3<=actor.x<=right+3):
                assert self.elapsed<deadline,(room,start,end,actor.x,actor.y,actor.state)
                push_key(direction)
                yield
            push_key(direction,pico.SDL_KEYUP)
            push_key(pico.SDLK_SPACE,pico.SDL_KEYUP)
            yield from self.wait(.12)
            assert actor.can_place_center(actor.center),(room,'terrain overlap',actor.center)
            assert self.transform.bounds[0]<=actor.x<=self.transform.bounds[2],(room,'camera',actor.x)
            assert self.transform.bounds[1]<=actor.center[1]<=self.transform.bounds[3],(room,'camera height',actor.center)
            self.assert_body_visible()
            self.records.append(dict(room=room,start=start,end=end,feet=[actor.x,actor.y],camera=self.camera_center))
            self.check_motion=False
            self.capture_name=f'{room}-{start}-{end}-land'
            yield
        summary=dict(driver=self.driver,size=self.engine.output_size,motion_frames=self.motion_frames,routes=self.records)
        (self.output_dir/'summary.json').write_text(json.dumps(summary,indent=2))
        self.passed=True
        self.engine.stop()

    def assert_body_visible(self):
        left,bottom,right,top=self.character.body.bounds_at((self.character.x,self.character.y))
        view=self.transform.bounds
        assert view[0]<=left and right<=view[2] and view[1]<=bottom and top<=view[3],('body visibility',view,(left,bottom,right,top))

    def update(self,dt):
        super().update(dt)
        if self.check_motion:
            assert self.character.can_place_center(self.character.center),('motion overlap',self.character.center)
            self.motion_frames+=1
        self.elapsed+=dt
        try:next(self.steps)
        except StopIteration:pass

    def draw(self):
        super().draw()
        if self.capture_name:
            self.capture(self.capture_name)
            self.capture_name=None

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--width',type=int,default=1280)
    parser.add_argument('--height',type=int,default=720)
    args=parser.parse_args()
    scene=PowerPathsSmoke(Path(f'art/level-design/native-power/{args.width}'))
    with patch('engine.loop.perf_counter',count(0,1/120).__next__),patch('engine.loop.sleep',lambda _:None):
        Engine(args.width,args.height).run(scene)
    assert scene.passed
    print('PASS native power paths',args.width,args.height,len(scene.records))
