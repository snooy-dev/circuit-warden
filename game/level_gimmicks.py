"""PSU 부품의 동작 주기와 실장 좌표."""

from math import sin, tau

from game_framework.collision import blocking_contact, overlaps


CONTACT_CYCLE = (1.2, 2.0, 2.55, 4.2)
SPRING_BOUNDS = (973, 85, 1023, 110)
SPRING_SPEED = 1060
PIN_BOUNDS = (1056, 140, 1144, 175)
PINS = ((1064, 1058, 162), (1084, 1088, 174), (1114, 1110, 170), (1134, 1142, 164))
BOARD_BOUNDS = (835, 310, 1000, 350)
BOARD_DELAY = .6
BOARD_SWING = .24
BOARD_REST = 2.
FAN_JET_BOUNDS = (1000, 167, 1110, 475)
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
