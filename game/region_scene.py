"""PSU 2차 출력 여과부와 방열·배기부를 잇는 보행 장면."""

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl
from game_framework import Canvas, Collider, GameObject, ImageStore, Label, LevelScene, RenderItem, draw_image
from game_framework.collision import blocking_contact, overlaps

from .character import Character, load_clips
from .charge import ChargeArt
from .effects import SpriteEffect, TransientEffect
from .encounters import ENCOUNTERS, room_encounters
from .enemy import ENEMY_TYPES, load_enemy_clips
from .gimmick_art import GimmickArt
from .layered_environment import LayeredEnvironment
from .level_gimmicks import (BOARD_BOUNDS, BOARD_DELAY, BOARD_REST, BOARD_SWING, FAN_CYCLE,
                             FAN_OPENING, PIN_BOUNDS, SPRING_BOUNDS, SPRING_SPEED, WIND_BOUNDS,
                             WIND_CYCLE, WIND_SPEED, cycle_phase, fan_angle, hits_spring,
                             pin_contact, rotor_contact)
from .level_pits import LevelPits
from .region_rooms import REGIONS
from .room_camera import CameraRig, CameraZone
from .scene import ASSETS, DEFAULT_SIZE, CharacterScene, GameplayLevel, load_combat_clips
from .service_passage import PassageArt, ServiceRun, region_mouths
from .teleport_link import LinkArt, TeleportLink


def region_of(room_id):
    return 'storage' if room_id.startswith('S') else 'cooling'


class RegionMap(GameObject):
    def __init__(self, images, buffer_cell):
        super().__init__()
        self.images = images
        self.gimmick_art = GimmickArt(images)
        self.exit_sensor = images.load('levels/environment/components/service-sensor.png')._borrow()
        self.shutter = images.load('levels/environment/structure/shutter.png')._borrow()
        _sdl(pico.SDL_SetTextureScaleMode(self.exit_sensor.texture, pico.SDL_ScaleModeNearest))
        self.buffer_cell = buffer_cell
        self.environments = {}
        self.opened = set()
        self.completed = False
        self.room_id = None

    def load(self, room_id):
        self.room_id = room_id
        self.wind_elapsed = 0.
        self.fan_elapsed = self.spring_fraction = self.board_load = self.board_fraction = 0.
        self.board_elapsed = None
        self.spring_attack = None
        region = region_of(room_id)
        rooms = REGIONS[region]
        self.rooms = {key: (0, 0, *room.size) for key, room in rooms.items()}
        self.room = rooms[room_id]
        if region not in self.environments:
            self.environments[region] = LayeredEnvironment(
                self.images, region, {key: (0, 0, *room.size) for key, room in rooms.items()},
                lambda: self.room.terrain, lambda: self.room_id)
        self.scenery = self.environments[region]
        self.mouths = region_mouths(room_id, self.room)
        self.set_colliders()

    def set_colliders(self):
        self.physical_terrain = self.room.terrain
        if self.room_id == 'S06' and self.board_elapsed is None:
            self.physical_terrain += (BOARD_BOUNDS,)
        shutters = []
        for m in self.mouths:
            if self.locked(self.gate(m.destination)):
                l, r = sorted((m.x+32*m.side, m.x+44*m.side))
                shutters.append((l,m.feet,r,m.feet+126))
        self.closed_shutters = tuple(shutters)
        self.colliders = tuple(Collider(rect, 'terrain', blocks={'player', 'enemy'})
                               for rect in (*self.physical_terrain, *shutters))

    def update(self, dt):
        self.scenery.update(dt)
        player = self.level.player
        if self.room_id == 'C03':
            self.wind_elapsed += dt
            if (self.wind_phase == 'active' and player.state not in ('dash', 'hurt')
                    and not player.teleport_guard_remaining and overlaps(player.hurt_box, WIND_BOUNDS)):
                player.x = player.clamped_horizontal_target(player.x + WIND_SPEED * dt)
        elif self.room_id == 'C07':
            self.fan_elapsed += dt
        elif self.room_id == 'S06':
            self._update_board(player, dt)
        elif self.room_id == 'S02':
            self.spring_fraction = max(0., self.spring_fraction - dt / .4)

    def _update_board(self, player, dt):
        left, _, right, top = BOARD_BOUNDS
        if self.board_elapsed is None:
            stood = (abs(player.y - top) < .01 and left < player.hurt_box[2]
                     and player.hurt_box[0] < right and player.grounded)
            self.board_load = self.board_load + dt if stood else 0.
            if self.board_load + 1e-9 >= BOARD_DELAY:
                self.board_elapsed = 0.
                self.set_colliders()
            return
        self.board_elapsed += dt
        if self.board_elapsed < BOARD_SWING:
            self.board_fraction = self.board_elapsed / BOARD_SWING
        elif self.board_elapsed <= BOARD_SWING + BOARD_REST:
            self.board_fraction = 1.
        elif player.y < top and left < player.hurt_box[2] and player.hurt_box[0] < right:
            # 회수턱에서 다시 올라갈 머리 공간을 워든이 나갈 때까지 열어 둔다.
            self.board_elapsed = BOARD_SWING + BOARD_REST
            self.board_fraction = 1.
        else:
            self.board_fraction = max(0., 1 - (self.board_elapsed - BOARD_SWING - BOARD_REST) / BOARD_SWING)
            if self.board_fraction == 0:
                self.board_elapsed = None
                self.board_load = 0.
                self.set_colliders()

    @property
    def wind_phase(self):
        return cycle_phase(self.wind_elapsed, WIND_CYCLE)

    @property
    def fan_phase(self):
        return cycle_phase(self.fan_elapsed, FAN_CYCLE)

    @property
    def fan_angle(self):
        return fan_angle(self.fan_elapsed)

    def resolve_gimmicks(self, player):
        if self.room_id == 'S02':
            for sweep in player.attack_sweeps:
                if (sweep.sword is player.down_blade and sweep.attack_id != self.spring_attack
                        and hits_spring(sweep)):
                    self.spring_attack = sweep.attack_id
                    self.spring_fraction = 1.
                    player.rebound_from_downstrike(player.y, speed=SPRING_SPEED)
                    break
            return
        if player.teleport_guard_remaining or player.invulnerability_remaining:
            return
        if self.room_id == 'S04' and pin_contact(player.hurt_box):
            bounds = PIN_BOUNDS
        elif self.room_id == 'C07' and self.fan_phase == 'active' and rotor_contact(player.hurt_box, self.fan_angle):
            bounds = FAN_OPENING
        else:
            return
        direction = -1 if player.x < (bounds[0] + bounds[2]) / 2 else 1
        if player.take_hit(direction):
            self.level._show_player_hit(player.center, direction)

    def on_destroy(self):
        for scenery in self.environments.values():
            scenery.atmosphere.close()

    def room_at(self, position, from_room=None):
        x, y = position
        width, height = self.room.size
        return self.room_id if 0 <= x <= width and 0 <= y <= height else None

    def _visible_room(self):
        return self.room_id

    def blocks_teleport(self, player, x, y):
        cx, cy = player.center
        return self.room_at((x, y)) is None or any(
            blocking_contact(player.hurt_box, rect, (x-cx, y-cy)) is not None
            for rect in self.closed_shutters)

    def gate(self, destination):
        # 잠금·지름길은 같은 서비스 레버 상태를 공유한다.
        pair = frozenset((self.room_id, destination))
        if pair in ({'S05', 'S06'}, {'S06', 'S07'}):
            return 'storage'
        if pair in ({'C02', 'C06'}, {'C06', 'C07'}):
            return 'cooling'
        if pair == {'C01', 'C08'}:
            return 'exhaust-return'
        return None

    def locked(self, gate):
        if gate == 'exhaust-return':
            return not self.completed
        return gate is not None and gate not in self.opened

    def service_side(self, destination):
        return (self.room_id, destination) in (('S05', 'S06'), ('C06', 'C02'), ('C06', 'C07'))

    def nearby_exit(self, player):
        if not player.grounded:
            return None
        return next((m.destination for m in self.mouths if m.nearby(player)), None)

    def hint(self, destination):
        gate = self.gate(destination)
        if self.locked(gate):
            if gate == 'exhaust-return':
                return '배기 루버에서 열리는 정비 통로'
            device = '출력부 정비 걸쇠' if gate == 'storage' else '배기 셔터'
            return f'W  {device} 열기' if self.service_side(destination) else f'{device} 잠김'
        if destination == 'END':
            return '배기구 도달 · 방열판 입구 귀환로 열림' if self.completed else '배기구'
        if destination == 'power-output':
            return '←  DC 출력 단자'
        name = REGIONS[region_of(destination)][destination].name
        side = next(m.side for m in self.mouths if m.destination == destination)
        return f'{"←" if side < 0 else "→"}  {name}'

    def draw_exits(self, transform, opacity):
        image = self.exit_sensor
        width, height = image.w // 2, image.h
        for mouth in self.mouths:
            gate = self.gate(mouth.destination)
            locked = self.locked(gate)
            if locked:
                panel_width = 126*self.shutter.w/self.shutter.h
                l,r = sorted((mouth.x+32*mouth.side, mouth.x+(32+panel_width)*mouth.side))
                draw_image(self.shutter, transform, (l,mouth.feet,r,mouth.feet+126), opacity)
            if not gate and mouth.destination != 'END':
                continue
            left = mouth.x + 6
            bounds = (left, mouth.feet, left + 2 * width, mouth.feet + 2 * height)
            draw_image(image, transform, bounds, opacity, source=(width * locked, 0, width, height))

    def render_items(self):
        items = (*self.scenery.items, RenderItem(self.draw_exits, draw_order=-2))
        if self.room_id in ('S02', 'S04', 'S06', 'C03', 'C07'):
            return (*items, RenderItem(self._draw_gimmick, draw_order=-3 if self.room_id == 'C07' else -1))
        return items

    def _draw_gimmick(self, transform, opacity):
        art = self.gimmick_art
        if self.room_id == 'C03':
            art.draw_wind(transform, opacity, WIND_BOUNDS, self.wind_phase, self.wind_elapsed)
        elif self.room_id == 'C07':
            art.draw_fan(transform, opacity, FAN_OPENING, self.fan_phase, self.fan_angle)
        elif self.room_id == 'S02':
            art.draw_spring(transform, opacity, SPRING_BOUNDS, self.spring_fraction)
        elif self.room_id == 'S04':
            art.draw_pins(transform, opacity, PIN_BOUNDS)
        elif self.room_id == 'S06':
            art.draw_board(transform, opacity, BOARD_BOUNDS, self.board_fraction,
                           self.board_load > 0 and self.board_elapsed is None)


class RegionLevel(GameplayLevel):
    def __init__(self, images, region, induction_jump, buffer_cell, hp):
        super().__init__(images)
        self.start_room = next(iter(REGIONS[region]))
        self.entry_induction = induction_jump
        self.entry_buffer = buffer_cell
        self.entry_hp = hp
        self.enemy_health = {}

    def on_open(self):
        self.layout = self.spawn(RegionMap(self.images, self.entry_buffer))
        self.pits = self.spawn(LevelPits(('storage', 'cooling'), self.layout._visible_room))
        self._spawn_player(load_clips(self.images))
        self.charge_art = ChargeArt(self.images)
        self.link_art = LinkArt(self.images)
        self.combat_clips = load_combat_clips(self.images)
        kinds = {entry['kind'] for room, entries in ENCOUNTERS.items()
                 if room in REGIONS['storage'] or room in REGIONS['cooling'] for entry in entries}
        self._enemy_clips = {kind: load_enemy_clips(self.images, kind) for kind in kinds}
        self.enter_room(self.start_room)
        self.passage = self.spawn(PassageArt(lambda: self.layout.mouths, self.images,
                                  material=lambda: self.layout.scenery.image('section-roof')))

    def _spawn_player(self, clips):
        self.player = self.spawn(Character(clips, self._show_motion_fx))
        self.player.hp = self.entry_hp
        self.player.induction_jump = self.entry_induction

    def _update_environment(self):
        super()._update_environment()
        self.layout.resolve_gimmicks(self.player)

    def enter_room(self, room_id, previous=None):
        self.save_enemies()
        for enemy in self.enemies:
            enemy.destroy()
        self.enemies.clear()
        for obj in self.objects:
            if isinstance(obj, (TransientEffect, TeleportLink)):
                obj.destroy()
        self.impact_clock.clear()
        self.impact_shake.clear()
        self.mode.pending_charge = self.mode.teleport_link = self.player.arrival_link = None
        self._clear_skill_charges()
        for charge in self.charges:
            charge.destroy()
        self.charges.clear()
        layout = self.layout
        layout.load(room_id)
        self.pits.reset()
        room = layout.room
        self.world_bounds = self.player.world_bounds = (0, 0, *room.size)
        if previous:
            mouth = next(m for m in layout.mouths if m.destination == previous)
            mouth.land(self.player)
            self.arrival = mouth
            self.passage.arrival = 1.
        else:
            self.player.x, self.player.y = 160, room.terrain[0][3]
            self.arrival = None
        self.environment_sites = tuple(((x - 12, y), (x + 12, y + 8)) for x, y in room.charges)
        self._reset_environment()
        self.spawn_room_enemies()
        self.pits.observe(self.player)

    def save_enemies(self):
        if self.layout.room_id is not None and self.enemies:
            self.enemy_health[self.layout.room_id] = tuple(enemy.hp for enemy in self.enemies)

    def spawn_room_enemies(self):
        room = self.layout.room_id
        health = self.enemy_health.get(room, ())
        for index, entry in enumerate(room_encounters(room)):
            enemy = self.spawn(ENEMY_TYPES[entry['kind']](self._enemy_clips[entry['kind']],
                               position=tuple(entry['position']), x_limits=tuple(entry['x_limits']), room=room))
            self.enemies.append(enemy)
            if index < len(health):
                enemy.hp = health[index]
                if enemy.hp == 0:
                    enemy.destroy()

    def use_exit(self, dest=None, *, interact=True):
        layout = self.layout
        dest = dest or layout.nearby_exit(self.player)
        if dest is None or self.mode.teleport_link is not None or not self.player.hp:
            return
        gate = layout.gate(dest)
        if layout.locked(gate):
            if interact and layout.service_side(dest):
                layout.opened.add(gate)
                layout.set_colliders()
            return
        if interact:
            return
        if dest == 'END':
            layout.completed = True
            layout.set_colliders()
            self.arrival = next(m for m in layout.mouths if m.destination == dest)
        elif dest == 'power-output':
            return dest
        else:
            self.enter_room(dest, layout.room_id)

    def reset_combat(self):
        clips = self.player.clips
        self.player.destroy()
        self._spawn_player(clips)
        self.layout.opened.clear()
        self.layout.completed = False
        self.passage.arrival = 0.
        self._cast_cooldown = 0.0
        for enemy in self.enemies:
            enemy.destroy()
        self.enemies.clear()
        self.enemy_health.clear()
        run = getattr(self, 'service_run', None)
        if run is not None:
            run.region_enemy_hp.clear()
        self.enter_room(self.start_room)


class RegionScene(CharacterScene):
    def __init__(self, region, *, induction_jump=False, buffer_cell=False, hp=Character.MAX_HP, run=None):
        images = ImageStore(ASSETS)
        level = RegionLevel(images, region, induction_jump, buffer_cell, hp)
        LevelScene.__init__(self, level, images=images, view_height=720)
        self.level.mode.event_to_world = self.event_to_world
        self.opening = self._pixel_target = self._pixel_size = None
        self.pause_menu = None
        self.active_room = None
        self.camera_rig = CameraRig()
        self._entry_height = None
        self.map_open = False
        self.service_run = run or ServiceRun()
        self.level.service_run = self.service_run
        self.service_entry = 'power-output' if run is not None else None
        self.leaving = False
        self.power_hint = None
        self.power_canvas = Canvas(DEFAULT_SIZE)
        self.room_label = self.power_canvas.add(Label('', anchor=(0, 1), x=32, y=-50, size=24))
        self.exit_label = self.power_canvas.add(Label('', anchor=(0, 1), x=32, y=-84, size=19))

    def _set_title(self):
        area = b'Secondary Output Filter' if region_of(self.level.layout.room_id) == 'storage' else b'Heatsink and Exhaust'
        pico.SDL_SetWindowTitle(pico.window, b'Circuit Warden | PSU ' + area + b' | W: service latch | Esc: pause')

    def _restore_service_entry(self):
        self.level.enemy_health = dict(self.service_run.region_enemy_hp)
        # on_open이 만든 초기 방을 저장해 복원 체력을 덮지 않는다.
        for enemy in self.level.enemies:
            enemy.destroy()
        self.level.enemies.clear()
        self.level.enter_room('S01', self.service_entry)
        self.level.layout.opened.update(self.service_run.opened)
        self.level.layout.completed = self.service_run.completed
        self.level.layout.set_colliders()
        self.service_run.restore_player(self.character)
        self.level._cast_cooldown = self.service_run.cast_cooldown

    def handle_event(self, event):
        if not self.pause_menu.visible and event.type == pico.SDL_KEYDOWN and event.key == pico.SDLK_w:
            if not getattr(event, 'repeat', False):
                self._use_passage()
                self._follow_camera(0, self.character.x)
                self.character.view_bounds = self.transform.bounds
            return
        super().handle_event(event)

    def _use_passage(self, destination=None, *, interact=True):
        if self.leaving:
            return
        room = self.level.layout.room_id
        feet = self.character.y
        result = self.level.use_exit(destination, interact=interact)
        if self.level.layout.room_id != room:
            self._entry_height = self.camera_center[1] + self.character.y-feet
        if result == 'power-output':
            self.level.save_enemies()
            self.service_run.region_enemy_hp = dict(self.level.enemy_health)
            self.service_run.opened = set(self.level.layout.opened)
            self.service_run.completed = self.level.layout.completed
            self.service_run.leave(self.character)
            self.service_run.cast_cooldown = self.level._cast_cooldown
            self._remember_passage_camera()
            self.service_run.buffer = self.level.layout.buffer_cell
            # --area로 바로 시작한 경우에도 출력 단자에서 회송 통로를 쓸 수 있다.
            if not self.service_run.power:
                self.service_run.power.update(power_restored=True, boss_defeated=True, reached_output=True,
                                              induction=self.character.induction_jump,
                                              buffer_cell=self.level.layout.buffer_cell)
            self.leaving = True
            self.engine.change_scene(CharacterScene(power_supply=True, run=self.service_run, entry='S01'))

    def _check_service_crossing(self):
        arrival = self.level.arrival
        if arrival and (self.character.move_direction != arrival.side or arrival.depth(self.character.x) < -85):
            self.level.arrival = None
        for mouth in self.level.layout.mouths:
            if mouth != self.level.arrival and mouth.entered(self.character):
                self._use_passage(mouth.destination, interact=False)
                break

    def _follow_camera(self, dt, previous_x):
        if not self.transform.valid:
            return
        layout, player = self.level.layout, self.character
        focus_y = player.center[1]
        if layout.room_id != self.active_room:
            if self._entry_height is not None:
                # 서로 다른 로컬 좌표계에서도 도착 프레임의 발 높이를 보존한다.
                focus_y = self._entry_height
            self._entry_height = None
            self._set_title()
        self._track_camera(dt, previous_x, layout.room_id, (CameraZone(self.level.world_bounds),),
                           (mouth.view(player) for mouth in layout.mouths), focus_y)

    def _draw_hud(self):
        layout = self.level.layout
        self.room_label.text = f'{layout.room_id}  {layout.room.name}'
        dest = layout.nearby_exit(self.character)
        self.exit_label.text = layout.hint(dest) if dest else ''
        if self.character.hp == 0:
            self.exit_label.text = 'WARDEN DOWN  /  ESC: PAUSE MENU'
        self.renderer.draw_ui(self.power_canvas, self.power_canvas.transform(self.engine.viewport))
