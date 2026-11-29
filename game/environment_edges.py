"""실제 방 외곽의 착지 단면과 천장에 이어진 판재를 그린다."""

from collections import defaultdict
from ctypes import byref, c_int
from dataclasses import dataclass, replace
from functools import lru_cache

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl


MIN_SPAN = 72
MIN_DEPTH = 34
LIP = 0
FULL = (0., 0., 1., 1.)

# 접힘과 체결부를 피한 프리즈 구간, 그리고 상하 테두리를 뺀 세로 판재의 접힌 면.
QUIET = {
    'power': {'section-roof': (.04, 0., .51, 1.), 'section-foot': (.16, 0., .60, 1.),
              'wall': (.042, .24, .23, .74)},
    'storage': {'section-roof': (.03, 0., .61, 1.), 'section-foot': (.28, 0., .67, 1.),
                'wall': (.025, .23, .22, .77)},
    'cooling': {'section-roof': (.02, 0., .58, 1.), 'section-foot': (.09, 0., .52, 1.),
                'wall': (.052, .22, .27, .65)},
    'training': {'section-roof': (.03, 0., .41, 1.), 'section-foot': (.03, 0., .62, 1.),
                 'wall': (.022, .27, .23, .79)},
}


@dataclass(frozen=True)
class Section:
    asset: str
    canvas: tuple
    pieces: tuple
    featured: bool = False
    flip_x: bool = False
    recessed: bool = False


def _union(spans):
    merged = []
    for left, right in sorted(spans):
        if merged and left <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(right, merged[-1][1]))
        elif left < right:
            merged.append((left, right))
    return tuple(merged)


def _overlap(first, second):
    return tuple((max(a, c), min(b, d)) for a, b in first for c, d in second
                 if a < d and c < b)


def _without(spans, cuts):
    for a, b in cuts:
        spans = tuple(part for l, r in spans for part in ((l, min(r, a)), (max(l, b), r))
                      if part[0] < part[1])
    return spans


def _row(rects, y):
    return _union((left, right) for left, bottom, right, top in rects if bottom < y < top)


@lru_cache(maxsize=64)
def grounded_solids(solids, floor):
    """바닥 몸체와 상단의 실장 턱을 따라가고 공중 레일은 제외한다."""
    joined = []
    for bounds in sorted(solids, key=lambda rect: rect[1]):
        left, bottom, right, _ = bounds
        if bottom <= floor or any(left < r and l < right and bottom <= top for l, _, r, top in joined):
            joined.append(bounds)
    return tuple(joined)


def _faces(solids, structural, footprint, *, min_span=MIN_SPAN, two_sides=False):
    faces = defaultdict(list)
    for l, b, r, t in structural:
        if r - l < min_span or (footprint and r - l < (t - b) * 1.15):
            continue
        faces[t, -1].append((l, r))
        if two_sides:
            faces[b, 1].append((l, r))
    for (y, direction), spans in faces.items():
        playable_y = y - direction * .5
        spans = _without(_union(spans), _row(solids, playable_y))
        if footprint:
            spans = _overlap(spans, _row(footprint, playable_y))
        for left, right in spans:
            if right - left >= min_span:
                yield left, right, y, direction


def _backing(left, right, lip, direction, depth, solids, footprint, doorways, floor, *,
             inset=LIP, minimum=MIN_DEPTH):
    """입술을 시작점으로 연속된 판재만 남기고 방 안과 문을 잘라 낸다."""
    cuts = {0, inset, minimum, depth}
    for a, b, c, d in (*solids, *footprint, *doorways):
        if left < c and a < right:
            cuts.update(value for y in (b, d) if 0 < (value := (y - lip) * direction) < depth)
    # 바닥 충돌체가 끝나는 높이 아래는 같은 판재를 화면 끝 쪽으로 이어 준다.
    if not footprint and 0 < (edge := lip - floor) < depth:
        cuts.add(edge)

    attached = ((left, right),)
    deep_enough = ()
    fragments = defaultdict(list)
    cuts = sorted(cuts)
    for first, second in zip(cuts, cuts[1:]):
        y = lip + direction * (first + second) / 2
        solid_row = _row(solids, y)
        if footprint:
            unbacked = _without(_row(footprint, y), solid_row)
            attached = _without(attached, unbacked)
        elif y > floor:
            attached = _overlap(attached, solid_row)
        # 문 여유 영역이 충돌 판재와 겹치면 실제 개구부의 빈 폭만 잘라 낸다.
        open_doorways = _without(_row(doorways, y), solid_row)
        attached = _without(attached, open_doorways)
        if not attached:
            break
        if second == minimum:
            deep_enough = attached
        if first < inset:
            continue
        bottom, top = sorted((lip + direction * first, lip + direction * second))
        for span in attached:
            fragments[span].append((bottom, top))

    return tuple((l, b, r, t) for span, bands in fragments.items()
                 for l, r in _overlap((span,), deep_enough) for b, t in _union(bands))


def _swap_axes(bounds):
    l, b, r, t = bounds
    return (b, l, t, r)


def _side_sections(solids, structural, footprint, doorways):
    """바닥 단차와 외벽의 끝에서 판재가 접히는 넓은 안쪽 면을 그린다."""
    outer = {(min(rect[0] for rect in structural), 1), (max(rect[2] for rect in structural), -1)}
    solids, structural, footprint, doorways = (
        tuple(map(_swap_axes, rects)) for rects in (solids, structural, footprint, doorways))
    for low, high, side, direction in _faces(solids, structural, footprint, min_span=32, two_sides=True):
        # 비전원 구역의 바깥 면은 내측과 같은 얇은 벽에 겹쳐 보이므로 내부 단면만 그린다.
        if not footprint and (side, direction) in outer:
            continue
        depth = min(58, max(16, (high-low)*.25))
        a, c = sorted((side, side+depth*direction))
        pieces = _backing(low, high, side, direction, depth, solids if footprint else structural,
                          footprint, doorways, float('-inf'), inset=0, minimum=8)
        if pieces:
            neighbors = _row(solids, side-direction*.5)
            recessed = (any(a < low-.5 < b for a, b in neighbors)
                        and any(a < high+.5 < b for a, b in neighbors))
            yield Section('wall', (a, low, c, high), tuple(map(_swap_axes, pieces)),
                          flip_x=direction < 0, recessed=recessed)


def _feature(sections):
    """방에서 한 넓은 판재만 부품 체결부가 있는 원화 전폭을 사용한다."""
    candidates = [(index, bounds) for index, section in enumerate(sections)
                  for bounds in section.pieces if bounds[2]-bounds[0] >= 310 and bounds[3]-bounds[1] >= 62]
    if candidates:
        def emphasis(candidate):
            index, (left, bottom, right, top) = candidate
            roof_priority = 1.15 if sections[index].asset == 'section-roof' else 1.
            return (right-left) * (top-bottom) * roof_priority

        index, _ = max(candidates, key=emphasis)
        selected = sections[index]
        _, bottom, _, top = selected.canvas
        # 이미지 샘플이 다른 잘린 조각까지 넘치지 않게 전체 유효 면 폭을 사용한다.
        left = min(piece[0] for piece in selected.pieces)
        right = max(piece[2] for piece in selected.pieces)
        sections[index] = replace(selected, canvas=(left, bottom, right, top), featured=True)


@lru_cache(maxsize=64)
def sections(solids, floor, rim=(), footprint=(), doorways=()):
    structural = rim if footprint else grounded_solids(solids, floor)
    if not structural:
        return ()
    result = []
    base_left = min(rect[0] for rect in structural)
    base_right = max(rect[2] for rect in structural)
    for left, right, y, direction in _faces(solids, structural, footprint, two_sides=bool(footprint)):
        roof = direction == 1
        # 한 방의 모든 단차가 같은 원화 좌표를 쓴다. 작은 발판마다 체결부가 반복되지 않는다.
        x0, x1 = base_left, base_right
        depth = min(172 if roof else 194, max(92, (x1 - x0) * .12))
        b, t = sorted((y, y + depth * direction))
        pieces = _backing(left, right, y, direction, depth, solids if footprint else structural,
                          footprint, doorways, floor)
        if pieces:
            result.append(Section('section-roof' if roof else 'section-foot', (x0, b, x1, t), pieces))
    _feature(result)
    return (*result, *_side_sections(solids, structural, footprint, doorways))


def _crop(image, canvas, piece, window, flip_x):
    left, bottom, right, top = canvas
    l, b, r, t = piece
    a, d, c, e = window
    x0, x1 = round(a*image.w), round(c*image.w)
    y0, y1 = round(d*image.h), round(e*image.h)
    w, h = (x1-x0)/(right-left), (y1-y0)/(top-bottom)
    start, end = (right-r, right-l) if flip_x else (l-left, r-left)
    x = min(x1-1, x0+round(start*w))
    y = min(y1-1, y0+round((top-t)*h))
    return x, y, max(1, x0+round(end*w)-x), max(1, y0+round((top-b)*h)-y)


def draw_sections(solids, room, image_named, transform, opacity, *, rim=(), footprint=(), doorways=(), region='power'):
    vl, vb, vr, vt = transform.bounds
    for section in sections(solids, room[1], tuple(rim), tuple(footprint), tuple(doorways)):
        for l, b, r, t in section.pieces:
            if vl < r and l < vr and vb < t and b < vt:
                image = image_named(section.asset)
                bounds = (l, b, r, t)
                shade = opacity * (.43 if section.recessed else .68) if section.asset == 'wall' else opacity
                window = FULL if section.featured else QUIET[region][section.asset]
                if section.asset in ('section-roof', 'section-foot'):
                    # 착지 립 아래의 몸체에는 원화 상단 먼지와 접힘을 다시 반복하지 않는다.
                    window = (window[0], max(window[1], .14), window[2], window[3])
                source = _crop(image, section.canvas, bounds, window, section.flip_x)
                _draw_joined_section(image, transform, bounds, shade, source, section)


def _draw_joined_section(image, transform, bounds, opacity, source, section):
    """절단면은 유지하고 깊은 끝과 조각 끝은 같은 불투명 몸체에 이어 준다."""
    l, b, r, t = bounds
    x, y, w, h = source
    vertices, indices = [], []
    fractions = (0., .12, .5, .88, 1.)
    for row, v in enumerate(fractions):
        for col, u in enumerate(fractions):
            px, py = transform.point(l+(r-l)*u, t-(t-b)*v)
            if section.asset == 'wall':
                depth = 1-u if section.flip_x else u
            else:
                depth = 1-v if section.asset == 'section-roof' else v
            # 뒤에는 같은 금속 몸체가 있으므로 조각 끝의 색 차이도 부드럽게 잇는다.
            fade = max(0., min(1., (1-depth)/.30))
            seam_distance = min(v, 1-v)*(t-b) if section.asset == 'wall' else min(u, 1-u)*(r-l)
            seam = max(0., min(1., seam_distance/48))
            fade *= seam*seam*(3-2*seam)
            tu = (x+w*(1-u if section.flip_x else u))/image.w
            tv = (y+h*v)/image.h
            vertices.append(pico.SDL_Vertex(pico.SDL_FPoint(px, py),
                            pico.SDL_Color(255, 255, 255, round(255*opacity*fade)), pico.SDL_FPoint(tu, tv)))
            if row < 4 and col < 4:
                i = row*5+col
                indices.extend((i, i+1, i+6, i, i+6, i+5))
    blend = c_int()
    _sdl(pico.SDL_GetTextureBlendMode(image.texture, byref(blend)))
    try:
        _sdl(pico.SDL_SetTextureBlendMode(image.texture, pico.SDL_BLENDMODE_BLEND))
        _sdl(pico.SDL_RenderGeometry(pico.renderer, image.texture,
              (pico.SDL_Vertex*len(vertices))(*vertices), len(vertices),
              (c_int*len(indices))(*indices), len(indices)))
    finally:
        _sdl(pico.SDL_SetTextureBlendMode(image.texture, blend.value))
