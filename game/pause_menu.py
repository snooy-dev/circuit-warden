"""플레이 위에 표시하는 일시정지 메뉴와 화면 설정."""

from game_framework import ButtonInput, Canvas, Label, UIElement, draw_rect

from .audio import audio
from .title import DISPLAY_FONT, TITLE_COLOR, DisplaySettings, MenuItem


class PauseMenu:
    def __init__(self, engine, sizes, restart, main_menu):
        self.engine = engine
        self.canvas = Canvas(sizes[0])
        self.input = ButtonInput(self.canvas)
        self.visible = False
        layout = dict(anchor=(.5, .5), x=-200, y=-176)
        self.menu = self.canvas.add(UIElement(**layout))
        self.settings = DisplaySettings(self.canvas, engine, sizes,
                                        lambda: self._show_settings(False), **layout)
        self.canvas.add(Label('Paused', size=66, font_path=DISPLAY_FONT,
                             color=TITLE_COLOR), self.menu)
        self.resume = self.canvas.add(MenuItem('Resume', self.hide, y=110), self.menu)
        self.canvas.add(MenuItem('Restart', restart, y=172), self.menu)
        self.open_settings = self.canvas.add(MenuItem(
            'Settings', lambda: self._show_settings(True), y=234), self.menu)
        self.canvas.add(MenuItem('Main Menu', main_menu, y=296), self.menu)

    @property
    def transform(self):
        viewport = self.engine.viewport if self.engine.output_valid else (0, 0, 0, 0)
        return self.canvas.transform(viewport)

    def show(self):
        self.visible = True
        audio.dim(True)
        audio.cue('menu')
        self.input.focus(self.resume)

    def hide(self):
        audio.dim(False)
        self.visible = False
        self.menu.visible = True
        self.settings.panel.visible = False
        self.input.reset()

    def handle_escape(self):
        if self.settings.panel.visible:
            self._show_settings(False)
        else:
            self.hide()

    def handle_event(self, event):
        self.input.handle_event(event, self.transform, self.engine.event_to_output(event))

    def draw(self, renderer):
        if self.settings.panel.visible:
            self.settings.update()
        transform = self.transform
        draw_rect(transform, transform.bounds, (4, 9, 13), .82)
        renderer.draw_ui(self.canvas, transform)

    def close(self):
        self.input.reset()
        self.canvas.close()

    def _show_settings(self, visible):
        self.settings.panel.visible = visible
        self.menu.visible = not visible
        self.input.reset()
        self.input.focus(self.settings.mode if visible else self.open_settings)
