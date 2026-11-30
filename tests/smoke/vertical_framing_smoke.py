"""전 구역의 실제 카메라로 접지 높이별 구도를 감사한다. 지정 위치 촬영이며 보행과 구분한다."""
import argparse
import importlib.util
import json
from pathlib import Path
import pico2d.pico2d as pico
from engine import Engine, Scene
from game.training_map import TrainingMap
from tests.smoke.layered_environment_smoke import clear_frame, read_frame

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('room_survey',ROOT/'scripts/survey-levels.py')
survey=importlib.util.module_from_spec(spec)
spec.loader.exec_module(survey)

class FramingSurvey(Scene):
    def __init__(self, output, areas, reference=None):
        self.output,self.areas=output,areas
        self.reference=json.loads(reference.read_text()) if reference else None
        self.records=[]
        self.samples=[]

    def enter(self, engine):
        self.engine=engine
        assert pico.SDL_GetCurrentVideoDriver().decode()=='windows'
        self.output.mkdir(parents=True,exist_ok=True)

    def place(self,scene,area,key,point):
        scene.character.x,scene.character.y=point
        scene.character.velocity_y=0
        if area=='power':scene.level.layout._last_room=key
        scene.active_room=None
        scene._follow_camera(0,point[0])
        x,y=scene.transform.point(*scene.character.center)
        vx,vy,vw,vh=scene.transform.viewport
        return dict(area=area,room=key,actor=point,camera=scene.camera_center,
                    zone=scene.camera_rig.zone.bounds,target=scene.camera_rig.target,
                    vertical_fraction=(y-vy)/vh,horizontal_fraction=(x-vx)/vw)

    def examine(self,area):
        scene=survey.scene_for(area)
        scene.enter(self.engine)
        try:
            if area=='power':
                scene.level.finish_power_entry()
                layout=scene.level.layout
                layout.power_restored=layout.hatch_released=True
                layout.defeat_boss()
            elif area=='training':
                layout=next(o for o in scene.level.objects if isinstance(o,TrainingMap))
            else:
                layout=scene.level.layout
                layout.opened.update(('storage','cooling','exhaust-return'));layout.completed=True
            rooms=dict(layout.scenery.rooms)
            for key,room in rooms.items():
                if area in ('storage','cooling'):
                    scene.level.enter_room(key)
                    solids=layout.room.terrain
                else:solids=[c.bounds for c in layout.colliders]
                if area=='training':
                    room_at=lambda p:'left' if p[0]<-640 else 'right' if p[0]>=640 else 'center'
                else:room_at=layout.room_at
                points=sorted(set(survey.grounded_candidates(room,solids,scene,lambda p:room_at(p)==key)))
                assert points,(area,key)
                samples=[self.place(scene,area,key,p) for p in points]
                self.samples.extend(samples)
                chosen=[max(samples,key=lambda r:r['vertical_fraction']),
                        min(samples,key=lambda r:r['vertical_fraction']),
                        min(samples,key=lambda r:abs(r['vertical_fraction']-.5)+abs(r['horizontal_fraction']-.5))]
                if key=='rift':
                    for feet in sorted({p[1] for p in points}):
                        at=[r for r in samples if r['actor'][1]==feet]
                        chosen.append(min(at,key=lambda r:abs(r['horizontal_fraction']-.5)))
                if self.reference:
                    by_point={tuple(r['actor']):r for r in samples}
                    chosen=[by_point[tuple(r['actor'])] for r in self.reference
                            if r['area']==area and r['room']==key]
                seen=set()
                for r in chosen:
                    if r['actor'] in seen:continue
                    seen.add(r['actor'])
                    self.place(scene,area,key,r['actor'])
                    clear_frame();scene.draw()
                    filename=f'{len(self.records):04d}-{area}-{key}.png'
                    read_frame(self.engine.output_size,self.output/filename)
                    self.records.append(dict(r,file=filename))
        finally:scene.exit()

    def draw(self):
        for area in self.areas:self.examine(area)
        (self.output/'views.json').write_text(json.dumps(self.records,indent=2),encoding='utf-8')
        (self.output/'samples.json').write_text(json.dumps(self.samples,indent=2),encoding='utf-8')
        print('FRAMING',self.engine.output_size,len(self.samples),'grounded samples',len(self.records),'screens',flush=True)
        self.engine.stop()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--width',type=int,choices=(1280,1024),action='append')
    parser.add_argument('--areas',nargs='+',choices=survey.AREAS,default=survey.AREAS)
    parser.add_argument('--reference-dir',type=Path)
    args=parser.parse_args()
    for width in args.width or (1280,1024):
        reference=args.reference_dir/f'{width}x720'/'views.json' if args.reference_dir else None
        Engine(width,720).run(FramingSurvey(args.output_dir/f'{width}x720',args.areas,reference))
