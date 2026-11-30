"""생성 위치에서 단발 재생 후 사라지는 스프라이트 효과."""

from game_framework import GameObject, RenderItem, SpritePlayer, draw_sprite


class TransientEffect(GameObject):
    """전투 재시작·사망·방 이동 시 함께 정리하는 화면 효과."""


class SpriteEffect(TransientEffect):
    def __init__(self, clip, position, facing, scale, draw_order=-1, *, angle=0):
        super().__init__()
        self.player = SpritePlayer(clip)
        self.position = position
        self.facing = facing
        self.angle = angle
        self.scale = scale
        self.draw_order = draw_order

    def update(self, dt):
        self.player.update(dt)
        if self.player.finished:
            self.destroy()

    def _draw(self, transform, opacity):
        frame = self.player.frame
        width, height = frame.rect[2:]
        draw_sprite(frame, transform, self.position,
                    (width * self.scale, height * self.scale), opacity, flip_x=self.facing < 0,
                    angle=self.angle)

    def render_items(self):
        return (RenderItem(self._draw, draw_order=self.draw_order),)


class DashEffect(SpriteEffect):
    """실제 대시 시계에 맞춘 잔상과 몸 앞 방전. 막힌 이동은 즉시 정리한다."""

    def __init__(self, clip, front, position, facing, actor):
        super().__init__(clip, position, facing, 2)
        self.front = SpritePlayer(front)
        self.actor = actor

    def update(self, dt):
        # 생성된 프레임도 포함해 장면의 이동·피격 처리 뒤 한 번 동기화한다.
        pass

    def synchronize(self, dt):
        from .character import DASH_DISTANCE, DASH_SECONDS

        actor = self.actor
        phase = actor.dash_phase or ''
        if actor.hp == 0 or actor.state == 'hurt':
            self.destroy()
            return
        if actor.state == 'dash' and phase == 'dash':
            elapsed = DASH_SECONDS - actor.dash_remaining
        elif actor.state == 'dash' and phase.startswith('recover_'):
            elapsed = DASH_SECONDS + sum(actor.player.clip.durations) - actor.dash_remaining
        elif self.player.elapsed < DASH_SECONDS - 1e-9:
            self.destroy()
            return
        else:
            elapsed = self.player.elapsed + dt
        expected_x = self.position[0] + self.facing * DASH_DISTANCE * min(elapsed / DASH_SECONDS, 1)
        if actor.state == 'dash' and abs(actor.x - expected_x) > 2:
            self.destroy()
            return
        step = max(0, elapsed - self.player.elapsed)
        self.player.update(step)
        self.front.update(step)
        if self.player.finished:
            self.destroy()

    def _draw_front(self, transform, opacity):
        frame = self.front.frame
        width, height = frame.rect[2:]
        draw_sprite(frame, transform, self.position, (width * self.scale, height * self.scale),
                    opacity, flip_x=self.facing < 0)

    def render_items(self):
        return (RenderItem(self._draw, draw_order=-1), RenderItem(self._draw_front, draw_order=1))
