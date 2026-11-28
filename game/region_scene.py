"""저장 장치와 냉각 구역을 걸어서 탐색하는 게임 장면."""

from math import expm1

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl
from game_framework import Canvas, Collider, GameObject, ImageStore, Label, LevelScene, RenderItem, draw_image

from .character import Character, load_clips
from .charge import ChargeArt
from .effects import SpriteEffect
from .layered_environment import LayeredEnvironment
from .region_rooms import REGIONS
from .scene import ASSETS, CAMERA_FOLLOW_SECONDS, DEFAULT_SIZE, CharacterScene, GameplayLevel, load_combat_clips
from .teleport_link import LinkArt, TeleportLink


def region_of(room_id):
    return 'storage' if room_id.startswith('S') else 'cooling'


class RegionMap(GameObject):
    def __init__(self, images, buffer_cell):
        super().__init__()
        self.images = images
        self.exit_sensor = images.load('levels/layered/service-sensor.png')._borrow()
        _sdl(pico.SDL_SetTextureScaleMode(self.exit_sensor.texture, pico.SDL_ScaleModeNearest))
        self.buffer_cell = buffer_cell
        self.environments = {}
        self.opened = set()
        self.completed = False
        self.room_id = None

    def load(self, room_id):
        self.room_id = room_id
        region = region_of(room_id)
        rooms = REGIONS[region]
        self.room = rooms[room_id]
        self.colliders = tuple(Collider(bounds, 'terrain', blocks={'player'}) for bounds in self.room.terrain)
        if region not in self.environments:
            self.environments[region] = LayeredEnvironment(
                self.images, region, {key: (0, 0, *room.size) for key, room in rooms.items()},
                lambda: self.room.terrain, lambda: self.room_id)
        self.scenery = self.environments[region]

    def room_at(self, position):
        x, y = position
        width, height = self.room.size
        return self.room_id if 0 <= x <= width and 0 <= y <= height else None

    def blocks_teleport(self, player, x, y):
        return self.room_at((x, y)) is None

    def gate(self, destination):
        # 잠금·지름길은 같은 서비스 레버 상태를 공유한다.
        pair = frozenset((self.room_id, destination))
        if pair in ({'S05', 'S06'}, {'S06', 'S07'}):
            return 'storage'
        if pair in ({'C02', 'C06'}, {'C06', 'C07'}):
            return 'cooling'
        return None

    def service_side(self, destination):
        return (self.room_id, destination) in (('S05', 'S06'), ('C06', 'C02'), ('C06', 'C07'))

    def nearby_exit(self, player):
        if not player.grounded:
            return None
        return next((dest for dest, (x, y) in self.room.exits.items()
                     if abs(player.x - x) <= 74 and abs(player.y - y) <= 10), None)

    def hint(self, destination):
        gate = self.gate(destination)
        if gate and gate not in self.opened:
            device = '검사 걸쇠' if gate == 'storage' else '댐퍼'
            return f'W  {device} 열기' if self.service_side(destination) else f'{device} 잠김'
        if destination == 'END':
            return '토출 창 도달' if self.completed else 'W  토출 창 확인'
        name = REGIONS[region_of(destination)][destination].name
        return f'W  {destination} {name}'

    def draw_exits(self, transform, opacity):
        image = self.exit_sensor
        width, height = image.w // 2, image.h
        for destination, (x, y) in self.room.exits.items():
            gate = self.gate(destination)
            locked = gate is not None and gate not in self.opened
            left = x + 6
            bounds = (left, y, left + 2 * width, y + 2 * height)
            draw_image(image, transform, bounds, opacity, source=(width * locked, 0, width, height))

    def render_items(self):
        return (*self.scenery.items, RenderItem(self.draw_exits, draw_order=-2))


class RegionLevel(GameplayLevel):
    def __init__(self, images, region, induction_jump, buffer_cell, hp):
        super().__init__(images)
        self.start_room = next(iter(REGIONS[region]))
        self.entry_induction = induction_jump
        self.entry_buffer = buffer_cell
        self.entry_hp = hp

    def on_open(self):
        self.layout = self.spawn(RegionMap(self.images, self.entry_buffer))
        self._spawn_player(load_clips(self.images))
        self.charge_art = ChargeArt(self.images)
        self.link_art = LinkArt(self.images)
        self.combat_clips = load_combat_clips(self.images)
        self.enter_room(self.start_room)

    def _spawn_player(self, clips):
        self.player = self.spawn(Character(clips, self._show_motion_fx))
        self.player.hp = self.entry_hp
        self.player.induction_jump = self.entry_induction

    def enter_room(self, room_id, previous=None):
        for obj in self.objects:
            if isinstance(obj, (SpriteEffect, TeleportLink)):
                obj.destroy()
        self.mode.pending_charge = self.mode.teleport_link = self.player.arrival_link = None
        self._remove_skill_charge()
        for charge in self.charges:
            charge.destroy()
        self.charges.clear()
        layout = self.layout
        layout.load(room_id)
        room = layout.room
        self.world_bounds = self.player.world_bounds = (0, 0, *room.size)
        if previous:
            self.player.x, self.player.y = room.exits[previous]
        else:
            self.player.x, self.player.y = 160, room.terrain[0][3]
        self.environment_sites = tuple(((x - 12, y), (x + 12, y + 8)) for x, y in room.charges)
        self._reset_environment()

    def use_exit(self):
        layout = self.layout
        dest = layout.nearby_exit(self.player)
        if dest is None or self.mode.teleport_link is not None or not self.player.hp:
            return
        gate = layout.gate(dest)
        if gate and gate not in layout.opened:
            if layout.service_side(dest):
                layout.opened.add(gate)
            return
        if dest == 'END':
            layout.completed = True
        else:
            self.enter_room(dest, layout.room_id)

    def reset_combat(self):
        clips = self.player.clips
        self.player.destroy()
        self._spawn_player(clips)
        self.layout.opened.clear()
        self.layout.completed = False
        self._cast_cooldown = self._sword_stop_remaining = 0.0
        self.enter_room(self.start_room)


class RegionScene(CharacterScene):
    def __init__(self, region, *, induction_jump=False, buffer_cell=False, hp=Character.MAX_HP):
        images = ImageStore(ASSETS)
        level = RegionLevel(images, region, induction_jump, buffer_cell, hp)
        LevelScene.__init__(self, level, images=images, view_height=720)
        self.level.mode.event_to_world = self.event_to_world
        self.level.mode.cursor_to_world = self.cursor_to_world
        self.opening = self._pixel_target = self._pixel_size = None
        self.active_room = None
        self.map_open = False
        self.power_canvas = Canvas(DEFAULT_SIZE)
        self.room_label = self.power_canvas.add(Label('', anchor=(0, 1), x=32, y=-50, size=24))
        self.exit_label = self.power_canvas.add(Label('', anchor=(0, 1), x=32, y=-84, size=19))

    def _set_title(self):
        area = b'Storage' if region_of(self.level.layout.room_id) == 'storage' else b'Cooling'
        pico.SDL_SetWindowTitle(pico.window, b'Circuit Warden | ' + area + b' | W: passage | R: restart')

    def enter(self, engine):
        super().enter(engine)
        self._follow_camera(0, self.character.x)
        self.character.view_bounds = self.transform.bounds

    def handle_event(self, event):
        if event.type == pico.SDL_KEYDOWN and event.key == pico.SDLK_w:
            if not getattr(event, 'repeat', False):
                self.level.use_exit()
                self._follow_camera(0, self.character.x)
                self.character.view_bounds = self.transform.bounds
            return
        super().handle_event(event)

    def _follow_camera(self, dt, previous_x):
        transform = self.transform
        if not transform.valid:
            return
        layout = self.level.layout
        width, height = layout.room.size
        half_w = min(self.view_height * transform.viewport[2] / transform.viewport[3] / 2, width / 2)
        half_h = min(self.view_height / 2, height / 2)
        tx = min(max(self.character.x, half_w), width - half_w)
        ty = min(max(self.character.center[1], half_h), height - half_h)
        if layout.room_id != self.active_room:
            self.active_room = layout.room_id
            self.camera_center = tx, ty
            self._set_title()
        else:
            x, y = self.camera_center
            follow = -expm1(-dt / CAMERA_FOLLOW_SECONDS)
            self.camera_center = x + (tx - x) * follow, y + (ty - y) * follow

    def draw(self):
        super().draw()
        if self.engine.output_valid:
            layout = self.level.layout
            self.room_label.text = f'{layout.room_id}  {layout.room.name}'
            dest = layout.nearby_exit(self.character)
            self.exit_label.text = layout.hint(dest) if dest else ''
            self.renderer.draw_ui(self.power_canvas, self.power_canvas.transform(self.engine.viewport))
