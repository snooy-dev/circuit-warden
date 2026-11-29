"""충돌에서 잘라낸 모서리를 같은 월드 좌표의 배경으로 복원한다."""

from ctypes import byref, c_float, c_int
from math import floor

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl
from .environment_atmosphere import _read_rgba
from .terrain_contours import _subtract


def draw_contoured(buffer, corners, draw, transform, solids=()):
    bounds = transform.bounds
    if bounds is None:
        return
    vl, vb, vr, vt = bounds
    cuts = []
    for corner in corners:
        l, b, r, t = corner.bounds
        if l >= vr or r <= vl or b-24 >= vt or t+24 <= vb:
            continue
        cuts.extend((cut,corner.x,corner.sx) for cut in corner.cuts)
        # 잘라낸 상단 위에 원래의 수평 먼지가 공중에 남지 않게 한다.
        if corner.sy < 0:
            dust = ((l, corner.y, r, corner.y+24),)
            for solid in solids:
                dust = tuple(part for rect in dust for part in _subtract(rect, solid))
            cuts.extend((rect,corner.x,corner.sx) for rect in dust)
    if not cuts:
        draw()
        return

    target = pico.SDL_GetRenderTarget(pico.renderer)
    width, height = c_int(), c_int()
    sx, sy = c_float(), c_float()
    pico.SDL_RenderGetScale(pico.renderer, byref(sx), byref(sy))
    viewport, clip = pico.SDL_Rect(), pico.SDL_Rect()
    pico.SDL_RenderGetViewport(pico.renderer, byref(viewport))
    clipped = pico.SDL_RenderIsClipEnabled(pico.renderer)
    pico.SDL_RenderGetClipRect(pico.renderer, byref(clip))

    def restore():
        _sdl(pico.SDL_SetRenderTarget(pico.renderer, target))
        _sdl(pico.SDL_RenderSetScale(pico.renderer, sx.value, sy.value))
        _sdl(pico.SDL_RenderSetViewport(pico.renderer, byref(viewport)))
        _sdl(pico.SDL_RenderSetClipRect(pico.renderer, byref(clip) if clipped else None))

    def full_target():
        _sdl(pico.SDL_RenderSetScale(pico.renderer, 1, 1))
        _sdl(pico.SDL_RenderSetViewport(pico.renderer, None))
        _sdl(pico.SDL_RenderSetClipRect(pico.renderer, None))

    try:
        if target:
            _sdl(pico.SDL_QueryTexture(target, None, None, byref(width), byref(height)))
            background = buffer.get(width.value, height.value)
            blend = c_int()
            _sdl(pico.SDL_GetTextureBlendMode(target, byref(blend)))
            try:
                _sdl(pico.SDL_SetRenderTarget(pico.renderer, background))
                full_target()
                _sdl(pico.SDL_SetTextureBlendMode(target, pico.SDL_BLENDMODE_NONE))
                _sdl(pico.SDL_RenderCopy(pico.renderer, target, None, None))
            finally:
                _sdl(pico.SDL_SetTextureBlendMode(target, blend.value))
        else:
            _sdl(pico.SDL_GetRendererOutputSize(pico.renderer, byref(width), byref(height)))
            background = buffer.get(width.value, height.value)
            _, data = _read_rgba(width.value, height.value)
            _sdl(pico.SDL_UpdateTexture(background, None, data, width.value*4))
        restore()
        draw()
        full_target()
        vertices, indices = [], []
        for (l, b, r, t), edge_x, inward_x in cuts:
            x0, y0 = transform.point(l, t)
            x1, y1 = transform.point(r, b)
            x0, x1 = (floor(x*sx.value+viewport.x+.0001) for x in (x0, x1))
            y0, y1 = (floor(y*sy.value+viewport.y+.0001) for y in (y0, y1))
            # 사각 몸체의 올림된 바깥 픽셀이 가느다란 수직 가시로 남지 않게 한다.
            if inward_x < 0 and r == edge_x:
                x1 += 1
            elif inward_x > 0 and l == edge_x:
                x0 -= 1
            x0, x1 = max(0,x0), min(width.value,x1)
            y0, y1 = max(0,y0), min(height.value,y1)
            if x0 >= x1 or y0 >= y1:
                continue
            first = len(vertices)
            for x, y in ((x0,y0), (x1,y0), (x1,y1), (x0,y1)):
                vertices.append(pico.SDL_Vertex(pico.SDL_FPoint(x,y), pico.SDL_Color(255,255,255,255),
                                               pico.SDL_FPoint(x/width.value,y/height.value)))
            indices.extend((first,first+1,first+2,first,first+2,first+3))
        _sdl(pico.SDL_SetTextureBlendMode(background, pico.SDL_BLENDMODE_NONE))
        _sdl(pico.SDL_SetTextureAlphaMod(background, 255))
        _sdl(pico.SDL_SetTextureScaleMode(background, pico.SDL_ScaleModeNearest))
        if vertices:
            _sdl(pico.SDL_RenderGeometry(pico.renderer, background,
                                       (pico.SDL_Vertex*len(vertices))(*vertices), len(vertices),
                                       (c_int*len(indices))(*indices), len(indices)))
    finally:
        restore()
