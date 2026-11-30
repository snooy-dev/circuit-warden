"""PSU 부품의 동작 주기와 후반 두 방의 실장 좌표."""

from game_framework.collision import blocking_contact, overlaps


CONTACT_CYCLE = (1.2, 2.0, 2.55, 4.2)
WIND_CYCLE = (.9, 1.5, 3.1, 3.8)
WIND_BOUNDS = (415, 178, 715, 338)
WIND_SPEED = 105
COVER_BOUNDS = (1040, 160, 1160, 172)
COVER_FASTENER = (1038, 214, 1054, 247)
COVER_DROP_SECONDS = .48
COVER_KEY = 'S04-cover'


def cycle_phase(elapsed, cycle):
    time = elapsed % cycle[-1]
    for end, phase in zip(cycle, ('idle', 'warning', 'active', 'recovery')):
        if time < end:
            return phase


def hits_fastener(sweep):
    first = max(sweep.times[0], sweep.active_window[0])
    last = min(sweep.times[1], sweep.active_window[1])
    if last <= first:
        return False
    vx, vy = sweep.velocity
    x, y = sweep.origin
    start = first - sweep.times[0]
    bounds = sweep.sword.bounds_at((x + vx * start, y + vy * start))
    motion = vx * (last - first), vy * (last - first)
    return overlaps(bounds, COVER_FASTENER) or blocking_contact(bounds, COVER_FASTENER, motion) is not None
