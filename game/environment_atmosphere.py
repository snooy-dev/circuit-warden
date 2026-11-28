"""먼 배경의 초점과 같은 케이스 안의 낮은 채도·부유 먼지."""

from ctypes import byref, c_float, c_int, c_ubyte
from math import floor, sin

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl
from game_framework import draw_image, draw_rect


def tinted(image, transform, bounds, opacity, color, **kwargs):
    previous = [c_ubyte() for _ in range(3)]
    _sdl(pico.SDL_GetTextureColorMod(image.texture, *[byref(c) for c in previous]))
    try:
        _sdl(pico.SDL_SetTextureColorMod(image.texture, *color))
        draw_image(image, transform, bounds, opacity, **kwargs)
    finally:
        _sdl(pico.SDL_SetTextureColorMod(image.texture, *[c.value for c in previous]))


def distant(image, transform, bounds, opacity):
    # 불투명 원경의 3×3 가중 평균. 지형·워든과 최종 2픽셀 격자는 흐리지 않는다.
    total = 0
    l, b, r, t = bounds
    for dx, dy, weight in ((0,0,4), (-2,0,2), (2,0,2), (0,-2,2), (0,2,2),
                           (-2,-2,1), (2,-2,1), (-2,2,1), (2,2,1)):
        total += weight
        tinted(image, transform, (l+dx,b+dy,r+dx,t+dy), opacity*weight/total, (237,244,255))


def atmospheric_pass(draw, amount, color=(65, 81, 99)):
    """불투명 부품의 명암을 공기색 쪽으로 좁힌다. 뒤 물체가 비치는 투명도와 구별한다."""
    target = pico.SDL_GetRenderTarget(pico.renderer)
    width, height = c_int(), c_int()
    if target:
        _sdl(pico.SDL_QueryTexture(target, None, None, byref(width), byref(height)))
    else:
        _sdl(pico.SDL_GetRendererOutputSize(pico.renderer, byref(width), byref(height)))
    scale_x, scale_y = c_float(), c_float()
    pico.SDL_RenderGetScale(pico.renderer, byref(scale_x), byref(scale_y))
    viewport, clip = pico.SDL_Rect(), pico.SDL_Rect()
    pico.SDL_RenderGetViewport(pico.renderer, byref(viewport))
    clipped = pico.SDL_RenderIsClipEnabled(pico.renderer)
    pico.SDL_RenderGetClipRect(pico.renderer, byref(clip))
    rgba, blend = [c_ubyte() for _ in range(4)], c_int()
    _sdl(pico.SDL_GetRenderDrawColor(pico.renderer, *[byref(c) for c in rgba]))
    _sdl(pico.SDL_GetRenderDrawBlendMode(pico.renderer, byref(blend)))
    layer = pico.SDL_CreateTexture(pico.renderer, pico.SDL_PIXELFORMAT_RGBA8888,
                                  pico.SDL_TEXTUREACCESS_TARGET, width.value, height.value)
    if not layer:
        raise RuntimeError(pico.SDL_GetError())
    try:
        _sdl(pico.SDL_SetRenderTarget(pico.renderer, layer))
        _sdl(pico.SDL_SetRenderDrawColor(pico.renderer, 0, 0, 0, 0))
        _sdl(pico.SDL_RenderClear(pico.renderer))
        _sdl(pico.SDL_RenderSetScale(pico.renderer, scale_x.value, scale_y.value))
        _sdl(pico.SDL_RenderSetViewport(pico.renderer, byref(viewport)))
        _sdl(pico.SDL_RenderSetClipRect(pico.renderer, byref(clip) if clipped else None))
        draw()
        # RGB = 원화 * (1-거리량) + 공기색 * 거리량 * 원화 알파. 알파는 그대로 둔다.
        fog = pico.SDL_ComposeCustomBlendMode(
            pico.SDL_BLENDFACTOR_DST_ALPHA, pico.SDL_BLENDFACTOR_ONE_MINUS_SRC_ALPHA,
            pico.SDL_BLENDOPERATION_ADD, pico.SDL_BLENDFACTOR_ZERO,
            pico.SDL_BLENDFACTOR_ONE, pico.SDL_BLENDOPERATION_ADD)
        _sdl(pico.SDL_SetRenderDrawBlendMode(pico.renderer, fog))
        _sdl(pico.SDL_SetRenderDrawColor(pico.renderer, *[round(c*amount) for c in color], round(255*amount)))
        _sdl(pico.SDL_RenderSetScale(pico.renderer, 1, 1))
        _sdl(pico.SDL_RenderSetViewport(pico.renderer, None))
        _sdl(pico.SDL_RenderSetClipRect(pico.renderer, None))
        _sdl(pico.SDL_RenderFillRect(pico.renderer, None))
        _sdl(pico.SDL_SetRenderTarget(pico.renderer, target))
        _sdl(pico.SDL_RenderSetScale(pico.renderer, 1, 1))
        _sdl(pico.SDL_RenderSetViewport(pico.renderer, None))
        _sdl(pico.SDL_RenderSetClipRect(pico.renderer, None))
        _sdl(pico.SDL_SetTextureBlendMode(layer, pico.SDL_BLENDMODE_BLEND))
        _sdl(pico.SDL_RenderCopy(pico.renderer, layer, None, None))
    finally:
        _sdl(pico.SDL_SetRenderTarget(pico.renderer, target))
        _sdl(pico.SDL_RenderSetScale(pico.renderer, scale_x.value, scale_y.value))
        _sdl(pico.SDL_RenderSetViewport(pico.renderer, byref(viewport)))
        _sdl(pico.SDL_RenderSetClipRect(pico.renderer, byref(clip) if clipped else None))
        _sdl(pico.SDL_SetRenderDrawColor(pico.renderer, *[c.value for c in rgba]))
        _sdl(pico.SDL_SetRenderDrawBlendMode(pico.renderer, blend.value))
        pico.SDL_DestroyTexture(layer)


def soften_backdrop(radius):
    """배경 합성 뒤에만 초점을 낮춘다. 배우·이동면은 이후 패스에서 선명하게 그린다."""
    target = pico.SDL_GetRenderTarget(pico.renderer)
    width, height = c_int(), c_int()
    sx, sy = c_float(), c_float()
    pico.SDL_RenderGetScale(pico.renderer, byref(sx), byref(sy))
    viewport, clip = pico.SDL_Rect(), pico.SDL_Rect()
    pico.SDL_RenderGetViewport(pico.renderer, byref(viewport))
    clipped = pico.SDL_RenderIsClipEnabled(pico.renderer)
    pico.SDL_RenderGetClipRect(pico.renderer, byref(clip))
    scratch = None
    try:
        if target:
            _sdl(pico.SDL_QueryTexture(target, None, None, byref(width), byref(height)))
            scratch = pico.SDL_CreateTexture(pico.renderer, pico.SDL_PIXELFORMAT_RGBA8888,
                                             pico.SDL_TEXTUREACCESS_TARGET, width.value, height.value)
            if not scratch:
                raise RuntimeError(pico.SDL_GetError())
            _sdl(pico.SDL_SetRenderTarget(pico.renderer, scratch))
            _sdl(pico.SDL_RenderSetScale(pico.renderer, 1, 1))
            _sdl(pico.SDL_RenderCopy(pico.renderer, target, None, None))
            _sdl(pico.SDL_SetRenderTarget(pico.renderer, target))
        else:
            # 단독 레이어 검사처럼 월드 타깃이 없는 출력도 동일하게 처리한다.
            _sdl(pico.SDL_GetRendererOutputSize(pico.renderer, byref(width), byref(height)))
            surface = pico.SDL_CreateRGBSurfaceWithFormat(0, width.value, height.value, 32,
                                                         pico.SDL_PIXELFORMAT_RGBA32)
            if not surface:
                raise RuntimeError(pico.SDL_GetError())
            try:
                _sdl(pico.SDL_RenderReadPixels(pico.renderer, None, pico.SDL_PIXELFORMAT_RGBA32,
                                              surface.contents.pixels, surface.contents.pitch))
                scratch = pico.SDL_CreateTextureFromSurface(pico.renderer, surface)
            finally:
                pico.SDL_FreeSurface(surface)
            if not scratch:
                raise RuntimeError(pico.SDL_GetError())
        _sdl(pico.SDL_RenderSetScale(pico.renderer, 1, 1))
        _sdl(pico.SDL_RenderSetViewport(pico.renderer, None))
        _sdl(pico.SDL_RenderSetClipRect(pico.renderer, None))
        _sdl(pico.SDL_SetTextureScaleMode(scratch, pico.SDL_ScaleModeLinear))
        _sdl(pico.SDL_SetTextureBlendMode(scratch, pico.SDL_BLENDMODE_BLEND))
        # 이미 불투명하게 합성된 배경을 평균하므로 반투명 스프라이트의 검은 테두리가 없다.
        total = 0
        for dx,dy,weight in ((0,0,4),(-1,0,2),(1,0,2),(0,-1,2),(0,1,2),
                             (-1,-1,1),(1,-1,1),(-1,1,1),(1,1,1)):
            total += weight
            _sdl(pico.SDL_SetTextureAlphaMod(scratch, round(255*weight/total)))
            rect = pico.SDL_FRect(dx*radius*sx.value,dy*radius*sy.value,width.value,height.value)
            _sdl(pico.SDL_RenderCopyF(pico.renderer, scratch, None, rect))
    finally:
        _sdl(pico.SDL_SetRenderTarget(pico.renderer, target))
        _sdl(pico.SDL_RenderSetScale(pico.renderer, sx.value, sy.value))
        _sdl(pico.SDL_RenderSetViewport(pico.renderer, byref(viewport)))
        _sdl(pico.SDL_RenderSetClipRect(pico.renderer, byref(clip) if clipped else None))
        if scratch:
            pico.SDL_DestroyTexture(scratch)


def airborne(region, key, room, transform, elapsed, opacity):
    """월드에 고정된 낮은 밀도의 섬유. 방마다 위상이 다르고 화면 경계에서 생성하지 않는다."""
    l, b, r, t = transform.bounds
    origin = ((room[0]+room[2])/2, (room[1]+room[3])/2)
    if region == 'training':
        # 세 구간이 연속된 월드이므로 경계를 걸어도 같은 섬유가 이어져야 한다.
        origin = (0, origin[1])
        key = ''
    cx, cy = transform.center
    shift_x, shift_y = (cx-origin[0])*.28, (cy-origin[1])*.28
    seed = sum((i+1)*ord(c) for i,c in enumerate(region+key))
    drift = elapsed*(9 if region == 'cooling' else 3)
    cell = 150
    for row in range(floor((b-shift_y)/cell)-1, floor((t-shift_y)/cell)+2):
        for col in range(floor((l-shift_x-drift)/cell)-1, floor((r-shift_x-drift)/cell)+2):
            n = (col*73856093 ^ row*19349663 ^ seed) & 0xffff
            if n % 4 == 0:
                continue
            x = col*cell + n%113 + drift + shift_x
            y = row*cell + (n//113)%131 + 6*sin(elapsed*.31+n) + shift_y
            if l < x < r and b < y < t:
                alpha = (.12 + .10*(.5+.5*sin(elapsed*.6+n))) * opacity
                draw_rect(transform, (x,y,x+(4 if n%5 == 0 else 2),y+2), (142,137,121), alpha)
