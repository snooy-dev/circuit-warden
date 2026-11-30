"""방의 빈 공간 합집합을 둘러싸는 판금 프레임. 충돌 조각마다 테두리를 반복하지 않는다."""

from collections import defaultdict
from functools import lru_cache
from math import floor, ceil, hypot
from ctypes import byref, c_int

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl

from .environment_edges import _union, _without
from .environment_platforms import _draw_face
from .environment_silhouette import subtract_openings


@lru_cache(maxsize=64)
def case_edges(openings):
    edges = defaultdict(list)
    for l, b, r, t in openings:
        for axis, coordinate, start, end, side in (
                ('x', l, b, t, -1), ('x', r, b, t, 1),
                ('y', b, l, r, -1), ('y', t, l, r, 1)):
            sample = coordinate + side * .5
            covered = ((d, e) for a, d, c, e in openings if a < sample < c) if axis == 'x' else (
                (a, c) for a, d, c, e in openings if d < sample < e)
            edges[axis, coordinate, side].extend(_without(((start, end),), tuple(covered)))
    return tuple((axis, coordinate, side, start, end)
                 for (axis, coordinate, side), spans in edges.items()
                 for start, end in _union(spans) if end-start >= 40)


def _patch(image, bounds, uv, openings, transform, opacity, color):
    left, bottom, right, top = bounds
    u0, v0, u1, v1 = uv
    for l, b, r, t in subtract_openings(bounds, openings):
        ua, ub = (u0+(x-left)/(right-left)*(u1-u0) for x in (l, r))
        va, vb = (v0+(top-y)/(top-bottom)*(v1-v0) for y in (t, b))
        _draw_face(image, transform, ((l,b,r,t,ua,ub,vb),), opacity, color, v0=va)


def draw_case_frame(openings, image_named, transform, opacity, origin):
    wall = image_named('wall')
    face = image_named('section-roof')
    vl, vb, vr, vt = transform.bounds
    for axis, position, side, start, end in case_edges(openings):
        if axis == 'x':
            if position < vl-36 or position > vr+36 or end < vb or start > vt:
                continue
            l, r = sorted((position, position+side*32))
            bounds = l, start, r, end
            uv = (.94,.20,.99,.88) if side < 0 else (.01,.20,.06,.88)
        else:
            if position < vb-36 or position > vt+36 or end < vl or start > vr:
                continue
            b, t = sorted((position, position+side*28))
            bounds = start, b, end, t
            uv = (.08,.08,.92,.20) if side < 0 else (.08,.87,.92,.97)
        _patch(wall, bounds, uv, openings, transform, opacity, (185,200,214))

    # 큰 몸체를 함께 받치는 가로보와 지지대는 방 좌표의 같은 골조에 붙는다.
    # 작은 충돌 조각마다 프레임을 새로 시작하지 않으며 통로는 정확히 비운다.
    ox, oy = origin
    upright = image_named('equipment-plinth')
    for column in range(floor((vl-ox)/480), ceil((vr-ox)/480)+1):
        x = ox+column*480
        for row in range(floor((vb-oy)/320), ceil((vt-oy)/320)+1):
            y = oy+row*320
            _patch(upright, (x-20,y,x+20,y+320), (.018,.24,.078,.86), openings,
                   transform, opacity*.8, (185,200,214))
    for row in range(floor((vb-oy)/320), ceil((vt-oy)/320)+1):
        y = oy+row*320
        for column in range(floor((vl-ox)/480), ceil((vr-ox)/480)+1):
            x = ox+column*480
            _patch(face, (x-40,y-52,x+440,y), (.0,.80,480/700,.98), openings,
                   transform, opacity*.8, (205,215,227))


@lru_cache(maxsize=64)
def _small_joints(openings):
    points = set()
    for axis, position, _, start, end in case_edges(openings):
        points.update(((position,start),(position,end)) if axis == 'x' else
                      ((start,position),(end,position)))
    return tuple(((x+a)/2,(y+b)/2) for x,y in points for a,b in points
                 if 0 < a-x <= 24 and 0 < abs(b-y) <= 28)


@lru_cache(maxsize=64)
def joint_patches(openings):
    patches = []
    for x,y in _small_joints(openings):
        quads = []
        for column in range(-4,4):
            for row in range(-4,4):
                cell = x+column*8, y+row*8, x+(column+1)*8, y+(row+1)*8
                for l,b,r,t in subtract_openings(cell,openings):
                    quads.append(tuple((px,py,175*max(0,1-hypot(px-x,py-y)/32))
                                       for px,py in ((l,b),(r,b),(r,t),(l,t))))
        patches.append((x,y,tuple(quads)))
    return tuple(patches)


def draw_case_joints(openings, transform, opacity):
    """접촉 그림자는 판금 안에만 남긴다. 빈 통로에는 둥근 암부를 내밀지 않는다."""
    vertices, indices = [], []
    vl,vb,vr,vt = transform.bounds
    for x,y,quads in joint_patches(openings):
        if x+32<vl or x-32>vr or y+32<vb or y-32>vt:
            continue
        for quad in quads:
            first = len(vertices)
            for px,py,alpha in quad:
                point = transform.point(px,py)
                vertices.append(pico.SDL_Vertex(pico.SDL_FPoint(*point),
                    pico.SDL_Color(6,8,11,round(alpha*opacity)),pico.SDL_FPoint(0,0)))
            indices.extend((first,first+1,first+2,first,first+2,first+3))
    if vertices:
        blend = c_int()
        _sdl(pico.SDL_GetRenderDrawBlendMode(pico.renderer, byref(blend)))
        try:
            _sdl(pico.SDL_SetRenderDrawBlendMode(pico.renderer, pico.SDL_BLENDMODE_BLEND))
            _sdl(pico.SDL_RenderGeometry(pico.renderer, None,
                 (pico.SDL_Vertex*len(vertices))(*vertices),len(vertices),
                 (c_int*len(indices))(*indices),len(indices)))
        finally:
            _sdl(pico.SDL_SetRenderDrawBlendMode(pico.renderer, blend.value))
