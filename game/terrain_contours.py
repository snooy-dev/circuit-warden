"""지형 합집합의 노출된 모서리를 화면과 충돌에서 같은 둥근 단면으로 깎는다."""

from dataclasses import dataclass, replace
from functools import cached_property
from math import ceil, inf, nextafter, sqrt


def _intersects(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


@dataclass(frozen=True)
class Bevel:
    x: float
    y: float
    sx: int
    sy: int
    width: int
    height: int

    def _strip(self, start, end, width):
        x = self.x + self.sx * width
        y1, y2 = self.y + self.sy * start, self.y + self.sy * end
        return min(self.x, x), min(y1, y2), max(self.x, x), max(y1, y2)

    @cached_property
    def bounds(self):
        return self._strip(0, self.height, self.width)

    @cached_property
    def cuts(self):
        # 두 직선에 접하는 1/4 타원. 같은 1월드 단위 띠를 그림과 충돌에
        # 사용해 대각선 절곡이나 그림 밖에 남는 보이지 않는 턱을 만들지 않는다.
        count = ceil(self.height)
        return tuple(self._strip(i * self.height / count, (i + 1) * self.height / count,
                     min(self.width, ceil(self.width *
                         (1 - sqrt(1 - (1 - (i + .5) / count) ** 2)))))
                     for i in range(count))


def _extent(origin, sign, intervals):
    end = 0
    spans = ((a - origin, b - origin) if sign == 1 else (origin - b, origin - a)
             for a, b in intervals)
    for start, stop in sorted(spans):
        if start > end:
            break
        end = max(end, stop)
    return end


def bevels(rects, protected=()):
    rects = tuple(dict.fromkeys(rects))
    neighbors = {x: [rect for rect in rects if rect[0] <= x <= rect[2]]
                 for x in {edge for l, _, r, _ in rects for edge in (l, r)}}
    result = {}
    paired_tops = set()
    for rect in rects:
        l, b, r, t = rect
        w, h = r - l, t - b
        top_corners = []
        for x, sx in ((l, 1), (r, -1)):
            for y, sy in ((b, 1), (t, -1)):
                # 꼭짓점 양쪽의 바로 다음 좌표로 네 사분면의 합집합 점유를 읽는다.
                touching = [other for other in neighbors[x] if other[1] <= y <= other[3]]
                occupied = sum(any(a <= px <= c and b0 <= py <= d for a, b0, c, d in touching)
                               for px in (nextafter(x, -inf), nextafter(x, inf))
                               for py in (nextafter(y, -inf), nextafter(y, inf)))
                if occupied != 1:
                    continue
                # 맵 외곽의 좁은 판재도 본체와 맞닿은 만큼 실제 단면이 이어진다.
                inside_x, inside_y = nextafter(x, sx * inf), nextafter(y, sy * inf)
                span_w = _extent(x, sx, ((a, c) for a, b0, c, d in rects if b0 <= inside_y <= d))
                span_h = _extent(y, sy, ((b0, d) for a, b0, c, d in neighbors[x]
                                         if a <= inside_x <= c))
                if sy == 1 and span_h < 65:
                    continue
                factor = .85 + ((round(x) * 31 + round(y) * 17) % 26) / 100
                width = min(w, round(min(24, span_w / 5, span_h * .45) * factor))
                height = min(h, round(min(18, span_h * .28, span_w * .15) * factor))
                if min(width, height) < 4:
                    continue
                corner = Bevel(x, y, sx, sy, width, height)
                if any(_intersects(corner.bounds, zone) for zone in protected):
                    continue
                # 절단할 두 외곽 변의 바로 바깥에 이웃 지형이 붙으면 접합부를 남긴다.
                x1, y1, x2, y2 = corner.bounds
                edge_x = nextafter(x, -sx * inf)
                edge_y = nextafter(y, -sy * inf)
                if any((a <= edge_x <= c and b0 < y2 and d > y1) or
                       (b0 <= edge_y <= d and a < x2 and c > x1)
                       for a, b0, c, d in rects):
                    continue
                previous = result.get((x, y))
                if previous is None or width * height > previous.width * previous.height:
                    result[x, y] = corner
                if sy == -1:
                    top_corners.append((x, y))
        if len(top_corners) == 2:
            paired_tops.add(tuple(top_corners))
    # 두 끝이 노출된 기둥만 왼쪽 어깨를 짧게 깎고 중앙 착지면을 넓힌다.
    widths = {}
    for left, right in paired_tops:
        width = max(4, round(result[left].width * .55))
        span = right[0] - left[0]
        if span >= 180:
            width = min(width, int(span / 5) - result[right].width)
        widths[left] = min(width, widths.get(left, width))
    for left, width in widths.items():
        corner = result[left]
        result[left] = replace(corner, width=width, height=max(4, round(corner.height * .55)))
    return tuple(result.values())


def _subtract(rect, cut):
    if not _intersects(rect, cut):
        return (rect,)
    l, b, r, t = rect
    x1, y1, x2, y2 = max(l, cut[0]), max(b, cut[1]), min(r, cut[2]), min(t, cut[3])
    return tuple(piece for piece in ((l, b, r, y1), (l, y2, r, t),
                                     (l, y1, x1, y2), (x2, y1, r, y2))
                 if piece[0] < piece[2] and piece[1] < piece[3])


def carve(rects, corners):
    result = []
    for rect in rects:
        pieces = [rect]
        for corner in corners:
            if _intersects(rect, corner.bounds):
                for cut in corner.cuts:
                    pieces = [part for piece in pieces for part in _subtract(piece, cut)]
        result.extend(pieces)
    return tuple(result)
