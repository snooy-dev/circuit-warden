"""실제 SDL의 모든 감사 시점에서 지형 비침과 배우 위치의 전경 가림을 측정한다."""

import argparse
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
if '--native' not in sys.argv:
    sys.argv.append('--native')
spec = importlib.util.spec_from_file_location('level_survey', ROOT/'scripts/survey-levels.py')
survey = importlib.util.module_from_spec(spec)
spec.loader.exec_module(survey)

import pico2d.pico2d as pico
from engine.rendering.drawing import _sdl
from game.character import BODY_HEIGHT
from game.environment_assemblies import asset_path


class Check(survey.RoomSurvey):
    def capture(self, scene, area, key, label, variant, scenery):
        survey.clear_frame()
        scene.draw()
        frames = []
        for color in ((255,0,255,255), (0,255,0,255)):
            _sdl(pico.SDL_SetRenderDrawColor(pico.renderer,*color))
            _sdl(pico.SDL_RenderClear(pico.renderer))
            scenery._draw('terrain',scene.transform,1.)
            frames.append(survey.read_frame(self.engine.output_size))
        vl,vb,vr,vt = scene.transform.bounds
        width,height = self.engine.output_size
        solids = scenery.terrain() if callable(scenery.terrain) else scenery.terrain
        samples = set()
        for rect in solids:
            l,b,r,t = getattr(rect,'bounds',rect)
            for x in range(round(max(l+4,vl+4)), round(min(r-4,vr-4)), 11):
                for y in range(round(max(b+4,vb+4)), round(min(t-4,vt-4)), 11):
                    sx,sy = scene.transform.point(x,y)
                    if 0 <= sx < width and 0 <= sy < height:
                        samples.add(int(sy)*width+int(sx))
        leaks = sum(frames[0][i] != frames[1][i] for i in samples)
        assert samples and not leaks, (area,key,variant,len(samples),leaks)

        survey.clear_frame()
        scenery._draw('front',scene.transform,1.)
        frame = survey.read_frame(self.engine.output_size)
        overlays = []
        for rise in (0, BODY_HEIGHT, BODY_HEIGHT*2):
            x,y = scene.character.x,scene.character.y+rise
            if not scene.character.can_place_center((x,y+BODY_HEIGHT/2)):
                continue
            body = []
            for wx in range(round(x-18),round(x+18),3):
                for wy in range(round(y+5),round(y+BODY_HEIGHT-5),3):
                    sx,sy = scene.transform.point(wx,wy)
                    if 0 <= sx < width and 0 <= sy < height:
                        body.append(frame[int(sy)*width+int(sx)] & 0xffffff)
            if body:
                overlays.append(round(sum(bool(p) for p in body)/len(body),4))
        self.results.append({'area':area,'room':key,'view':variant,'solid_samples':len(samples),
                             'background_leaks':leaks,'front_body_overlap':overlays})
        for name in scenery.textures:
            path = asset_path(area,name)
            self.assets.add(str(path.relative_to(ROOT)).replace('\\','/') if path else area+'/'+name)
        self.rows.append((area,key,label,variant,*scene.camera_center,
                          scene.character.x,scene.character.y,''))

    def draw(self):
        self.results,self.assets = [],set()
        super().draw()
        summary = {'views':len(self.results), 'solid_samples':sum(r['solid_samples'] for r in self.results),
                   'background_leaks':sum(r['background_leaks'] for r in self.results),
                   'front_overlap_views':[r for r in self.results if any(r['front_body_overlap'])],
                   'assets':sorted(self.assets), 'results':self.results}
        (self.output_dir/'art-check.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({k:v for k,v in summary.items() if k not in ('assets','results')},ensure_ascii=True))
        assert not summary['front_overlap_views'], '배우의 보행·점프 표본을 가리는 전경이 남아 있습니다.'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output_dir',type=Path)
    parser.add_argument('--native',action='store_true')
    parser.add_argument('--size',nargs=2,type=int,default=(1280,720))
    parser.add_argument('--areas',nargs='+',choices=survey.AREAS,default=survey.AREAS)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True,exist_ok=True)
    survey.Engine(*args.size).run(Check(args.output_dir,args.areas))
