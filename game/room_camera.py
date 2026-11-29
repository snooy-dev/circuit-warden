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


def frame_exits(center, previous, position, half_size, exits, follow, *, snap=False):
    result = list(center)
    for axis in (0, 1):
        candidates = [gate for gate in exits if gate.axis == axis
                      and gate.low <= position[1-axis] <= gate.high
                      and -EXIT_REVEAL <= (gate.edge-position[axis])*gate.side <= half_size[axis]]
        if not candidates:
            continue
        gate = min(candidates, key=lambda gate: abs(gate.edge-position[axis]))
        limit = gate.edge-gate.side*half_size[axis]
        value = previous[axis]+(limit-previous[axis])*follow
        if snap or (gate.edge-position[axis])*gate.side <= EXIT_REVEAL:
            value = limit
        result[axis] = min(value, limit) if gate.side > 0 else max(value, limit)
    return tuple(result)
