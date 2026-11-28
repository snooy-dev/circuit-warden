"""실제 방 외곽의 착지 단면과 천장에 이어진 판재를 그린다."""

from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache

from game_framework import draw_image


MIN_SPAN = 72
MIN_DEPTH = 34
LIP = 3


@dataclass(frozen=True)
class Section:
    asset: str
    canvas: tuple
    pieces: tuple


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


def _faces(solids, structural, footprint):
    faces = defaultdict(list)
    for l, b, r, t in structural:
        if r - l < MIN_SPAN or (footprint and r - l < (t - b) * 1.15):
            continue
        faces[t, -1].append((l, r))
        if footprint:
            faces[b, 1].append((l, r))
    for (y, direction), spans in faces.items():
        playable_y = y - direction * .5
        spans = _without(_union(spans), _row(solids, playable_y))
        if footprint:
            spans = _overlap(spans, _row(footprint, playable_y))
        for left, right in spans:
            if right - left >= MIN_SPAN:
                yield left, right, y, direction


def _backing(left, right, lip, direction, depth, solids, footprint, doorways, floor):
    """입술을 시작점으로 연속된 판재만 남기고 방 안과 문을 잘라 낸다."""
    cuts = {0, LIP, MIN_DEPTH, depth}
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
        if footprint:
            unbacked = _without(_row(footprint, y), _row(solids, y))
            attached = _without(attached, unbacked)
        elif y > floor:
            attached = _overlap(attached, _row(solids, y))
        attached = _without(attached, _row(doorways, y))
        if not attached:
            break
        if second == MIN_DEPTH:
            deep_enough = attached
        if first < LIP:
            continue
        bottom, top = sorted((lip + direction * first, lip + direction * second))
        for span in attached:
            fragments[span].append((bottom, top))

    return tuple((l, b, r, t) for span, bands in fragments.items()
                 for l, r in _overlap((span,), deep_enough) for b, t in _union(bands))


@lru_cache(maxsize=64)
def sections(solids, floor, rim=(), footprint=(), doorways=()):
    structural = rim if footprint else grounded_solids(solids, floor)
    if not structural:
        return ()
    result = []
    base_left = min(rect[0] for rect in structural)
    base_right = max(rect[2] for rect in structural)
    for left, right, y, direction in _faces(solids, structural, footprint):
        roof = direction == 1
        # 한 방의 모든 단차가 같은 원화 좌표를 쓴다. 작은 발판마다 체결부가 반복되지 않는다.
        x0, x1 = base_left, base_right
        depth = min(146 if roof else 164, max(86, (x1 - x0) * .10))
        b, t = sorted((y, y + depth * direction))
        pieces = _backing(left, right, y, direction, depth, solids if footprint else structural,
                          footprint, doorways, floor)
        if pieces:
            result.append(Section('section-roof' if roof else 'section-foot', (x0, b, x1, t), pieces))
    return tuple(result)


def _crop(image, canvas, piece):
    left, bottom, right, top = canvas
    l, b, r, t = piece
    w = image.w / (right - left)
    h = image.h / (top - bottom)
    x = min(image.w - 1, round((l - left) * w))
    y = min(image.h - 1, round((top - t) * h))
    return x, y, max(1, round((r - left) * w) - x), max(1, round((top - b) * h) - y)


def draw_sections(solids, room, image_named, transform, opacity, *, rim=(), footprint=(), doorways=()):
    vl, vb, vr, vt = transform.bounds
    for section in sections(solids, room[1], tuple(rim), tuple(footprint), tuple(doorways)):
        for l, b, r, t in section.pieces:
            if vl < r and l < vr and vb < t and b < vt:
                image = image_named(section.asset)
                bounds = (l, b, r, t)
                draw_image(image, transform, bounds, opacity, source=_crop(image, section.canvas, bounds))
