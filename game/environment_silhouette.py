"""방 전체의 강판 안쪽을 하나의 곡선 암부로 묶는다. 충돌 형상은 건드리지 않는다."""

from ctypes import byref, c_int
from functools import lru_cache
from math import ceil, floor, sin, sqrt

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl


CHUNK = 384
GRID = 8
DARK = (6, 8, 11)
TRANSITION = 144
OPAQUE_DEPTH = 360
FIELD_REACH = OPAQUE_DEPTH + 168


def subtract_openings(bounds, openings):
    """빈 통로를 정확히 뺀 겹치지 않는 사각형들. 보간도 이 경계 밖으로 나가지 않는다."""
    pieces = [bounds]
    for a, d, c, e in openings:
        result = []
        for l, b, r, t in pieces:
            if a >= r or c <= l or d >= t or e <= b:
                result.append((l, b, r, t))
                continue
            x0, y0, x1, y1 = max(l, a), max(b, d), min(r, c), min(t, e)
            result.extend(rect for rect in ((l, b, x0, t), (x1, b, r, t),
                                           (x0, b, x1, y0), (x0, y1, x1, t))
                          if rect[0] < rect[2] and rect[1] < rect[3])
        pieces = result
    return tuple(pieces)


@lru_cache(maxsize=64)
def playable_space(rooms, solids):
    return tuple(piece for room in rooms for piece in subtract_openings(room, solids))


def _distance(x, y, openings):
    nearest = 1000000.
    for l, b, r, t in openings:
        dx, dy = max(l-x, 0, x-r), max(b-y, 0, y-t)
        if not dx and not dy:
            return 0.
        nearest = min(nearest, dx*dx+dy*dy)
    return sqrt(nearest)


def darkness(x, y, openings):
    """노출면의 얇은 재질은 남기고 블록 크기보다 넓게 평균한 거리장으로 암부를 만든다."""
    return _darkness(x, y, lambda px, py: _distance(px, py, openings))


def _darkness(x, y, distance_at):
    distance = distance_at(x, y)
    if distance <= 10:
        return 0
    if distance >= OPAQUE_DEPTH:
        return 255
    # 같은 방 좌표의 넓고 비대칭인 곡선. 타일/에셋 경계에서 패턴을 다시 시작하지 않는다.
    depth = distance * .24
    for dx, dy, weight in ((-168, 0, .12), (168, 0, .12), (0, -120, .12), (0, 120, .12),
                           (-112, -84, .07), (112, -84, .07), (-112, 84, .07), (112, 84, .07)):
        depth += distance_at(x+dx, y+dy) * weight
    contour = 65 + 16*sin(x/257 + y/419) + 10*sin(x/613-y/281)
    amount = min((distance-10)/16, (depth-contour)/TRANSITION)
    amount = max(0., min(1., amount))
    return round(255 * amount * amount * (3-2*amount))


def _axis(start, end):
    return (start, *(i*GRID for i in range(floor(start/GRID)+1, ceil(end/GRID))), end)


@lru_cache(maxsize=256)
def silhouette_mesh(openings, bounds):
    """한 번 만든 월드 좌표 메시를 카메라 이동 동안 재사용한다."""
    vertices, indices, lookup = [], [], {}
    l, b, r, t = bounds
    # 충분히 깊은 곳에서만 완전 검정으로 생략하며 평균장의 가장 먼 표본은 168이다.
    # 먼 방의 빈 사각형은 이 청크에 영향을 줄 수 없다.
    nearby = tuple(rect for rect in openings if
                   rect[0] < r+FIELD_REACH and rect[2] > l-FIELD_REACH and rect[1] < t+FIELD_REACH and rect[3] > b-FIELD_REACH)

    @lru_cache(maxsize=None)
    def distance_at(x, y):
        return _distance(x, y, nearby)

    def vertex(x, y):
        point = (x, y)
        if point not in lookup:
            lookup[point] = len(vertices)
            vertices.append((x, y, _darkness(x, y, distance_at)))
        return lookup[point]

    for l, b, r, t in subtract_openings(bounds, openings):
        xs, ys = _axis(l, r), _axis(b, t)
        for bottom, top in zip(ys, ys[1:]):
            opaque_start = None
            for left, right in zip(xs, xs[1:]):
                a, c, d, e = (vertex(x, y) for x, y in
                              ((left, bottom), (right, bottom), (right, top), (left, top)))
                alphas = tuple(vertices[i][2] for i in (a, c, d, e))
                if min(alphas) == 255:
                    if opaque_start is None:
                        opaque_start = left
                    continue
                if opaque_start is not None:
                    q, s, u, v = (vertex(x, y) for x, y in
                                  ((opaque_start, bottom), (left, bottom), (left, top), (opaque_start, top)))
                    indices.extend((q, s, u, q, u, v))
                    opaque_start = None
                if max(alphas):
                    indices.extend((a, c, d, a, d, e))
            if opaque_start is not None:
                a, c, d, e = (vertex(x, y) for x, y in
                              ((opaque_start, bottom), (r, bottom), (r, top), (opaque_start, top)))
                indices.extend((a, c, d, a, d, e))
    # 깊은 검정은 가로 띠로 합치고 투명 영역의 정점은 버린다. 매 프레임 변환량은
    # 방 전체의 격자 면적이 아니라 실제로 보이는 곡선과 검정 띠의 수에 비례한다.
    used = sorted(set(indices))
    remap = {old: new for new, old in enumerate(used)}
    return tuple(vertices[i] for i in used), (c_int*len(indices))(*(remap[i] for i in indices))


def draw_silhouette(openings, transform, opacity, *, horizontal_limits=None):
    """이미 불투명한 지형 위에만 검은 덩어리를 덧그린다. 배경 복사/투명 절삭은 없다."""
    l, b, r, t = transform.bounds
    blend = c_int()
    _sdl(pico.SDL_GetRenderDrawBlendMode(pico.renderer, byref(blend)))
    try:
        _sdl(pico.SDL_SetRenderDrawBlendMode(pico.renderer, pico.SDL_BLENDMODE_BLEND))
        for col in range(floor(l/CHUNK), ceil(r/CHUNK)):
            for row in range(floor(b/CHUNK), ceil(t/CHUNK)):
                left, right = col*CHUNK, (col+1)*CHUNK
                if horizontal_limits is not None:
                    left, right = max(left, horizontal_limits[0]), min(right, horizontal_limits[1])
                if left >= right:
                    continue
                points, indices = silhouette_mesh(openings, (left, row*CHUNK, right, (row+1)*CHUNK))
                if not indices:
                    continue
                vertices = (pico.SDL_Vertex*len(points))()
                for vertex, (x, y, alpha) in zip(vertices, points):
                    vertex.position.x, vertex.position.y = transform.point(x, y)
                    vertex.color = pico.SDL_Color(*DARK, round(alpha*opacity))
                _sdl(pico.SDL_RenderGeometry(pico.renderer, None, vertices, len(vertices),
                                             indices, len(indices)))
    finally:
        _sdl(pico.SDL_SetRenderDrawBlendMode(pico.renderer, blend.value))
