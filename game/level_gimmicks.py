"""PSU 부품의 동작 주기와 실장 좌표."""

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


def pin_contact(box):
    floor = PIN_BOUNDS[1]
    for base, tip, height in PINS:
        root = (base - 3, floor, base + 3, floor + 3)
        if overlaps(root, box) or blocking_contact(root, box, (tip - base, height - floor - 3)) is not None:
            return True
    return False
