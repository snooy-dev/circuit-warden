"""플레이 레벨의 입력 전달과 전투 초기화."""

from ctypes import byref, c_int
from math import hypot
from types import SimpleNamespace

import pico2d.pico2d as pico

from game_framework import GameMode
from .charge import CLICK_RADIUS
from .teleport_link import DURATION, TeleportLink

MIN_TELEPORT_DISTANCE = 1e-6


class GameplayMode(GameMode):
    def on_start(self):
        self.cast_held = False

    def __init__(self):
        super().__init__()
        self.event_to_world = None
        self.teleport_link = None
        self.pending_charge = None

    @property
    def activation_origin(self):
        if self.teleport_link is not None and self.teleport_link.level is self.level:
            return self.teleport_link.end
        return self.level.player.center

    def _can_teleport(self, charge, origin):
        x, y = self.level.player.center
        return (charge.level is self.level and charge.can_activate(origin)
                and hypot(x - charge.position[0], y - charge.position[1]) > MIN_TELEPORT_DISTANCE)

    @property
    def continuing_teleport(self):
        link = self.teleport_link
        return (link is not None and link is self.level.player.arrival_link
                and link.level is not self.level and self.pending_charge is not None
                and self._can_teleport(self.pending_charge, link.end))

    def _teleport(self, charge, origin):
        player = self.level.player
        if not self._can_teleport(charge, origin):
            return
        start = player.visual_center
        if not player.teleport(charge.position):
            return
        self.level.spend_charge(charge)
        player.teleport_guard_remaining = DURATION
        self.teleport_link = self.level.spawn(TeleportLink(
            start, player.center, self.level.link_art, self.level.combat_clips['charge_spent']))
        player.arrival_link = self.teleport_link
        for candidate in self.level.charges:
            candidate.active = candidate.can_activate(self.activation_origin)

    def after_update(self):
        if self.level.player.hp == 0:
            self.pending_charge = None
            self.level.player.arrival_link = None
            if self.teleport_link is not None:
                self.teleport_link.destroy()
                self.teleport_link = None
            return
        if self.level.player.view_bounds is None:
            self.pending_charge = None
        if self.teleport_link is not None and self.teleport_link.level is not self.level:
            finished, self.teleport_link = self.teleport_link, None
            self.level.player.arrival_link = None
            charge, self.pending_charge = self.pending_charge, None
            if charge is not None:
                self._teleport(charge, finished.end)
                if self.teleport_link is not None:
                    # 갱신 후 생성한 효과는 다음 프레임부터 경과 시간을 모두 소비한다.
                    self.teleport_link.update(0)
        for candidate in self.level.charges:
            candidate.active = candidate.can_activate(self.activation_origin)

    def on_end(self):
        self.level._clear_skill_charges()
        self.level.charge_art = None
        self.level.link_art = None
        self.level.combat_clips.clear()
        self.pending_charge = self.teleport_link = None

    def clear_input(self):
        self.cast_held = False
        self.pending_charge = None
        self.level.player.clear_input()

    def nearest_charge(self, point, *, automatic=False):
        """입력과 대상 표시가 동일한 유효성·동률 기준을 사용한다."""
        origin = self.activation_origin
        candidates = ((hypot(point[0] - charge.position[0], point[1] - charge.position[1]),
                       index, charge) for index, charge in enumerate(self.level.charges)
                      if charge.level is self.level and charge.can_activate(origin))
        return min((item for item in candidates
                    if not automatic or item[0] > MIN_TELEPORT_DISTANCE), default=None)

    @property
    def automatic_target(self):
        player = self.level.player
        if not player.hp or player.view_bounds is None or player.level is not self.level:
            return None
        nearest = self.nearest_charge(self.activation_origin, automatic=True)
        return nearest[2] if nearest else None

    def _cursor_world(self):
        if self.event_to_world is None or not pico.SDL_GetMouseFocus():
            return None
        x, y = c_int(), c_int()
        pico.SDL_GetMouseState(byref(x), byref(y))
        return self.event_to_world(SimpleNamespace(type=pico.SDL_MOUSEMOTION, x=x.value, y=y.value))

    def on_event(self, event):
        if event.type == pico.SDL_KEYDOWN and event.key == pico.SDLK_w and self.level.power_supply:
            if not getattr(event, 'repeat', False) and self.teleport_link is None:
                self.level.layout.interact(self.level.player)
            return
        if event.type == pico.SDL_KEYUP:
            if event.key == pico.SDLK_r:
                self.cast_held = False
        if event.type == pico.SDL_WINDOWEVENT and event.event in (
                pico.SDL_WINDOWEVENT_FOCUS_LOST, pico.SDL_WINDOWEVENT_MINIMIZED):
            self.clear_input()
            return
        player = self.level.player
        if player.level is self.level and player.hp > 0:
            if player.view_bounds is None:
                self.pending_charge = None
            if event.type == pico.SDL_KEYDOWN and event.key == pico.SDLK_r:
                if not self.cast_held and not getattr(event, 'repeat', False):
                    self.cast_held = True
                    self.level.cast_charge(self._cursor_world())
                return
            attack_point = None
            if (event.type == pico.SDL_MOUSEBUTTONDOWN
                    and event.button in (pico.SDL_BUTTON_LEFT, pico.SDL_BUTTON_RIGHT)
                    and player.view_bounds is not None):
                automatic = event.button == pico.SDL_BUTTON_RIGHT
                origin = self.activation_origin
                point = origin if automatic else (
                    self.event_to_world(event) if self.event_to_world is not None else None)
                if point is not None:
                    if not automatic:
                        attack_point = point
                    nearest = self.nearest_charge(point, automatic=automatic)
                    if nearest is not None:
                        distance, _, charge = nearest
                        if automatic or distance <= CLICK_RADIUS:
                            if self.teleport_link is not None and self.teleport_link.level is self.level:
                                self.pending_charge = charge
                            else:
                                self._teleport(charge, origin)
                            return
                if not automatic and point is None:
                    return
            player.control(event, attack_point=attack_point)
