"""원본 배경을 실제 SDL 모서리 컷에서만 복원하는지 검사한다."""

from ctypes import c_float, byref
from math import floor

import pico2d.pico2d as pico

from engine import Engine, Scene
from engine.rendering.drawing import _sdl
from game.environment_atmosphere import AtmosphereTarget
from game.environment_contours import draw_contoured
from game.terrain_contours import Bevel
from game_framework import WorldTransform, draw_rect
from tests.smoke.layered_environment_smoke import clear_frame, read_frame


class ContourSmoke(Scene):
    def enter(self, engine):
        self.engine = engine
        self.buffer = AtmosphereTarget()

    def exit(self):
        self.buffer.close()

    def draw(self):
        saved = pico.SDL_GetRenderTarget(pico.renderer)
        for scale in (1., .5):
            width, height = round(800*scale), round(600*scale)
            target = None
            try:
                if scale != 1:
                    target = pico.SDL_CreateTexture(pico.renderer, pico.SDL_PIXELFORMAT_RGBA32,
                                                    pico.SDL_TEXTUREACCESS_TARGET, width, height)
                    assert target
                    _sdl(pico.SDL_SetRenderTarget(pico.renderer, target))
                _sdl(pico.SDL_RenderSetScale(pico.renderer, scale, scale))
                transform = WorldTransform((0,0,800,600), view_height=600)
                clear_frame()
                for x in range(-400,400,10):
                    draw_rect(transform, (x,-300,x+10,300), (80+(x+400)%160,40,90), 1.)
                background = read_frame((width,height))
                corner = Bevel(160,100,-1,-1,24,16)

                def terrain():
                    draw_rect(transform, (-160,-100,160,100), (17,21,24), 1.)
                    draw_rect(transform, (-160,100,160,108), (130,120,100), 1.)
                    draw_rect(transform, (146,112,160,124), (17,21,24), 1.)

                draw_contoured(self.buffer, (corner, Bevel(410,-120,-1,1,24,16)), terrain, transform,
                               solids=((146,112,160,124),))
                frame = read_frame((width,height))
                checks = 0
                for l,b,r,t in (*corner.cuts, (136,100,160,108)):
                    x0,y0 = transform.point(l,t)
                    x1,y1 = transform.point(r,b)
                    # 반해상도에서 1월드 단위 띠 일부는 픽셀 높이가 0이다.
                    # 실제 래스터 격자에 들어온 컷 내부만 배경과 비교한다.
                    for py in range(floor(y0*scale+.0001),floor(y1*scale+.0001)):
                        for px in range(floor(x0*scale+.0001)+1,floor(x1*scale+.0001)-1):
                            i = py*width+px
                            assert frame[i] == background[i], (scale,px,py,'모서리 복원 불일치')
                            checks += 1
                assert checks > 10
                for x,y in ((0,0),(130,95),(155,70),(150,116)):
                    px,py = transform.point(x,y)
                    i = int(py*scale)*width+int(px*scale)
                    assert frame[i] != background[i], (scale,x,y,'몸체 비침')
                sx,sy = c_float(),c_float()
                pico.SDL_RenderGetScale(pico.renderer,byref(sx),byref(sy))
                assert sx.value == sy.value == scale
                print('CONTOUR',scale,checks,'cut samples; opaque core; scale restored')
            finally:
                _sdl(pico.SDL_SetRenderTarget(pico.renderer, saved))
                _sdl(pico.SDL_RenderSetScale(pico.renderer, 1, 1))
                if target:
                    pico.SDL_DestroyTexture(target)
        self.engine.stop()


if __name__ == '__main__':
    Engine(800,600).run(ContourSmoke())
