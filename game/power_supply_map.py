"""파워서플라이 맵의 배치·충돌·렌더링."""

import json
from functools import partial
from math import hypot
from pathlib import Path

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl
from game_framework import Collider, GameObject, RenderItem, draw_image, draw_rect
from game_framework.collision import blocking_contact, overlaps


MAP_FILE = Path(__file__).resolve().parents[1] / 'assets/levels/power-supply/map.json'


class PowerSupplyMap(GameObject):
    def __init__(self, images):
        super().__init__()
        data = json.loads(MAP_FILE.read_text(encoding='utf-8'))
        world = data['world']
        self.half_width, self.half_height = world['width'] / 2, world['height'] / 2
        self.bounds = self._rect(0, 0, world['width'], world['height'])
        self.rooms = {room['id']: self._rect(*room['rect']) for room in data['camera']['rooms']}
        self.terrain = tuple(
            Collider(self._rect(*rect), 'terrain', blocks={'player', 'enemy'})
            for rect in data['collision']['rects'])
        self.devices = tuple((item['kind'], self._rect(*item['rect']))
                             for item in data['collision']['power_devices'])
        self.boss_gate = next(bounds for kind, bounds in self.devices if kind == 'boss-shutter')
        self.busbar = self._rect(*data['collision']['busbar'])
        self.teleport_barriers = tuple(collider.bounds for collider in self.terrain)
        self.stations = {item['id']: (item, self._point(item['x'], item['y']))
                         for item in data['interactions']}
        self.room_names = {room['id']: room['name'] for room in data['camera']['rooms']}
        self.passages = data['passages']
        player_spawn = next(entry for entry in data['spawns'] if entry['id'] == 'start')
        self.player_start = self._point(player_spawn['x'], player_spawn['feet_y'])
        self.enemy_spawns = tuple(
            (entry['kind'], self._point(*entry['position']),
             tuple(x - self.half_width for x in entry['x_limits']))
            for entry in data['enemies'])
        self.start_room = self.room_at(self.player_start)
        _, intake_bottom, _, intake_top = self.rooms[self.start_room]
        self.start_camera_y = (intake_bottom + intake_top) / 2
        self.power_entry = self._point(*player_spawn['entry_origin'])
        self.charge_sites = tuple(tuple(self._point(*point) for point in anchor['variants'])
                                  for anchor in data['anchors'].values())
        output = next(item for item in data['interactions'] if item['id'] == 'output')
        self.output = self._point(output['x'], output['y'])
        self.output_reach = output['reach']
        self.output_lock = self._rect(*data['collision']['output_lock'])
        self.reset()

        def load(name):
            image = images.load(MAP_FILE.parent / data['props'][name]['image'])._borrow()
            _sdl(pico.SDL_SetTextureScaleMode(image.texture, pico.SDL_ScaleModeNearest))
            return image

        self.chambers = [(self.rooms[room['id']], load(room['art']))
                         for room in data['camera']['rooms']]
        self.hardware = {name: load(name) for name in
                         ('braid', 'shutter', 'earth-bond', 'clamp', 'socket', 'test-pins', 'spindle', 'filter-cap')}
        rotor = data['layers'][0]['rotor']
        self.rotor = load(rotor['prop'])
        self.fan_bounds = self._rect(*rotor['rect'])
        self.rotor_diameter = rotor['diameter_px']
        self.rotor_speed = rotor['degrees_per_second']
        self.rotor_angle = 0.0
        self.items = [RenderItem(self._draw_background, draw_order=-5)]
        for obj in data['objects']:
            image = load(obj['prop'])
            scale = obj['scale']
            ax, ay = obj['anchor_px']
            bounds = self._rect(obj['x'] - ax * scale, obj['y'] - ay * scale,
                                image.w * scale, image.h * scale)
            order = 3 if obj['occupant_policy'] == 'static_front' else -2
            self.items.append(RenderItem(partial(self._draw, image, bounds), order, bounds))
        self.items.append(RenderItem(self._draw_busbar, -1, self.busbar))
        for kind, bounds in self.devices:
            self.items.append(RenderItem(partial(self._draw_device, kind, bounds), -1, bounds))
        art = {'relay': ('earth-bond', 116, 88), 'latch': ('clamp', 76, 64),
               'output': ('socket', 152, 96), 'conduit': ('test-pins', 92, 88),
               'inductor': ('spindle', 80, 88), 'buffer': ('filter-cap', 48, 72)}
        for station, (info, (x, y)) in self.stations.items():
            prop, w, h = art[info['kind']]
            feet = y - 41.5
            bounds = (x - w / 2, feet, x + w / 2, feet + h)
            self.items.append(RenderItem(partial(self._draw_station, station, prop, bounds), -1, bounds))

    def _point(self, x, y):
        return x - self.half_width, self.half_height - y

    def _rect(self, x, y, w, h):
        left, top = self._point(x, y)
        return left, top - h, left + w, top

    def room_at(self, position):
        x, y = position
        return next((room for room, (left, bottom, right, top) in self.rooms.items()
                     if left <= x < right and bottom < y <= top), None)

    def update(self, dt):
        self.notice_time = max(0, self.notice_time - dt)
        self.rotor_angle = (self.rotor_angle + self.rotor_speed * dt) % 360

    def reset(self):
        self.induction = self.buffer_cell = False
        self.visited = {self.start_room}
        self.notice = ''
        self.notice_time = 0
        self.reached_output = False
        self.power_restored = False
        self.hatch_released = False
        self.boss_defeated = False
        self._place_devices()

    def defeat_boss(self):
        self.boss_defeated = True
        self._place_devices()

    def _place_devices(self):
        self.closed_shutters = tuple(bounds for kind, bounds in self.devices
                                     if (kind == 'shutter' and not self.power_restored)
                                     or (kind == 'hatch' and not self.hatch_released)
                                     or (kind == 'boss-shutter' and not self.boss_defeated))
        self.colliders = self.terrain + tuple(
            Collider(bounds, 'terrain', blocks={'player', 'enemy'}) for bounds in self.closed_shutters)

    def _interaction(self, player):
        if not player.hp or not player.grounded:
            return None
        for key, (info, pos) in self.stations.items():
            if info['kind'] == 'output' or hypot(pos[0]-player.center[0], pos[1]-player.center[1]) > info['reach']:
                continue
            if (key == 'relay' and self.power_restored or key == 'hatch-release' and self.hatch_released
                    or key == 'pickup' and self.induction or key == 'buffer' and self.buffer_cell):
                continue
            return key
        return None

    def interaction_hint(self, player):
        key = self._interaction(player)
        if key is None:
            return None
        if self.stations[key][0]['kind'] == 'conduit':
            return 'W  RIDE WINDING' if self.induction else 'OPEN CIRCUIT  /  WINDING CORE MISSING'
        return {'relay': 'W  RESTORE EARTH BOND', 'hatch-release': 'W  UNLATCH RETURN',
                'pickup': 'W  TAKE WINDING CORE', 'buffer': 'W  TAKE FILTER CAPACITOR'}[key]

    def navigation_hint(self, player):
        room = self.room_at(player.center)
        if self.reached_output or room is None:
            return None
        if room in ('load-test-chamber', 'output-terminal') and self.boss_defeated:
            return 'LEFT TO OUTPUT TERMINAL' if player.x > self.output[0] else 'RIGHT TO OUTPUT TERMINAL'
        if self.notice_time:
            return self.notice
        if room == 'breaker' and not self.power_restored:
            return 'TEST INTERLOCK  /  RESTORE EARTH BOND'
        return self.room_names[room] + '  /  TAB MAP'

    def interact(self, player):
        key = self._interaction(player)
        if key is None:
            return
        info = self.stations[key][0]
        if info['kind'] == 'conduit':
            if self.induction and player.can_place_center(self.stations[info['to']][1]):
                player.arrive_at_charge(self.stations[info['to']][1])
            return
        if key == 'relay':
            self.power_restored = True
            self.notice = 'EARTH BONDED  /  TEST INTERLOCK OPEN'
        elif key == 'hatch-release':
            self.hatch_released = True
            self.notice = 'RETURN SHUTTER OPEN'
        elif key == 'pickup':
            self.induction = player.induction_jump = True
            self.notice = 'WINDING CORE  /  SPACE IN AIR  /  W AT CONTACTS'
        elif key == 'buffer':
            self.buffer_cell = True
            self.notice = 'FILTER CAPACITOR  /  EXTENDED CHARGE REACH'
        self.notice_time = 4
        self._place_devices()

    def damage_on_busbar(self, player):
        if (not self.power_restored and not player.teleport_guard_remaining
                and overlaps(player.hurt_box, self.busbar)):
            left, _, right, _ = self.busbar
            direction = -1 if player.x < (left + right) / 2 else 1
            if player.take_hit(direction):
                return direction
        return None

    def blocks_teleport(self, player, x, y):
        cx, cy = player.center
        if self.room_at((x, y)) != self.room_at((cx, cy)):
            return True
        left, bottom, right, top = self.output_lock
        if not self.power_restored and left <= x <= right and bottom <= y <= top:
            return True
        return any(blocking_contact(player.hurt_box, bounds, (x - cx, y - cy)) is not None
                   for bounds in self.closed_shutters + self.teleport_barriers)

    def check_output(self, player):
        if (self.reached_output or not self.power_restored or not self.boss_defeated
                or not player.hp or not player.grounded):
            return False
        x, y = player.center
        self.reached_output = hypot(x - self.output[0], y - self.output[1]) <= self.output_reach
        return self.reached_output

    def _draw_background(self, transform, opacity):
        draw_rect(transform, transform.bounds, (9, 15, 22), opacity)
        vx, vy, vr, vt = transform.bounds
        for (left, bottom, right, top), image in self.chambers:
            x0, y0, x1, y1 = max(vx, left), max(vy, bottom), min(vr, right), min(vt, top)
            if x0 >= x1 or y0 >= y1:
                continue
            # A distant chamber moves one quarter as fast as the attached decks.
            scale = max((vr - vx) / image.w, (vt - vy) / image.h,
                        (.25 * (right - left) + .75 * (vr - vx)) / image.w,
                        (.25 * (top - bottom) + .75 * (vt - vy)) / image.h)
            cx, cy = transform.center
            ox = .25 * (left + right) / 2 + .75 * cx - image.w * scale / 2
            oy = .25 * (bottom + top) / 2 + .75 * cy + image.h * scale / 2
            sx = min(image.w - 1, max(0, round((x0 - ox) / scale)))
            sy = min(image.h - 1, max(0, round((oy - y1) / scale)))
            sw = max(1, min(image.w - sx, round((x1 - x0) / scale)))
            sh = max(1, min(image.h - sy, round((y1 - y0) / scale)))
            draw_image(image, transform, (x0, y0, x1, y1), opacity, source=(sx, sy, sw, sh))
        if overlaps(self.fan_bounds, transform.bounds):
            left, bottom, right, top = self.fan_bounds
            x, y = (left + right) / 2, (bottom + top) / 2
            radius = self.rotor_diameter / 2
            draw_image(self.rotor, transform, (x - radius, y - radius, x + radius, y + radius),
                       opacity, angle=self.rotor_angle)

    def _draw_busbar(self, transform, opacity):
        draw_image(self.hardware['braid'], transform, self.busbar, opacity)
        if not self.power_restored:
            x, y, r, t = self.busbar
            draw_rect(transform, (x, t-4, r, t), (255, 172, 56), opacity)

    def _draw_device(self, kind, bounds, transform, opacity):
        x, y, r, t = bounds
        closed = bounds in self.closed_shutters
        panel = bounds if closed else (x, t-14, r, t)
        draw_image(self.hardware['shutter'], transform, panel, opacity)
        draw_rect(transform, (x+3, t-9, r-3, t-4),
                  (244, 162, 75) if closed else (108, 227, 202), opacity)

    def _draw_station(self, key, prop, bounds, transform, opacity):
        if key == 'pickup' and self.induction or key == 'buffer' and self.buffer_cell:
            return
        draw_image(self.hardware[prop], transform, bounds, opacity)
        x, y, r, t = bounds
        on = (prop == 'test-pins' and self.induction or key == 'relay' and self.power_restored
              or key == 'hatch-release' and self.hatch_released or key == 'output' and self.boss_defeated)
        if on:
            draw_rect(transform, (x+6, y+3, r-6, y+8), (123, 252, 216), opacity)

    def draw_map(self, transform, current, player):
        left, bottom, right, top = transform.bounds
        w, h = right-left, top-bottom
        draw_rect(transform, transform.bounds, (8, 18, 29), .94)
        scale = min(.86*w/(2*self.half_width), .72*h/(2*self.half_height))
        cx, cy = (left+right)/2, (top+bottom)/2
        def rect(bounds, color, inset=0):
            a,b,c,d = bounds
            draw_rect(transform,(cx+a*scale+inset,cy+b*scale+inset,
                                 cx+c*scale-inset,cy+d*scale-inset),color)
        for key in self.visited:
            rect(self.rooms[key], (42, 121, 128) if key==current else (54, 75, 89), 4)
        for a, b, kind, map_x, map_y in self.passages:
            if a not in self.visited and b not in self.visited:
                continue
            horizontal = self.rooms[a][2] == self.rooms[b][0]
            x, y = self._point(map_x, map_y)
            dx, dy = (45, 12) if horizontal else (12, 55)
            locked = (kind == 'shutter' and not self.power_restored
                      or kind == 'boss-shutter' and not self.boss_defeated
                      or kind == 'hatch' and not self.hatch_released)
            color = (246, 104, 73) if locked else (218, 175, 99)
            rect((x-dx, y-dy, x+dx, y+dy), color)
            if kind == 'drop':
                rect((x-32, y-58, x+32, y-42), color)
        for key,(info,(x,y)) in self.stations.items():
            if self.room_at((x,y)) in self.visited:
                rect((x-20,y-20,x+20,y+20),(118,211,200))
        x,y=player.center
        rect((x-30,y-30,x+30,y+30),(255,245,214))

    @staticmethod
    def _draw(image, bounds, transform, opacity):
        draw_image(image, transform, bounds, opacity)

    def render_items(self):
        return self.items
