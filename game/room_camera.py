"""게임 카메라 구역, 출구 프레이밍과 축별 추적 상태."""

from dataclasses import dataclass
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


@dataclass(frozen=True)
class CameraZone:
    bounds: tuple

    def distance(self, position):
        x, y = position
        left, bottom, right, top = self.bounds
        return max(left-x, x-right, bottom-y, y-top, 0.)


def clamp_camera(center, bounds, half_size):
    result = []
    for axis in (0, 1):
        low, high = bounds[axis]+half_size[axis], bounds[axis+2]-half_size[axis]
        result.append((low+high)/2 if low > high else min(max(center[axis], low), high))
    return tuple(result)


def passage_frame(bounds, position, exits, *, horizontal_height=None):
    """현재 개구부 가까이에서만 출입 방향의 목표 경계를 바꾼다."""
    frame = list(bounds)
    for gate in exits:
        across = horizontal_height if gate.axis == 0 and horizontal_height is not None else position[1-gate.axis]
        if not gate.low <= across <= gate.high:
            continue
        slot = gate.axis if gate.side < 0 else gate.axis+2
        if gate.wall_edge is None:
            # 분리 좌표 방의 출구는 방 내부에서 끝난다.
            frame[slot] = gate.edge
        elif abs(position[gate.axis]-gate.edge) <= 320:
            # 연속 월드에서는 다음 프레임에도 배우가 보이도록 통로 안쪽에 여백을 둔다.
            plane = gate.edge + gate.side*EXIT_REVEAL
            frame[slot] = min(frame[slot], plane) if gate.side < 0 else max(frame[slot], plane)
    return tuple(frame)


def _smooth_axis(position, target, velocity, dt, seconds, max_speed):
    # 임계 감쇠 스프링의 해. 긴 방 전환은 한 프레임에 따라잡지 않는다.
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

    def frame(self, room, zones, position, exits, *, reset=False, grounded=True):
        if reset:
            self.zone = None
        zone = self.select_zone(zones, position)
        if reset or grounded or self._framing_zone != (room, zone):
            self._ground_height = position[1]
        self._framing_zone = room, zone
        # 수평 출구는 도약한 층을 따른다. 공중 이동 중 출구의 천장을 넘어도 유지한다.
        return passage_frame(zone.bounds, position, exits, horizontal_height=self._ground_height)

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
