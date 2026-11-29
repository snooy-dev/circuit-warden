"""컴퓨터 점등과 전원 인렛 방전에서 플레이로 이어지는 연출."""

from ctypes import c_int
from math import cos, sin, tau
from pathlib import Path

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl

from game_framework import (
    Button, ButtonInput, Canvas, SpritePlayer, draw_image, draw_rect, draw_sprite,
)

from .title import MENU_FONT


COMPUTER_END = 1.3
SPARK_AT = 1.55
SECOND_SPARK_AT = 1.94
STRIKE_AT = 2.3
HANDOFF_AT = 5.0
CLOSE_VIEW = 600
ART = Path(__file__).resolve().parents[1] / 'assets/levels/power-supply'


def _ease(time, start, end):
    progress = min(1, max(0, (time - start) / (end - start)))
    return progress * progress * (3 - 2 * progress)


class PowerOpening:
    def __init__(self, level, reference_size):
        self.level = level
        self.elapsed = 0.0
        self.skipped = False
        self.computer = level.images.load(ART / 'computer-power-on.png')._borrow()
        self.sparks = [SpritePlayer(level.combat_clips['hit_spark']) for _ in range(2)]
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
            spark.update(max(0, t - start) - max(0, last - start))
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
            charge.spawn_opacity = _ease(t, 3.65, 4.65)
            charge.update(strike_dt)
        return t >= HANDOFF_AT

    def camera(self, gameplay_center, gameplay_view, aspect):
        layout = self.level.layout
        cable_x, cable_y = layout.power_entry
        left = layout.rooms[layout.start_room][0]
        close_x = max(cable_x + 100, left + CLOSE_VIEW * aspect / 2)
        progress = _ease(self.elapsed, COMPUTER_END, 2.25)
        if progress == 1:
            return gameplay_center, gameplay_view
        close_y = cable_y - 80
        x, y = gameplay_center
        return ((close_x + (x - close_x) * progress, close_y + (y - close_y) * progress),
                CLOSE_VIEW + (gameplay_view - CLOSE_VIEW) * progress)

    def draw(self, world):
        t = self.elapsed
        ui = self.canvas.transform(world.viewport)
        _, _, width, height = ui.bounds
        if t < COMPUTER_END:
            # 화면비가 달라도 원화 비율을 유지하고 중앙의 PC 내부를 보여준다.
            zoom = 1 + .035 * _ease(t, 0, COMPUTER_END)
            scale = max(width / self.computer.w, height / self.computer.h) * zoom
            w, h = self.computer.w * scale, self.computer.h * scale
            draw_image(self.computer, ui, ((width-w)/2, (height-h)/2,
                                          (width+w)/2, (height+h)/2))
            self._draw_computer_fan(ui, width, height, w, h)
            dark = .97 * (1 - _ease(t, .12, .55))
            draw_rect(ui, ui.bounds, (0, 0, 0), dark)
        else:
            # 짧은 디졸브 대신 컷으로 크기를 바꾼다. 장치의 소등으로 보이지 않게 한다.
            for spark, start in zip(self.sparks, (SPARK_AT, SECOND_SPARK_AT)):
                if t >= start and not spark.finished:
                    frame = spark.frame
                    draw_sprite(frame, world, self.level.layout.power_entry,
                                (frame.rect[2] * .9, frame.rect[3] * .9))
            flash = max(0, 1 - abs(t - (STRIKE_AT + .08)) / .065)
            if flash:
                draw_rect(ui, ui.bounds, (185, 224, 239), flash * .22)
        bar = height * .07 * (1 - _ease(t, 1.8, STRIKE_AT))
        if bar:
            draw_rect(ui, (0, 0, width, bar), (0, 0, 0))
            draw_rect(ui, (0, height - bar, width, height), (0, 0, 0))

    def _draw_computer_fan(self, ui, width, height, w, h):
        # 원화의 회전자 원판만 회전시킨다. 외곽 LED와 쿨러 프레임은 고정한다.
        u, v, radius = 683 / 1672, 263 / 941, 128 / 1672
        x, y = (width-w)/2 + u*w, (height-h)/2 + v*h
        cx, cy = ui.point(x, y)
        rx, _ = ui.point(x + radius*w, y)
        screen_radius = rx-cx
        t = max(0, self.elapsed - .12)
        angle = (t*t / 1.06 if t < .53 else t-.265) * 3.8
        white = pico.SDL_Color(255, 255, 255, 255)
        vertices = [pico.SDL_Vertex(pico.SDL_FPoint(cx, cy), white, pico.SDL_FPoint(u, v))]
        segments = 64
        for i in range(segments):
            a = tau*i/segments
            vertices.append(pico.SDL_Vertex(
                pico.SDL_FPoint(cx + screen_radius*cos(a+angle), cy + screen_radius*sin(a+angle)),
                white, pico.SDL_FPoint(u + radius*cos(a),
                                      v + radius*self.computer.w/self.computer.h*sin(a))))
        indices = [value for i in range(segments) for value in (0, i+1, (i+1)%segments+1)]
        _sdl(pico.SDL_RenderGeometry(pico.renderer, self.computer.texture,
                                    (pico.SDL_Vertex*len(vertices))(*vertices), len(vertices),
                                    (c_int*len(indices))(*indices), len(indices)))

    def close(self):
        if self.level.power_entry_effect is not None:
            self.level.finish_power_entry()
        self.level.player.player.play(self.level.player.clips['idle'], restart=True)
        for charge in self.level.charges:
            charge.spawn_opacity = 1.0
        self.input.reset()
        self.canvas.close()
