"""방에서 지정한 부품 단면을 실제 착지 경계에 맞춰 그린다."""

from ctypes import byref, c_float, c_int
from dataclasses import dataclass
from math import floor

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl
from game_framework import draw_rect

from .character import BODY_HEIGHT


@dataclass(frozen=True)
class WalkSection:
    asset: str
    height: int
    ends: tuple = (.15, .15)


def _visible_spans(bounds, art_bottom, solids, doorways):
    left, bottom, right, top = bounds
    covered = [(max(left, a), min(right, c)) for a, b, c, d in solids if b <= top < d and a < right and c > left]
    if art_bottom >= bottom and not covered:
        return ((left, right, art_bottom),)

    # 물리적 판재 밖으로 나가는 부분만 아랫길의 캐릭터 높이와 문을 가리지 않게 자른다.
    headroom = BODY_HEIGHT + 10
    limits = [(a, c, d + headroom) for a, _, c, d in solids if d <= bottom]
    limits.extend((a, c, d) for a, b, c, d in doorways if b < bottom)
    limits = [(max(left, a), min(right, c), min(bottom, low)) for a, c, low in limits
              if left < c and a < right and art_bottom < min(bottom, low)]
    edges = sorted({left, right, *(x for a, c in covered for x in (a, c)),
                    *(x for a, c, _ in limits for x in (a, c))})
    spans = []
    for a, c in zip(edges, edges[1:]):
        if any(x < c and a < end for x, end in covered):
            continue
        low = max((limit for x, end, limit in limits if x < c and a < end), default=art_bottom)
        if spans and spans[-1][1:] == (a, low):
            spans[-1] = (spans[-1][0], c, low)
        else:
            spans.append((a, c, low))
    return tuple(spans)


def _strips(left, right, image, height, ends):
    span = right - left
    if image.w < 3:
        return ((left, right, 0, image.w),)
    lead, tail = (max(1, round(image.w * part)) for part in ends)
    lead = min(lead, image.w - 2)
    tail = min(tail, image.w - lead - 1)
    scale = height / image.h
    l_end = left + min(span * .225, max(7, lead * scale))
    r_end = right - min(span * .225, max(7, tail * scale))
    return ((left, l_end, 0, lead), (l_end, r_end, lead, image.w-tail), (r_end, right, image.w-tail, image.w))


def _draw_face(image, transform, quads, opacity, color=(255,255,255)):
    """반해상도에서도 공유 모서리가 붙도록 세 조각을 같은 텍스처 메시로 합성한다."""
    if not quads:
        return
    vertices, indices = [], []
    scale_x, scale_y = c_float(), c_float()
    pico.SDL_RenderGetScale(pico.renderer, byref(scale_x), byref(scale_y))
    sx, sy = scale_x.value, scale_y.value
    color = pico.SDL_Color(*color, round(opacity*255))
    for left, bottom, right, top, u0, u1, v in quads:
        x0, y0 = transform.point(left, top)
        x1, y1 = transform.point(right, bottom)
        # 공통 모서리를 월드 렌더 타깃의 실제 픽셀에 한 번만 투영한다.
        x0, x1 = (floor(x*sx + .0001) for x in (x0, x1))
        y0, y1 = (floor(y*sy + .0001) for y in (y0, y1))
        first = len(vertices)
        vertices.extend(pico.SDL_Vertex(pico.SDL_FPoint(x, y), color, pico.SDL_FPoint(u, v))
                        for x,y,u,v in ((x0,y0,u0,0), (x1,y0,u1,0), (x1,y1,u1,v), (x0,y1,u0,v)))
        indices.extend((first, first+1, first+2, first, first+2, first+3))
    blend = c_int()
    _sdl(pico.SDL_GetTextureBlendMode(image.texture, byref(blend)))
    try:
        _sdl(pico.SDL_SetTextureBlendMode(image.texture, pico.SDL_BLENDMODE_BLEND))
        _sdl(pico.SDL_RenderSetScale(pico.renderer, 1, 1))
        _sdl(pico.SDL_RenderGeometry(pico.renderer, image.texture,
                                     (pico.SDL_Vertex*len(vertices))(*vertices), len(vertices),
                                     (c_int*len(indices))(*indices), len(indices)))
    finally:
        try:
            _sdl(pico.SDL_RenderSetScale(pico.renderer, sx, sy))
        finally:
            _sdl(pico.SDL_SetTextureBlendMode(image.texture, blend.value))


def draw_walk_section(bounds, section, image_named, transform, opacity, *, solids=(), doorways=()):
    """원화 상단에서 착지면을 잡고 원화의 양끝을 한 번씩만 배치한다."""
    left, bottom, right, top = bounds
    view = transform.bounds
    if view is None:
        return
    view_left, view_bottom, view_right, view_top = view
    # 이미 두꺼운 충돌 판재에는 원화 전체를 실제 두께에 맞춘다.
    height = max(section.height, top-bottom)
    art_bottom = top - height
    if right <= view_left or left >= view_right or top <= view_bottom or art_bottom >= view_top:
        return
    image = image_named(section.asset)
    spans = _visible_spans(bounds, art_bottom, solids, doorways)
    quads = []
    for a, c, sx0, sx1 in _strips(left, right, image, height, section.ends):
        if c <= view_left or a >= view_right:
            continue
        sample = (sx1-sx0)/(c-a)
        for x, end, low in spans:
            l, r = max(x, a), min(end, c)
            if l >= r or low >= view_top:
                continue
            u0 = (sx0 + (l-a)*sample) / image.w
            u1 = (sx0 + (r-a)*sample) / image.w
            quads.append((l, low, r, top, u0, u1, (top-low)/height))
    color = (205,214,213) if section.asset == 'walk-fin' else (255,255,255)
    _draw_face(image, transform, quads, opacity, color)


def draw_mounts(bounds, transform, opacity):
    """얇은 선반 뒤의 후판 체결 귀. 아랫길을 막는 전면 기둥으로 보이지 않게 짧게 둔다."""
    l,b,r,t = bounds
    if r-l < 70 or t-b > 65:
        return
    for x in (l+18,r-26):
        draw_rect(transform, (x,b-24,x+8,t-5), (38,44,47), opacity)
        draw_rect(transform, (x,b-24,x+2,t-5), (73,77,74), opacity)
        draw_rect(transform, (x+2,b-20,x+6,b-16), (92,91,81), opacity)
        draw_rect(transform, (x+8,b-10,x+18,b-5), (45,50,51), opacity)
