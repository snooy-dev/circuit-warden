"""게임 카메라 구역, 출구 프레이밍과 축별 추적 상태."""

from dataclasses import dataclass
from itertools import pairwise
from math import exp


EXIT_REVEAL = 64.0
ZONE_RELEASE = 48.0


@dataclass(frozen=True)
class ExitView:
    destination: str
    axis: int
    edge: float
    side: int
    low: float
    high: float
    wall_edge: float | None = None

    @property
    def frame_edge(self):
        return self.edge + (self.side*EXIT_REVEAL if self.axis == 1 else 0.)


@dataclass(frozen=True)
class CameraZone:
    bounds: tuple
    passage_bounds: tuple | None = None
    vertical_spans: tuple = ()

    @classmethod
    def with_passages(cls, bounds, exits, vertical_spans=()):
        """영역의 벽에 실제로 맞닿은 개구부만 고정 프레임에 포함한다."""
        frame = list(bounds)
        for gate in exits:
            slot = gate.axis if gate.side < 0 else gate.axis+2
            across = 1-gate.axis
            if (bounds[slot] == gate.wall_edge and
                    max(bounds[across], gate.low) < min(bounds[across+2], gate.high)):
                # 수직 통로에서는 전환 직전까지 워든의 머리와 발이 보인다.
                frame[slot] = gate.frame_edge
        return cls(bounds, tuple(frame), vertical_spans)

    def distance(self, position):
        x, y = position
        left, bottom, right, top = self.bounds
        return max(left-x, x-right, bottom-y, y-top, 0.)


def vertical_spans(footprint, exits):
    """같은 x에서 이어지는 방 단면만 합친다. 층 사이의 빈 구간은 보존한다."""
    parts = list(footprint)
    for gate in exits:
        if gate.axis == 1:
            bottom, top = sorted((gate.wall_edge, gate.frame_edge))
            parts.append((gate.low, bottom, gate.high, top))
    edges = sorted({x for left, _, right, _ in parts for x in (left, right)})
    spans = []
    for left, right in pairwise(edges):
        intervals = sorted((b, t) for l, b, r, t in parts if l <= left and right <= r)
        for bottom, top in intervals:
            if spans and spans[-1][0] == left and bottom <= spans[-1][3]:
                previous = spans.pop()
                bottom, top = previous[1], max(previous[3], top)
            spans.append((left, bottom, right, top))
    return tuple(spans)


def clamp_camera(center, bounds, half_size):
    result = []
    for axis in (0, 1):
        low, high = bounds[axis]+half_size[axis], bounds[axis+2]-half_size[axis]
        result.append((low+high)/2 if low > high else min(max(center[axis], low), high))
    return tuple(result)


def _smooth_axis(position, target, velocity, dt, seconds, max_speed):
    # 임계 감쇠 스프링의 해. 같은 방의 영역이 바뀌어도 추적 속도를 유지한다.
    omega = 2/seconds
    reach = max_speed*seconds
    offset = min(max(position-target, -reach), reach)
    decay = exp(-omega*dt)
    step = (velocity+omega*offset)*dt
    center = position-offset+(offset+step)*decay
    velocity = (velocity-omega*step)*decay
    if abs(center-target) < .01 and abs(velocity) < .1:
        return target, 0.
    return center, velocity


class CameraRig:
    def __init__(self):
        self.target = None
        self.velocity = (0., 0.)
        self.zone = None
        self._framing_zone = None
        self._ground_height = None
        self._half_size = None

    def select_zone(self, zones, position):
        if self.zone not in zones or self.zone.distance(position) > ZONE_RELEASE:
            self.zone = min(zones, key=lambda zone: zone.distance(position))
        return self.zone

    def frame(self, room, zones, position, service_exits, *, view_height=0., reset=False, grounded=True):
        if reset:
            self.zone = None
        zone = self.select_zone(zones, position)
        if reset or grounded or self._framing_zone != (room, zone):
            self._ground_height = position[1]
        self._framing_zone = room, zone
        frame = list(zone.passage_bounds or zone.bounds)
        if frame[3]-frame[1] < view_height:
            # 낮은 영역을 중앙 정렬하면 이동할 출구 너머가 크게 드러난다.
            # 한쪽에만 수직 출구가 있으면 여분 높이를 반대쪽에 둔다.
            lower_exit = frame[1] != zone.bounds[1]
            upper_exit = frame[3] != zone.bounds[3]
            if lower_exit and not upper_exit:
                frame[3] = frame[1]+view_height
            elif upper_exit and not lower_exit:
                frame[1] = frame[3]-view_height
            elif zone.vertical_spans:
                middle = (frame[1]+frame[3])/2
                frame[1], frame[3] = middle-view_height/2, middle+view_height/2
        # 내부 경계를 넘어 이어지는 방만큼 Y를 열되, 단면의 옆과 끝에서
        # 기존 구도로 연속적으로 돌아가도록 각 축의 거리를 적용한다.
        x, y = position
        base_bottom, base_top = frame[1], frame[3]
        for left, bottom, right, top in zone.vertical_spans:
            depth = min(y-bottom, top-y)
            if depth > 0:
                distance = max(left-x, x-right, 0.)
                frame[1] = min(frame[1], max(bottom+distance, base_bottom-depth))
                frame[3] = max(frame[3], min(top-distance, base_top+depth))
        # 같은 벽의 여러 서비스 출구는 마지막으로 접지한 층의 전환선을 따른다.
        nearest = {}
        for gate in service_exits:
            distance = max(gate.low-self._ground_height, self._ground_height-gate.high, 0.)
            if gate.side not in nearest or distance < nearest[gate.side]:
                nearest[gate.side] = distance
                frame[0 if gate.side < 0 else 2] = gate.edge
        return tuple(frame)

    def follow(self, previous, target, bounds, outer, half_size, dt, *, reset=False, falling=False, focus=None):
        self.target = clamp_camera(clamp_camera(target, bounds, half_size), outer, half_size)
        old_size, self._half_size = self._half_size, half_size
        if reset:
            self.velocity = (0., 0.)
            return self.target
        if focus is not None and old_size is not None and old_size != half_size:
            # 화면이 좁아져 배우가 잘릴 때 해당 축의 이전 화면상 위치를 인계한다.
            center, velocity = list(previous), list(self.velocity)
            for axis in (0, 1):
                offset = focus[axis]-previous[axis]
                if abs(offset) > half_size[axis]:
                    fraction = min(1., max(-1., offset/old_size[axis]))
                    center[axis] = focus[axis]-fraction*half_size[axis]
                    velocity[axis] = 0.
            previous, self.velocity = tuple(center), tuple(velocity)
        if dt == 0:
            return clamp_camera(previous, outer, half_size)
        x, vx = _smooth_axis(previous[0], self.target[0], self.velocity[0], dt, .24, 1500)
        y, vy = _smooth_axis(previous[1], self.target[1], self.velocity[1], dt,
                             .14 if falling else .28, 2500 if falling else 1650)
        center = clamp_camera((x, y), outer, half_size)
        self.velocity = (vx if x == center[0] else 0., vy if y == center[1] else 0.)
        return center
