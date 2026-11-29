"""파워서플라이 맵의 배치·충돌·렌더링."""

import json
from functools import partial
from math import hypot
from pathlib import Path

from game_framework import Collider, GameObject, RenderItem, draw_image, draw_rect
from game_framework.collision import blocking_contact, overlaps

from .character import BODY_HEIGHT, Character
from .environment_atmosphere import atmospheric_pass
from .layered_environment import LayeredEnvironment, intersects, parallax_bounds
from .room_camera import EXIT_REVEAL, CameraZone, ExitView


MAP_FILE = Path(__file__).resolve().parents[1] / 'assets/levels/power-supply/map.json'


def _clip(bounds, window):
    return (max(bounds[0], window[0]), max(bounds[1], window[1]),
            min(bounds[2], window[2]), min(bounds[3], window[3]))


class PowerSupplyMap(GameObject):
    def __init__(self, images):
        super().__init__()
        data = json.loads(MAP_FILE.read_text(encoding='utf-8'))
        world = data['world']
        self.half_width, self.half_height = world['width'] / 2, world['height'] / 2
        self.bounds = self._rect(0, 0, world['width'], world['height'])
        self.rooms = {room['id']: self._rect(*room['rect']) for room in data['camera']['rooms']}
        zones = json.loads(MAP_FILE.with_name('camera-zones.json').read_text(encoding='utf-8'))
        self.camera_zones = {
            room['id']: tuple(CameraZone(self._rect(*rect)) for rect in zones.get(room['id'], [room['rect']]))
            for room in data['camera']['rooms']}
        self.footprints = {room['id']: [self._rect(*r) for r in room['footprint']]
                           for room in data['camera']['rooms']}
        self.rims = {room['id']: [self._rect(*r) for r in room['rim']]
                     for room in data['camera']['rooms']}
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

        original = {key: tuple(rect for rect in self.teleport_barriers if any(
            intersects(rect, part) for part in footprint)) for key, footprint in self.footprints.items()}
        terrain_by_room = {key: list(rects) for key, rects in original.items()}
        self.scenery = LayeredEnvironment(images, 'power', self.rooms,
                                         lambda: terrain_by_room[self._visible_room()], self._visible_room)
        self.scenery.room_panels = self._camera_panels
        self.scenery.terrain_by_room = terrain_by_room
        ceilings = {
            key: {rect for rect in rims if rect[2]-rect[0] > rect[3]-rect[1]
                  and any(l < (rect[0]+rect[2])/2 < r and b < rect[1]-1 < t
                          for l, b, r, t in self.footprints[key])}
            for key, rims in self.rims.items()}
        self.scenery.platform_faces = {key: list(rims) for key, rims in self.rims.items()}
        self.scenery.ceiling_faces = {key: set(rects) for key, rects in ceilings.items()}
        self.scenery.openings = {key: list(parts) for key, parts in self.footprints.items()}
        self.scenery.platform_footprints = self.scenery.openings
        self.scenery.doors = {key: [] for key in self.rooms}
        self.passage_bounds = {}
        self.exit_views = {key: [] for key in self.rooms}
        self._panel_view = None
        for first, second, _, map_x, map_y, axis in self.passages:
            x, y = self._point(map_x, map_y)
            doorway = self._passage_bounds(x, y, axis, first, second)
            self.passage_bounds[first, second] = doorway
            l, b, r, t = doorway
            axis_index = 0 if axis == 'v' else 1
            edge = x if axis == 'v' else y
            first_side = 1 if axis == 'v' else -1
            low, high = (b, t) if axis == 'v' else (l, r)
            minimum, maximum = (l, r) if axis == 'v' else (b+1, t-1)
            for source, destination, side in ((first, second, first_side), (second, first, -first_side)):
                plane = min(max(edge+side*EXIT_REVEAL, minimum), maximum)
                self.exit_views[source].append(ExitView(destination, axis_index, plane, side, low, high, edge))
            # 절단면의 발판과 천장 두께까지 이웃 방에서 가져온다.
            half = BODY_HEIGHT / 2
            foot_l, _, foot_r, _ = Character.body.bounds
            stock = ((l+foot_l, b-24, r+foot_r, t+24) if axis == 'v' else
                     (l-16, b-half-24, r+16, t+half+16))
            for key, neighbor in ((first, second), (second, first)):
                self.scenery.doors[key].append(doorway)
                self.scenery.openings[key].extend(_clip(part, stock) for part in self.footprints[neighbor]
                                                  if intersects(part, stock))
                for rect in original[neighbor]:
                    if intersects(rect, stock) and rect not in original[key]:
                        piece = _clip(rect, stock)
                        terrain_by_room[key].append(piece)
                        if rect in self.rims[neighbor]:
                            self.scenery.platform_faces[key].append(piece)
                        if rect in ceilings[neighbor]:
                            self.scenery.ceiling_faces[key].add(piece)
        rotor = data['layers'][0]['rotor']
        self.fan_bounds = self._rect(*rotor['rect'])
        self.rotor_diameter = rotor['diameter_px']
        self.rotor = self.scenery.image('rotor')
        self.fan_shroud = self.scenery.image('fan-shroud')
        self.rotor_speed = rotor['degrees_per_second']
        self.rotor_angle = 0.0
        self.items = list(self.scenery.items)
        self.items.append(RenderItem(partial(self.scenery.draw_panels, self._draw_intake_fan,
                                            only=self.start_room), -8))
        self.power_inlet = images.load(MAP_FILE.parent / 'power-inlet-terminals.png')._borrow()
        self.items.append(RenderItem(partial(self.scenery.draw_panels, self._draw_power_inlet,
                                            only=self.start_room), -3))
        self.items.append(RenderItem(self._draw_busbar, -1, self.busbar))
        for kind, bounds in self.devices:
            self.items.append(RenderItem(partial(self._draw_device, kind, bounds), -1, bounds))
        sizes = {'relay': (116, 88), 'latch': (76, 64), 'output': (152, 96),
                 'conduit': (92, 88), 'inductor': (80, 88), 'buffer': (48, 72)}
        for station, (info, (x, y)) in self.stations.items():
            prop = info['kind']
            w, h = sizes[prop]
            self.scenery.image('station-' + prop)
            feet = y - 41.5
            bounds = (x - w / 2, feet, x + w / 2, feet + h)
            self.items.append(RenderItem(partial(self._draw_station, station, prop, bounds), -1, bounds))

    def _visible_room(self):
        self._last_room = self.room_at(self.level.player.center, self._last_room) or self._last_room
        return self._last_room

    def _camera_panels(self, view):
        room = self._visible_room()
        if self._panel_view == (room, view):
            return self._panels

        def visible(gate, bounds):
            axis, across = gate.axis, 1-gate.axis
            return (bounds[axis] < gate.wall_edge < bounds[axis+2]
                    and gate.low < bounds[across+2] and gate.high > bounds[across])

        # 세 방이 한 화면에 걸리는 모서리도 어느 쪽에서 진입하든 같은 면으로 나눈다.
        connected = {room}
        pending = [room]
        while pending:
            for gate in self.exit_views[pending.pop()]:
                if gate.destination not in connected and visible(gate, view):
                    pending.append(gate.destination)
                    connected.add(gate.destination)
        panels = []

        def split(key, bounds, visited):
            for gate in self.exit_views[key]:
                if gate.destination in visited or not visible(gate, bounds):
                    continue
                axis, plane = gate.axis, gate.wall_edge
                local, neighbor = list(bounds), list(bounds)
                local[axis+2 if gate.side > 0 else axis] = plane
                neighbor[axis if gate.side > 0 else axis+2] = plane
                split(gate.destination, tuple(neighbor), visited | {key})
                bounds = tuple(local)
            panels.append((key, bounds))

        split(min(connected), view, set())
        self._panel_view, self._panels = (room, view), panels
        return panels

    def on_destroy(self):
        self.scenery.atmosphere.close()

    def _passage_bounds(self, x, y, axis, first, second):
        solids = self.teleport_barriers
        if axis == 'v':
            shell = [(b, t) for l, b, r, t in solids if l <= x <= r]
            floor = max(t for b, t in shell if t <= y)
            roof = min(b for b, t in shell if b >= y)
            return (x-184, floor, x+184, roof)
        # 점프·낙하를 막는 실물 발판에 도착하면 캐릭터 중심도 전환선까지 갈 수 있어야 한다.
        shell = [(l, r) for l, b, r, t in solids if b <= y <= t]
        left = max(r for l, r in shell if r <= x)
        right = min(l for l, r in shell if l >= x)
        for room in (first, second):
            part = next(p for p in self.footprints[room] if p[0] <= x <= p[2] and p[1] <= y <= p[3])
            left, right = max(left, part[0]), min(right, part[2])
        half = BODY_HEIGHT / 2
        shaft = [(b, t) for l, b, r, t in solids if left < r and l < right]
        floor = max((t for b, t in shaft if t < y), default=y-154-half)
        roof = min((b for b, t in shaft if b > y), default=y+154+half)
        return (left, max(y-154, min(y, floor+half)), right, min(y+154, max(y, roof-half)))

    def _point(self, x, y):
        return x - self.half_width, self.half_height - y

    def _rect(self, x, y, w, h):
        left, top = self._point(x, y)
        return left, top - h, left + w, top

    def room_at(self, position, from_room=None):
        x, y = position
        room = next((room for room, parts in self.footprints.items()
                     if any(left <= x < right and bottom < y <= top for left,bottom,right,top in parts)), None)
        if from_room and room and room != from_room:
            for gate in self.exit_views[from_room]:
                if gate.destination != room or not gate.low <= position[1-gate.axis] <= gate.high:
                    continue
                back = next(g for g in self.exit_views[room] if g.destination == from_room)
                low, high = sorted((gate.edge, back.edge))
                if low <= position[gate.axis] <= high:
                    return from_room
        return room

    def update(self, dt):
        self.scenery.update(dt)
        self.notice_time = max(0, self.notice_time - dt)
        self.rotor_angle = (self.rotor_angle + self.rotor_speed * dt) % 360

    def reset(self):
        self.induction = self.buffer_cell = False
        self._last_room = self.start_room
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
        room = self._visible_room()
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
        room = self._visible_room()
        if self.room_at((x, y), room) != room:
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

    def _draw_intake_fan(self, key, transform, opacity):
        if 'mid' not in self.scenery.visible_layers:
            return
        l, b, r, t = self.rooms[self.start_room]
        origin = ((l + r) / 2, (b + t) / 2)
        bounds = parallax_bounds(self.fan_bounds, transform.center, origin, 'mid')
        if not intersects(bounds, transform.bounds):
            return
        # 온전한 날개를 프레임 개구 안에 둔다. 캔버스 여백도 회전 지름에 포함한다.
        left, bottom, right, top = bounds
        width, height = right-left, top-bottom
        # 새 하우징의 세로 비례와 원형 개구를 유지한다. 원화의 구멍 중심은 위에서 45.2%다.
        frame_width = min(width, height*self.fan_shroud.w/self.fan_shroud.h)
        frame_height = frame_width*self.fan_shroud.h/self.fan_shroud.w
        x, y = (left+right)/2, bottom+frame_height*.548
        radius = min(self.rotor_diameter/2, frame_width*.42)

        def draw():
            draw_image(self.rotor, transform, (x-radius,y-radius,x+radius,y+radius), opacity,
                       angle=self.rotor_angle)
            draw_image(self.fan_shroud, transform,
                       (x-frame_width/2,bottom,x+frame_width/2,bottom+frame_height), opacity)

        atmospheric_pass(self.scenery.atmosphere, draw, .38)

    def _draw_power_inlet(self, key, transform, opacity):
        x, y = self.power_entry
        # 오른쪽 나사 단자의 중심을 스파크와 방전의 공통 원점에 맞춘다.
        # 상단 실장판은 천장 단면 뒤로 들어가고 플레이 동선은 건드리지 않는다.
        width = 1520
        height = width * self.power_inlet.h / self.power_inlet.w
        u, v = .753, .542
        bounds = (x - width * u, y - height * (1-v),
                  x + width * (1-u), y + height * v)
        draw_image(self.power_inlet, transform, bounds, opacity)

    def _visible_device(self, bounds, transform):
        return 'terrain' in self.scenery.visible_layers and any(
            intersects(bounds, view) and any(intersects(bounds, part) for part in self.footprints[room])
            for room, view in self._camera_panels(transform.bounds))

    def _draw_busbar(self, transform, opacity):
        if not self._visible_device(self.busbar, transform):
            return
        self.scenery.draw_terrain(self.busbar, transform, opacity)
        if not self.power_restored:
            x, y, r, t = self.busbar
            draw_rect(transform, (x, t-4, r, t), (255, 172, 56), opacity)

    def _draw_device(self, kind, bounds, transform, opacity):
        x, y, r, t = bounds
        if not self._visible_device(bounds, transform):
            return
        closed = bounds in self.closed_shutters
        shutter = self.scenery.image('shutter')
        if closed:
            draw_image(shutter, transform, bounds, opacity)
        else:
            # 열린 문은 윗틀에 수납된다. 같은 배율에서 드러난 상단 립만 보인다.
            lip = min(14, t-y)
            source_height = max(1, round(shutter.h * lip / (t-y)))
            draw_image(shutter, transform, (x, t-lip, r, t), opacity,
                       source=(0, 0, shutter.w, source_height))
        draw_rect(transform, (x+3, t-9, r-3, t-4),
                  (244, 162, 75) if closed else (108, 227, 202), opacity)

    def _draw_station(self, key, prop, bounds, transform, opacity):
        if not self._visible_device(bounds, transform):
            return
        if key == 'pickup' and self.induction or key == 'buffer' and self.buffer_cell:
            return
        draw_image(self.scenery.image('station-' + prop), transform, bounds, opacity)
        on = (prop == 'conduit' and self.induction or key == 'relay' and self.power_restored
              or key == 'hatch-release' and self.hatch_released or key == 'output' and self.boss_defeated)
        if on:
            x, y, r, _ = bounds
            center = (x + r) / 2
            for dx in (-13, 0, 13):
                draw_rect(transform, (center+dx-3, y+6, center+dx+3, y+10), (123, 252, 216), opacity)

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
            for part in self.footprints[key]:
                rect(part, (42, 121, 128) if key==current else (54, 75, 89))
            for edge in self.rims[key]:
                rect(edge, (111, 143, 145))
        for a, b, kind, map_x, map_y, axis in self.passages:
            if a not in self.visited and b not in self.visited:
                continue
            horizontal = axis == 'v'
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

    def render_items(self):
        return self.items
