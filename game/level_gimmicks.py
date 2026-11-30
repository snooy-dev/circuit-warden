"""PSU 부품의 동작 주기와 실장 좌표."""

from functools import cache
from math import ceil, cos, radians, sin, tau
from pathlib import Path

from game_framework.collision import blocking_contact, overlaps


CONTACT_CYCLE = (1.2, 2.0, 2.55, 4.2)
WIND_CYCLE = (.9, 1.5, 3.1, 3.8)
WIND_BOUNDS = (440, 350, 610, 540)
WIND_SPEED = 105
SPRING_BOUNDS = (973, 85, 1023, 110)
SPRING_SPEED = 1060
PIN_BOUNDS = (1056, 172, 1144, 207)
PINS = ((1064, 1058, 194), (1084, 1088, 206), (1114, 1110, 202), (1134, 1142, 196))
BOARD_BOUNDS = (835, 310, 1000, 350)
BOARD_DELAY = .6
BOARD_SWING = .24
BOARD_REST = 2.
FAN_OPENING = (1012, 167, 1088, 270)
FAN_CENTER = (1050, 435)
FAN_CANVAS_SIZE = 660
FAN_PARK_ANGLE = 40
FAN_CYCLE = (1.8, 2.55, 4.55, 5.0)


def cycle_phase(elapsed, cycle):
    time = elapsed % cycle[-1]
    for end, phase in zip(cycle, ('idle', 'warning', 'active', 'recovery')):
        if time < end:
            return phase


def hits_spring(sweep):
    first = max(sweep.times[0], sweep.active_window[0])
    last = min(sweep.times[1], sweep.active_window[1])
    if last <= first:
        return False
    vx, vy = sweep.velocity
    x, y = sweep.origin
    start = first - sweep.times[0]
    bounds = sweep.sword.bounds_at((x + vx * start, y + vy * start))
    motion = vx * (last - first), vy * (last - first)
    return overlaps(bounds, SPRING_BOUNDS) or blocking_contact(bounds, SPRING_BOUNDS, motion) is not None


def fan_angle(elapsed):
    # 정지한 팬이 떨린 뒤 가속·감속하여 같은 빈 날개 사이로 정렬된다.
    time = elapsed % FAN_CYCLE[-1]
    if time < FAN_CYCLE[0]:
        return 0.
    if time < FAN_CYCLE[1]:
        return 2.5 * sin(tau * 2 * (time - FAN_CYCLE[0]) / (FAN_CYCLE[1] - FAN_CYCLE[0]))
    run = min(1., (time - FAN_CYCLE[1]) / (FAN_CYCLE[2] - FAN_CYCLE[1]))
    return 720 * run * run * (3 - 2 * run)


def pin_contact(box):
    floor = PIN_BOUNDS[1]
    for base, tip, height in PINS:
        root = (base - 3, floor, base + 3, floor + 3)
        if overlaps(root, box) or blocking_contact(root, box, (tip - base, height - floor - 3)) is not None:
            return True
    return False


@cache
def _blade_mask():
    path = Path(__file__).resolve().parents[1] / 'assets/levels/environment/gimmicks/fan-blades.mask'
    return path.read_bytes()


def rotor_contact(box, angle):
    if not overlaps(box, FAN_OPENING):
        return False
    left, floor = max(box[0], FAN_OPENING[0]), max(box[1], FAN_OPENING[1])
    right, top = min(box[2], FAN_OPENING[2]), min(box[3], FAN_OPENING[3])
    # 손상된 가드 안에 드러난 몸통 부분만 원화의 같은 회전각으로 역변환한다.
    cx, cy = FAN_CENTER
    theta = radians(angle + FAN_PARK_ANGLE)
    cosine, sine = cos(theta), sin(theta)
    mask = _blade_mask()
    nx, ny = ceil((right-left) / 4), ceil((top-floor) / 4)
    for row in range(ny):
        dy = cy - (floor + (row + .5) * (top-floor) / ny)
        for col in range(nx):
            dx = left + (col + .5) * (right-left) / nx - cx
            x = int(95 * (.5 + (dx*cosine + dy*sine) / FAN_CANVAS_SIZE))
            y = int(95 * (.5 + (dy*cosine - dx*sine) / FAN_CANVAS_SIZE))
            if 0 <= x < 95 and 0 <= y < 95 and mask[y*95 + x]:
                return True
    return False
