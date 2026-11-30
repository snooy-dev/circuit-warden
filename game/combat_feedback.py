"""전투의 실시간 감속 곡선. 적분값으로 프레임 크기에 무관한 월드 시간을 준다."""

from random import Random

KILL_FREEZE = (.04, .03, .04, 0.)
HURT_FREEZE = (.001, .25, .05, 0.)
BOSS_DEATH_FREEZE = (.025, .09, .10, .05)
# 기준 작품 Idle의 가시 높이 2.03125를 워든 83에 대응한다.
REFERENCE_SCALE = 83 / 2.03125


class ImpactShake:
    def __init__(self):
        self.random = Random(173)
        self.clear()

    def clear(self):
        self.elapsed = self.duration = self.extent = self.sample = 0.
        self.offset = (0., 0.)

    def trigger(self, hurt=False, *, hit=False, boss_event=None):
        if boss_event is not None:
            extent, duration = {'intro': (.07, .30), 'overload': (.10, .45),
                                'slam': (.13, .28), 'surge': (.09, .22),
                                'death': (.16, .60)}[boss_event]
        else:
            extent, duration = (.15, 1.) if hurt else (.075, .16) if hit else (.105, .5)
        if extent >= self.extent or self.elapsed >= self.duration:
            self.extent, self.duration = extent, duration
            self.elapsed = self.sample = 0.

    def advance(self, real_dt, world_dt):
        self.elapsed += world_dt
        self.sample += real_dt
        if self.elapsed >= self.duration:
            self.clear()
        elif self.sample >= 1 / 60:
            self.sample %= 1 / 60
            strength = self.extent * REFERENCE_SCALE * (1 - self.elapsed / self.duration)
            self.offset = tuple(self.random.uniform(-strength, strength) for _ in range(2))


class ImpactClock:
    def __init__(self):
        self.clear()

    def clear(self):
        self.profile = None
        self.elapsed = 0.
        self.priority = 0

    def trigger(self, profile, priority=1):
        if self.profile is None or priority > self.priority:
            self.profile = profile
            self.elapsed = 0.
            self.priority = priority

    def advance(self, dt):
        if self.profile is None:
            return dt
        down, hold, up, floor = self.profile
        start, end = self.elapsed, self.elapsed + dt
        total = down + hold + up

        def integral(t):
            ramp = min(t, down)
            value = ramp - (1 - floor) * ramp * ramp / (2 * down)
            value += max(0., min(t - down, hold)) * floor
            ramp = max(0., min(t - down - hold, up))
            value += floor * ramp + (1 - floor) * ramp * ramp / (2 * up)
            return value + max(0., t - total)

        result = integral(end) - integral(start)
        self.elapsed = end
        if end >= total - 1e-10:
            self.clear()
        return max(0., result)
