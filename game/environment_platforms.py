"""착지 레일 아래에서 부품을 실제 바닥과 벽에 체결한다."""

from dataclasses import dataclass
from functools import lru_cache
from math import atan2, degrees, dist, hypot

from game_framework import draw_image


# 현재 구역의 월드 판재에서 기둥 단면에 맞는 띠를 가져온다.
STOCK = {'power': (17, 19, 21, 94), 'training': (11, 14, 23, 74),
         'storage': (16, 18, 23, 78), 'cooling': (24, 12, 23, 99)}
BOLT = (0, 0, 16, 16)


@dataclass(frozen=True)
class Mount:
    rail: tuple
    seat: tuple
    anchor: tuple
    wall: bool = False


def _horizontal(bounds):
    left, bottom, right, top = bounds
    return right - left >= 1.15 * (top - bottom)


def _rests_on(rail, host):
    left, bottom, right, _ = rail
    a, b, c, d = host
    return b < bottom <= d and min(right, c) - max(left, a) >= (right - left) * .52


def _wall_seat(rail, wall):
    left, bottom, right, _ = rail
    a, b, c, d = wall
    if d - b < 60:
        return None
    if c <= left + 6:
        x, start = c, left + min(32, (right - left) * .25)
    elif a >= right - 6:
        x, start = a, right - min(32, (right - left) * .25)
    else:
        return None
    reach = abs(start - x)
    y = min(bottom - max(35, reach * .86), d - 12)
    if y < b + 12 or reach > 136 or bottom - y > 162:
        return None
    return Mount(rail, (start, bottom), (x, y), wall=True)


def _floor_seat(rail, floor):
    left, bottom, right, _ = rail
    a, _, c, top = floor
    drop = bottom - top
    if drop < 0:
        return None
    rail_margin = min(24, (right - left) / 4)
    floor_margin = min(14, (c - a) / 4)
    # 받침 바닥을 살짝 옮겨 착지면 밖으로 수평 모서리가 생기지 않게 한다.
    direction = 1 if (a + c) / 2 >= (left + right) / 2 else -1
    lean = min(58, drop * .54, (right - left) * .28)
    center = (left + right) / 2
    anchor = min(c - floor_margin, max(a + floor_margin, center + direction * lean / 2))
    start = min(right - rail_margin, max(left + rail_margin, anchor - direction * lean))
    if abs(start - anchor) > .86 * drop + 4:
        return None
    return Mount(rail, (start, bottom), (anchor, top))


def _room_interval(first, second, bounds):
    lo, hi = 0., 1.
    for start, end, minimum, maximum in zip(first, second, bounds[:2], bounds[2:]):
        step = end - start
        if step:
            a, b = sorted(((minimum - start) / step, (maximum - start) / step))
            lo, hi = max(lo, a), min(hi, b)
        elif not minimum <= start <= maximum:
            return None
    return (lo, hi) if lo <= hi else None


def _inside(first, second, footprint):
    """격벽이 있는 방에서는 이어진 내측 공간에만 지지대를 낸다."""
    if not footprint:
        return True
    intervals = [_room_interval(first, second, bounds) for bounds in footprint]
    end = 0.
    for lo, hi in sorted(interval for interval in intervals if interval is not None):
        if lo > end:
            return False
        end = max(end, hi)
    return end == 1.


@lru_cache(maxsize=64)
def _layout(solids, room_floor, fixed, footprint=()):
    mounts = []
    for rail in solids:
        left, bottom, right, _ = rail
        if (rail in fixed or not _horizontal(rail) or right - left < 48 or bottom <= room_floor
                or any(_rests_on(rail, host) for host in solids)):
            continue
        walls = [_wall_seat(rail, wall) for wall in solids]
        floors = [_floor_seat(rail, floor) for floor in solids]
        choices = [mount for mount in (*walls, *floors) if mount is not None
                   and _inside(mount.seat, mount.anchor, footprint)]
        if choices:
            mounts.append(min(choices, key=lambda mount: dist(mount.seat, mount.anchor)))
    return tuple(mounts)


def _visible(view, first, second, margin):
    l, b, r, t = view
    return (max(first[0], second[0]) + margin > l and min(first[0], second[0]) - margin < r
            and max(first[1], second[1]) + margin > b and min(first[1], second[1]) - margin < t)


class PlatformMounts:
    def __init__(self, region):
        self.stock = STOCK[region]

    def draw(self, solids, room, image, transform, opacity, *, fixed=(), footprint=()):
        footprint = tuple(footprint)
        for mount in _layout(solids, room[1], tuple(fixed), footprint):
            if _visible(transform.bounds, mount.seat, mount.anchor, 80):
                self._draw_mount(mount, image, transform, opacity, footprint)

    def _draw_mount(self, mount, image, transform, opacity, footprint):
        left, _, right, _ = mount.rail
        x, y = mount.seat
        a, b = mount.anchor
        span = right - left
        rise = y - b
        width = min(27, max(15, span * .11))
        shade = opacity * .9

        def beam(first, second, breadth):
            dx, dy = second[0] - first[0], second[1] - first[1]
            cx, cy = (first[0] + second[0]) / 2, (first[1] + second[1]) / 2
            h = hypot(dx, dy) + 6
            draw_image(image, transform, (cx - breadth / 2, cy - h / 2, cx + breadth / 2, cy + h / 2),
                       shade, source=self.stock, angle=degrees(atan2(dx, dy)))

        if rise > 100 and not mount.wall:
            # 긴 포스트에만 짧은 보강재를 달아 아래쪽 이동 공간을 비워 둔다.
            direction = 1 if (left + right) / 2 > x else -1
            spread = min(76, span * .22)
            seam = min(rise * .38, 92)
            knee = (x + (a - x) * seam / rise, y - seam)
            brace_seat = (x + direction * spread, y)
            if _inside(knee, brace_seat, footprint):
                beam(knee, brace_seat, width * .62)

        beam((a, b), (x, y + min(7, mount.rail[3] - y)), width)
        if mount.wall:
            # 옆면 안쪽에서 내려오는 소켓이 벽과 빗대를 겹쳐 묶는다.
            direction = 1 if x > a else -1
            cx = a + direction * 5
            draw_image(image, transform, (cx - 10, b - 18, cx + 10, b + 18), shade, source=self.stock)
            self._bolt(image, transform, cx, b, opacity)
        else:
            draw_image(image, transform, (a - width * .8, b - 3, a + width * .8, b + 14),
                       shade, source=self.stock)
            self._bolt(image, transform, a, b + 7, opacity)

        draw_image(image, transform, (x - width * .8, y - 16, x + width * .8, y + 6),
                   shade, source=self.stock)
        self._bolt(image, transform, x, y - 8, opacity)

    @staticmethod
    def _bolt(image, transform, x, y, opacity):
        draw_image(image, transform, (x - 7, y - 7, x + 7, y + 7), opacity * .9, source=BOLT)
