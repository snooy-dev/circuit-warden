"""생성 위치에서 단발 재생 후 사라지는 스프라이트 효과."""

from game_framework import GameObject, RenderItem, SpritePlayer, draw_sprite


class SpriteEffect(GameObject):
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
