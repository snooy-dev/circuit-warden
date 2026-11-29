"""기판 일부의 점등과 인렛 방전에서 플레이로 이어지는 연출."""

import json
from pathlib import Path

from game_framework import (
    Button, ButtonInput, Canvas, SpritePlayer, draw_image, draw_rect, draw_sprite,
)

from .title import MENU_FONT
from .character import _load_clip


COMPUTER_END = 1.3
SPARK_AT = 1.55
SECOND_SPARK_AT = 1.82
STRIKE_AT = 2.12
CAMERA_OUT_AT = COMPUTER_END
HANDOFF_AT = 5.0
CLOSE_VIEW = 500
ART = Path(__file__).resolve().parents[1] / 'assets/levels/power-supply'


def _ease(time, start, end):
    progress = min(1, max(0, (time - start) / (end - start)))
    return progress * progress * (3 - 2 * progress)


class PowerOpening:
    def __init__(self, level, reference_size):
        self.level = level
        self.elapsed = 0.0
        self.skipped = False
        self.board_off = level.images.load(ART / 'board-power-off.png')._borrow()
        self.board_on = level.images.load(ART / 'board-power-on.png')._borrow()
        spark_clip = _load_clip(level.images, json.loads((ART / 'inlet-spark.json').read_text()), ART)
        self.sparks = [SpritePlayer(spark_clip) for _ in range(2)]
        self.canvas = Canvas(reference_size)
        self.input = ButtonInput(self.canvas)
        self.canvas.add(Button('Skip  [Esc]', self.skip, anchor=(1, 1), x=-122, y=-49,
                               width=113, height=44, size=24, color=(151, 212, 207),
                               font_path=MENU_FONT))
        for charge in level.charges:
            charge.spawn_opacity = 0.0

    def skip(self):
        self.skipped = True

    def update(self, dt):
        level = self.level
        last = self.elapsed
        self.elapsed = t = min(HANDOFF_AT, last + dt)
        # 접속부의 국소 방전 뒤에도 컴퓨터와 팬은 계속 켜져 있다.
        level.layout.update((t - last) * _ease(t, .12, .65))
        for spark, start in zip(self.sparks, (SPARK_AT, SECOND_SPARK_AT)):
            spark.update((max(0, t - start) - max(0, last - start)) * .6)
        strike_dt = max(0, t - STRIKE_AT) - max(0, last - STRIKE_AT)
        if strike_dt and level.power_entry_effect is not None:
            level.power_entry_effect.update(strike_dt)
            level._update_power_entry()

        actor = level.player
        landing_time = t - STRIKE_AT - level.power_entry_impact
        if landing_time >= 0:
            land = actor.clips['jump_land_right']
            clip = land if landing_time < .65 else actor.clips['idle']
            actor.player.play(clip, restart=True)
            actor.player.update(landing_time / .65 * sum(land.durations)
                                if landing_time < .65 else landing_time - .65)
        for charge in level.charges:
            charge.spawn_opacity = _ease(t, 4.0, 4.75)
            charge.update(strike_dt)
        return t >= HANDOFF_AT

    def camera(self, gameplay_center, gameplay_view, aspect):
        layout = self.level.layout
        cable_x, cable_y = layout.power_entry
        left = layout.rooms[layout.start_room][0]
        close_x = max(cable_x + 90, left + CLOSE_VIEW * aspect / 2)
        progress = _ease(self.elapsed, CAMERA_OUT_AT, STRIKE_AT - .04)
        if progress == 1:
            return gameplay_center, gameplay_view
        close_y = cable_y + 60
        x, y = gameplay_center
        return ((close_x + (x - close_x) * progress, close_y + (y - close_y) * progress),
                CLOSE_VIEW + (gameplay_view - CLOSE_VIEW) * progress)

    def draw(self, world):
        t = self.elapsed
        ui = self.canvas.transform(world.viewport)
        _, _, width, height = ui.bounds
        if t < COMPUTER_END:
            # 같은 구도의 소등/점등 원화를 겹쳐 상태등 주변만 밝아지게 한다.
            zoom = 1 + .02 * _ease(t, 0, COMPUTER_END)
            scale = max(width / self.board_on.w, height / self.board_on.h) * zoom
            w, h = self.board_on.w * scale, self.board_on.h * scale
            bounds = ((width-w)/2, (height-h)/2, (width+w)/2, (height+h)/2)
            draw_image(self.board_off, ui, bounds)
            draw_image(self.board_on, ui, bounds, _ease(t, .18, .48))
        else:
            # 짧은 디졸브 대신 컷으로 크기를 바꾼다. 장치의 소등으로 보이지 않게 한다.
            for spark, start in zip(self.sparks, (SPARK_AT, SECOND_SPARK_AT)):
                if t >= start and not spark.finished:
                    frame = spark.frame
                    draw_sprite(frame, world, self.level.layout.power_entry,
                                (frame.rect[2] * 2.0, frame.rect[3] * 2.0))
            impact = STRIKE_AT + self.level.power_entry_impact
            flash = max(0, 1 - (t - impact) / .1) if t >= impact else 0
            if flash:
                draw_rect(ui, ui.bounds, (185, 224, 239), flash * .08)
        bar = height * .06 * (1 - _ease(t, CAMERA_OUT_AT, STRIKE_AT - .04))
        if bar:
            draw_rect(ui, (0, 0, width, bar), (0, 0, 0))
            draw_rect(ui, (0, height - bar, width, height), (0, 0, 0))

    def close(self):
        if self.level.power_entry_effect is not None:
            self.level.finish_power_entry()
        self.level.player.player.play(self.level.player.clips['idle'], restart=True)
        for charge in self.level.charges:
            charge.spawn_opacity = 1.0
        self.input.reset()
        self.canvas.close()
