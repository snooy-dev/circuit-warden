"""출구를 조금 노출한 화면 경계와 방 전환의 공통 좌표."""

from dataclasses import dataclass


EXIT_REVEAL = 64.0


@dataclass(frozen=True)
class ExitView:
    destination: str
    axis: int
    edge: float
    side: int
    low: float
    high: float
    wall_edge: float | None = None


def wall_bounds(parts, position, exits):
    """연결된 방 공극의 벽을 찾고 열린 끝면을 카메라용 벽으로 닫는다."""
    parts = list(parts)
    for gate in exits:
        if gate.wall_edge is not None and (gate.edge-gate.wall_edge)*gate.side > 0:
            low, high = sorted((gate.wall_edge, gate.edge))
            parts.append((low, gate.low, high, gate.high) if gate.axis == 0 else
                         (gate.low, low, gate.high, high))
    result = [0., 0., 0., 0.]
    for axis in (0, 1):
        transverse = 1-axis
        if axis == 1:
            # 수평 보행 때 낮은 천장이나 선반이 화면 높이를 바꾸지 않는다.
            low, high = min(part[1] for part in parts), max(part[3] for part in parts)
        else:
            distance = min(max(part[transverse]-position[transverse],
                               position[transverse]-part[transverse+2], 0) for part in parts)
            intervals = sorted((part[axis], part[axis+2]) for part in parts
                               if max(part[transverse]-position[transverse],
                                      position[transverse]-part[transverse+2], 0) == distance)
            spans = []
            for low, high in intervals:
                if spans and low <= spans[-1][1]:
                    spans[-1][1] = max(spans[-1][1], high)
                else:
                    spans.append([low, high])
            low, high = min(spans, key=lambda span: max(span[0]-position[axis], position[axis]-span[1], 0))
        for side in (-1, 1):
            edge = low if side < 0 else high
            gates = [gate for gate in exits if gate.axis == axis and gate.side == side
                     and gate.low <= position[transverse] <= gate.high
                     and (gate.wall_edge is None or min(abs(gate.wall_edge-edge), abs(gate.edge-edge)) < 1e-6)]
            if gates:
                edge = min(gates, key=lambda gate: abs(gate.edge-edge)).edge
            if side < 0:
                low = edge
            else:
                high = edge
        result[axis], result[axis+2] = low, high
    return tuple(result)


def clamp_camera(center, bounds, half_size):
    result = []
    for axis in (0, 1):
        low, high = bounds[axis]+half_size[axis], bounds[axis+2]-half_size[axis]
        result.append((low+high)/2 if low > high else min(max(center[axis], low), high))
    return tuple(result)


def follow_walls(previous, target, bounds, half_size, follow, *, snap=False):
    center = target if snap else tuple(old+(new-old)*follow for old, new in zip(previous, target))
    return clamp_camera(center, bounds, half_size)
