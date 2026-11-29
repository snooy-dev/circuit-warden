"""서로 다른 배경색 위에서 전체 방의 실제 지형 내부가 같은 색인지 검사한다."""

import argparse
import importlib.util
import json
from pathlib import Path

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl
from game.layered_environment import outside_rects
from game.terrain_contours import carve


ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('room_survey', ROOT/'scripts/survey-levels.py')
survey = importlib.util.module_from_spec(spec)
spec.loader.exec_module(survey)


class OpacitySurvey(survey.RoomSurvey):
    def capture(self, scene, area, key, label, variant, scenery):
        frames = []
        for color in ((255,0,255,255), (0,255,0,255)):
            _sdl(pico.SDL_SetRenderDrawColor(pico.renderer, *color))
            _sdl(pico.SDL_RenderClear(pico.renderer))
            scenery._draw('terrain', scene.transform, 1.)
            frames.append(survey.read_frame(self.engine.output_size))
        vl,vb,vr,vt = scene.transform.bounds
        width,height = self.engine.output_size
        solids = list(scenery.terrain() if callable(scenery.terrain) else scenery.terrain)
        if key in scenery.openings:
            solids.extend(outside_rects(scene.transform.bounds, scenery.openings[key]))
        solids = carve(tuple(getattr(rect, 'bounds', rect) for rect in solids), scenery.contours)
        samples = set()
        for rect in solids:
            l,b,r,t = getattr(rect, 'bounds', rect)
            # 경계의 픽셀 반올림과 실제 열린 틈은 제외하고 충돌체의 내부를 검사한다.
            for x in range(round(max(l+4,vl+4)), round(min(r-4,vr-4)), 11):
                for y in range(round(max(b+4,vb+4)), round(min(t-4,vt-4)), 11):
                    sx,sy = scene.transform.point(x,y)
                    if 0 <= sx < width and 0 <= sy < height:
                        samples.add(int(sy)*width+int(sx))
        leaks = sum(frames[0][i] != frames[1][i] for i in samples)
        assert samples, (area,key,variant,'지형 표본 없음')
        assert not leaks, (area,key,variant,leaks,len(samples),
                           [scene.transform.inverse(i%width,i//width) for i in sorted(samples)
                            if frames[0][i] != frames[1][i]][:4])
        self.rows.append((area,key,label,variant,*scene.camera_center,scene.character.x,scene.character.y,''))
        self.results.append({'area':area,'room':key,'view':variant,
                             'solid_samples':len(samples),'background_leaks':leaks})

    def draw(self):
        self.results = []
        super().draw()
        (self.output_dir/'opacity.json').write_text(json.dumps(self.results,indent=2)+'\n',encoding='utf-8')
        print('OPAQUE',len(self.results),'views',sum(r['solid_samples'] for r in self.results),'samples')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True,exist_ok=True)
    survey.Engine(1280,720).run(OpacitySurvey(args.output_dir,survey.AREAS))
