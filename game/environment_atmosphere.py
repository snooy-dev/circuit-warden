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


class AtmosphereTarget:
    def __init__(self):
        self.texture = None
        self.size = None

    def get(self, width, height):
        if self.size != (width, height):
            texture = pico.SDL_CreateTexture(pico.renderer, pico.SDL_PIXELFORMAT_RGBA32,
                                             pico.SDL_TEXTUREACCESS_TARGET, width, height)
            if not texture:
                raise RuntimeError(pico.SDL_GetError())
            self.close()
            self.texture, self.size = texture, (width, height)
        return self.texture

    def close(self):
        if self.texture:
            pico.SDL_DestroyTexture(self.texture)
            self.texture = self.size = None


def _read_rgba(width, height):
    pixels = bytearray(width * height * 4)
    data = (c_ubyte * len(pixels)).from_buffer(pixels)
    _sdl(pico.SDL_RenderReadPixels(pico.renderer, None, pico.SDL_PIXELFORMAT_RGBA32, data, width * 4))
    return pixels, data


def _software_fog(layer, target, width, height, amount, color):
    pixels, data = _read_rgba(width, height)
    alpha = pixels[3::4]
    # 소프트웨어 렌더러에서는 부품이 차지하는 첫 픽셀과 마지막 픽셀 사이만 합성한다.
    first = len(alpha) - len(alpha.lstrip(b'\0'))
    last = len(alpha.rstrip(b'\0'))
    if first >= last:
        return
    alpha = alpha[first:last]
    strength = round(255 * amount)
    dim = bytes(round(v * (255 - strength) / 255) for v in range(256))
    for channel, tint in enumerate(color):
        tinted_air = round(tint * amount)
        fog = bytes(round(v * tinted_air / 255) for v in range(256))
        # 각 바이트의 합은 255 이하라 채널 전체를 더해도 이웃 픽셀에 자리올림이 없다.
        channel_pixels = slice(4 * first + channel, 4 * last + channel, 4)
        shaded = int.from_bytes(pixels[channel_pixels].translate(dim), 'little')
        air = int.from_bytes(alpha.translate(fog), 'little')
        pixels[channel_pixels] = (shaded + air).to_bytes(len(alpha), 'little')
    _sdl(pico.SDL_SetRenderTarget(pico.renderer, target))
    _sdl(pico.SDL_UpdateTexture(layer, None, data, width * 4))


def atmospheric_pass(buffer, draw, amount, color=(65, 81, 99)):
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
    layer = buffer.get(width.value, height.value)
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
        _sdl(pico.SDL_RenderSetScale(pico.renderer, 1, 1))
        _sdl(pico.SDL_RenderSetViewport(pico.renderer, None))
        _sdl(pico.SDL_RenderSetClipRect(pico.renderer, None))
        if pico.SDL_SetRenderDrawBlendMode(pico.renderer, fog) == 0:
            _sdl(pico.SDL_SetRenderDrawColor(pico.renderer, *[round(c*amount) for c in color], round(255*amount)))
            _sdl(pico.SDL_RenderFillRect(pico.renderer, None))
        else:
            _software_fog(layer, target, width.value, height.value, amount, color)
        _sdl(pico.SDL_SetRenderTarget(pico.renderer, target))
        _sdl(pico.SDL_RenderSetScale(pico.renderer, 1, 1))
        _sdl(pico.SDL_RenderSetViewport(pico.renderer, None))
        _sdl(pico.SDL_RenderSetClipRect(pico.renderer, None))
        _sdl(pico.SDL_SetTextureBlendMode(layer, pico.SDL_BLENDMODE_BLEND))
        _sdl(pico.SDL_SetTextureAlphaMod(layer, 255))
        _sdl(pico.SDL_RenderCopy(pico.renderer, layer, None, None))
    finally:
        _sdl(pico.SDL_SetRenderTarget(pico.renderer, target))
        _sdl(pico.SDL_RenderSetScale(pico.renderer, scale_x.value, scale_y.value))
        _sdl(pico.SDL_RenderSetViewport(pico.renderer, byref(viewport)))
        _sdl(pico.SDL_RenderSetClipRect(pico.renderer, byref(clip) if clipped else None))
        _sdl(pico.SDL_SetRenderDrawColor(pico.renderer, *[c.value for c in rgba]))
        _sdl(pico.SDL_SetRenderDrawBlendMode(pico.renderer, blend.value))


def soften_backdrop(buffer, radius):
    """배경 합성 뒤에만 초점을 낮춘다. 배우·이동면은 이후 패스에서 선명하게 그린다."""
    target = pico.SDL_GetRenderTarget(pico.renderer)
    width, height = c_int(), c_int()
    sx, sy = c_float(), c_float()
    pico.SDL_RenderGetScale(pico.renderer, byref(sx), byref(sy))
    viewport, clip = pico.SDL_Rect(), pico.SDL_Rect()
    pico.SDL_RenderGetViewport(pico.renderer, byref(viewport))
    clipped = pico.SDL_RenderIsClipEnabled(pico.renderer)
    pico.SDL_RenderGetClipRect(pico.renderer, byref(clip))
    try:
        if target:
            _sdl(pico.SDL_QueryTexture(target, None, None, byref(width), byref(height)))
            scratch = buffer.get(width.value, height.value)
            _sdl(pico.SDL_SetRenderTarget(pico.renderer, scratch))
            _sdl(pico.SDL_RenderSetScale(pico.renderer, 1, 1))
            _sdl(pico.SDL_RenderSetViewport(pico.renderer, None))
            _sdl(pico.SDL_RenderSetClipRect(pico.renderer, None))
            _sdl(pico.SDL_RenderCopy(pico.renderer, target, None, None))
            _sdl(pico.SDL_SetRenderTarget(pico.renderer, target))
        else:
            # 단독 레이어 검사처럼 월드 타깃이 없는 출력도 동일하게 처리한다.
            _sdl(pico.SDL_GetRendererOutputSize(pico.renderer, byref(width), byref(height)))
            scratch = buffer.get(width.value, height.value)
            _, data = _read_rgba(width.value, height.value)
            _sdl(pico.SDL_UpdateTexture(scratch, None, data, width.value * 4))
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
