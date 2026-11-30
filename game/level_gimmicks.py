"""PSU 부품의 동작 주기와 실장 좌표."""

from game_framework.collision import blocking_contact, overlaps


CONTACT_CYCLE = (1.2, 2.0, 2.55, 4.2)
SPRING_BOUNDS = (973, 85, 1023, 110)
SPRING_SPEED = 1060
PIN_BOUNDS = {'S04': (1056, 140, 1144, 175), 'S07': (420, 148, 508, 183),
              'S08': (620, 126, 708, 161)}
# 각 납땜 핀의 발판 좌측 기준 뿌리·끝 x좌표와 노출 높이.
PINS = ((8, 2, 22), (28, 32, 34), (58, 54, 30), (78, 86, 24))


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


def pin_contact(box, bounds):
    if not overlaps(box, bounds):
        return False
    left, floor, _, _ = bounds
    for base, tip, height in PINS:
        root = (left + base - 3, floor, left + base + 3, floor + 3)
        if overlaps(root, box) or blocking_contact(root, box, (tip - base, height - 3)) is not None:
            return True
    return False
