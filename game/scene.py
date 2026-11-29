"""플레이 레벨 배치와 장면·창 조작."""

import argparse
import json
from ctypes import byref, c_float, c_int
from math import expm1, hypot
from pathlib import Path
from random import choice

import pico2d.pico2d as pico

from engine import Engine, HEIGHT
from engine.rendering.drawing import _sdl
from game_framework import Canvas, Collider, CollisionResponse, ImageStore, Label, Level, LevelScene
from game_framework.collision import CONTACT_EPSILON, TIME_EPSILON, blocking_contact, overlaps

from .character import DASH_KEYS, MOVE_KEYS, PUSHBACK_SECONDS, WARDEN_FX, Character, _load_clip, load_clips
from .effects import DashEffect, SpriteEffect
from .enemy import ENEMY_TYPES, Enemy, PowerAssembly, load_enemy_clips
from .charge import ACTIVATION_DISTANCE, CLICK_RADIUS, Charge, ChargeArt
from .mode import GameplayMode
from .power_supply_map import PowerSupplyMap
from .service_passage import PassageArt, ServiceRun, power_mouths, power_seams, standby_mouth
from .room_camera import EXIT_REVEAL, frame_exits
from .story_intro import PowerOpening
from .teleport_link import DURATION, LinkArt, TeleportLink
from .title import MENU_FONT, TitleScene
from .training_map import REJOIN_ENCOUNTER, WORLD_BOUNDS, TrainingMap


ASSETS = Path(__file__).resolve().parents[1] / 'assets'
COMBAT_ASSETS = ASSETS / 'combat'
POWER_SUPPLY_ASSETS = ASSETS / 'levels' / 'power-supply'
DEFAULT_SIZE = (1280, 720)
ALTERNATE_SIZE = (1024, 720)
WORLD_PIXEL_HEIGHT = 360
POWER_ENTRY_SHAKE_STEP = .025
POWER_ENTRY_SHAKE = ((2, 3), (0, -2), (1, 1), (0, -1))
POWER_ENTRY_KEYS = MOVE_KEYS | DASH_KEYS | {pico.SDLK_SPACE, pico.SDLK_j, pico.SDLK_e}
CAST_COOLDOWN = .8
ENVIRONMENT_RECHARGE = 2.5
TOP_EXIT_MARGIN = 24
CAMERA_FOLLOW_SECONDS = .22
SWORD_HIT_STOP = .045
ENVIRONMENT_SITES = (
    ((-328, -84), (-320, -64), (-312, -92)),
    ((-172, 64), (-160, 70), (-148, 82)),
    ((140, -133), (146, -131), (152, -130)),
    ((312, 80), (320, 90), (332, 92)),
    ((-12, 190), (0, 200), (12, 212)),
)


def load_combat_clips(images):
    path = COMBAT_ASSETS / 'animations.json'
    try:
        animations = json.loads(path.read_text(encoding='utf-8'))
        clips = {'charge_spent': _load_clip(images, animations['charge_spent'], COMBAT_ASSETS)}
        path = WARDEN_FX / 'animations.json'
        animations = json.loads(path.read_text(encoding='utf-8'))
        clips.update({name: _load_clip(images, animations[name], WARDEN_FX)
                      for name in ('hit_spark', 'hurt', 'dash', 'dash_front', 'dash_air',
                                   'dash_air_front', 'jump', 'land')})
        if any(clip.loop for clip in clips.values()):
            raise ValueError('전투 효과는 단발 클립이어야 합니다.')
        if abs(sum(clips['charge_spent'].durations) - DURATION) > 1e-9:
            raise ValueError('전하 소모 효과 길이는 연결 시간과 같아야 합니다.')
    except (KeyError, TypeError, ValueError, OverflowError) as error:
        raise ValueError(f'전투 효과 설정 오류: {path}: {error}') from error
    for clip in clips.values():
        texture = clip.frames[0].image._borrow().texture
        _sdl(pico.SDL_SetTextureScaleMode(texture, pico.SDL_ScaleModeNearest))
    return clips


class GameplayLevel(Level):
    def __init__(self, images, *, power_supply=False):
        super().__init__(GameplayMode())
        self.images = images
        self.player = None
        self.enemies = []
        self.boss = None
        self._sword_stop_remaining = 0.0
        self.charges = []
        self.charge_art = None
        self.skill_charge = None
        self._cast_cooldown = 0.0
        self.link_art = None
        self.combat_clips = {}
        self.power_supply = power_supply
        self.power_entry_effect = None
        self.world_bounds = WORLD_BOUNDS
        self.environment_sites = ENVIRONMENT_SITES
        self.standby_buffer_cell = False

    @property
    def charge_range(self):
        layout = getattr(self, 'layout', None)
        upgraded = layout.buffer_cell if layout is not None else self.standby_buffer_cell
        return 420 if upgraded else ACTIVATION_DISTANCE

    def on_open(self):
        if self.power_supply:
            self.layout = self.spawn(PowerSupplyMap(self.images))
            self.world_bounds = self.layout.bounds
            self.environment_sites = self.layout.charge_sites
        clips = load_clips(self.images)
        if self.power_supply:
            kinds = dict.fromkeys(kind for kind, _, _ in self.layout.enemy_spawns)
            self._enemy_clips = {kind: load_enemy_clips(self.images, kind) for kind in kinds}
        else:
            self.spawn(TrainingMap(self.images))
            self._enemy_clips = {'metal_dust': load_enemy_clips(self.images)}
        seams = power_seams(self.layout) if self.power_supply else ()
        shell = self.images.load('levels/layered/power/section-roof.png')._borrow()
        self.passage = self.spawn(PassageArt(self.service_mouths, self.images, material=lambda: shell, seams=seams))
        self._spawn_combatants(clips)

        self.charge_art = ChargeArt(self.images)
        self.link_art = LinkArt(self.images)
        self.combat_clips = load_combat_clips(self.images)
        self._reset_environment()
        if self.power_supply:
            data = json.loads((POWER_SUPPLY_ASSETS / 'power-entry.json').read_text(encoding='utf-8'))
            self.power_entry_clip = _load_clip(self.images, data, POWER_SUPPLY_ASSETS)
            self.power_entry_scale = data['scale']
            self.power_entry_impact = data['impactMs'] / 1000
            self.power_entry_reveal = sum(self.power_entry_clip.durations) - self.power_entry_impact
            if self.power_entry_clip.loop or not (0 < self.power_entry_impact and self.power_entry_reveal > 0):
                raise ValueError('등장 효과는 타격 시점이 있는 단발 클립이어야 합니다.')
            texture = self.power_entry_clip.frames[0].image._borrow().texture
            _sdl(pico.SDL_SetTextureScaleMode(texture, pico.SDL_ScaleModeNearest))
            self._start_power_entry()

    def _start_power_entry(self):
        self.player.spawn_opacity = 0.0
        self.power_entry_effect = self.spawn(SpriteEffect(
            self.power_entry_clip, self.layout.power_entry, 1, self.power_entry_scale, draw_order=1))

    def service_mouths(self):
        if not self.power_supply:
            return (standby_mouth(),)
        room = self.layout._visible_room()
        end, start = power_mouths(self.layout)
        return tuple(m for key, m in (('output-terminal', end), (self.layout.start_room, start)) if key == room)

    def finish_power_entry(self):
        self.power_entry_effect.destroy()
        self.power_entry_effect = None
        self.player.spawn_opacity = 1.0

    def _update_power_entry(self):
        animation = self.power_entry_effect.player
        if animation.finished:
            self.finish_power_entry()
            return
        elapsed = max(0.0, animation.elapsed - self.power_entry_impact)
        self.player.spawn_opacity = elapsed / self.power_entry_reveal

    @property
    def enemy(self):
        return self.enemies[0] if not self.power_supply and self.enemies else None

    def _spawn_combatants(self, clips):
        self.player = self.spawn(Character(clips, self._show_motion_fx))
        self.player.world_bounds = self.world_bounds
        if self.power_supply:
            self.player.x, self.player.y = self.layout.player_start
            for kind, position, x_limits in self.layout.enemy_spawns:
                room = self.layout.room_at((position[0], position[1] + 1))
                enemy = self.spawn(ENEMY_TYPES[kind](
                    self._enemy_clips[kind], position=position, x_limits=x_limits, room=room))
                self.enemies.append(enemy)
                if isinstance(enemy, PowerAssembly):
                    self.boss = enemy
        else:
            clips = self._enemy_clips['metal_dust']
            position, x_limits = REJOIN_ENCOUNTER
            self.enemies.extend((self.spawn(Enemy(clips)),
                                 self.spawn(Enemy(clips, position=position, x_limits=x_limits))))

    def _show_motion_fx(self, name, position, facing):
        if name == 'dash':
            for obj in self.objects:
                if isinstance(obj, DashEffect):
                    obj.destroy()
            key = 'dash_air' if self.player.dash_airborne else 'dash'
            self.spawn(DashEffect(self.combat_clips[key], self.combat_clips[key + '_front'],
                                  position, facing, self.player))
            return
        self.spawn(SpriteEffect(self.combat_clips[name], position, facing, 1))

    def _reset_environment(self):
        previous = tuple(charge.position for charge in self.charges)
        for charge in self.charges:
            charge.destroy()
        self.charges = [
            self.spawn(Charge(self.charge_art, choice([point for point in site if point != last])))
            for site, last in zip(self.environment_sites, previous or (None,) * len(self.environment_sites),
                                  strict=True)
        ]

    def _update_environment(self):
        for index, site in enumerate(self.environment_sites):
            charge = self.charges[index]
            if charge.spent_elapsed + TIME_EPSILON < ENVIRONMENT_RECHARGE:
                continue
            positions = [point for point in site if point != charge.position
                         and self.player.can_place_center(point) and self._clear_of_charges(point)]
            if positions:
                self.charges[index] = self.spawn(Charge(self.charge_art, choice(positions)))
                charge.destroy()

    def _clear_of_charges(self, position):
        return all(
            hypot(position[0] - charge.position[0], position[1] - charge.position[1]) >= CLICK_RADIUS
            for charge in self.charges if charge.level is self and not charge.spent)

    def cast_charge(self, position):
        if position is None or self.skill_charge is not None or self._cast_cooldown > TIME_EPSILON:
            return
        x, y = self.mode.activation_origin
        distance = hypot(position[0] - x, position[1] - y)
        if (CLICK_RADIUS <= distance <= self.charge_range
                and self.player.can_teleport(position) and self._clear_of_charges(position)):
            self.skill_charge = self.spawn(Charge(self.charge_art, position))
            self.charges.append(self.skill_charge)
            self._cast_cooldown = CAST_COOLDOWN

    def spend_charge(self, charge):
        charge.spend()
        if charge is self.skill_charge:
            self._remove_skill_charge()

    def _remove_skill_charge(self):
        if self.skill_charge is not None:
            charge, self.skill_charge = self.skill_charge, None
            self.charges.remove(charge)
            charge.destroy()

    def reset_combat(self):
        clips = self.player.clips
        view_bounds = self.player.view_bounds
        for obj in self.objects:
            if isinstance(obj, (SpriteEffect, TeleportLink)):
                obj.destroy()
        self.mode.pending_charge = self.mode.teleport_link = None
        self._remove_skill_charge()
        self._cast_cooldown = 0.0
        self.player.destroy()
        for enemy in self.enemies:
            enemy.destroy()
        self.enemies.clear()
        self._spawn_combatants(clips)
        self.player.view_bounds = view_bounds
        if self.power_supply:
            self.layout.reset()
            self._start_power_entry()
        self._reset_environment()
        self._sword_stop_remaining = 0.0

    def update(self, dt):
        if self._sword_stop_remaining:
            stopped = min(dt, self._sword_stop_remaining)
            self._sword_stop_remaining -= stopped
            dt -= stopped
            if not dt:
                return
        if self.player is None or self.player.level is not self or self.player.hp == 0:
            return
        self._cast_cooldown = max(0.0, self._cast_cooldown - dt)
        player_position = self.player.collision_position
        protected_until = max(self.player.invulnerability_remaining, self.player.teleport_guard_remaining)
        super().update(dt)
        if self.power_entry_effect is not None:
            self._update_power_entry()
        self._update_environment()
        downstrike_hits = []
        for enemy in self.enemies:
            if enemy.level is self:
                self._resolve_sword(enemy, downstrike_hits)
        strike = min(downstrike_hits, key=lambda hit: hit[0], default=None)
        self._resolve_enemy_contact(dt, player_position, protected_until, strike)
        if self.power_supply:
            if self.boss.hp == 0 and not self.layout.boss_defeated:
                self.layout.defeat_boss()
            busbar_direction = self.layout.damage_on_busbar(self.player)
            if busbar_direction is not None:
                self._show_player_hit(self.player.center, busbar_direction)
        for obj in self.objects:
            if isinstance(obj, DashEffect):
                obj.synchronize(dt)
        if self.player.hp == 0:
            for obj in self.objects:
                if isinstance(obj, SpriteEffect):
                    obj.destroy()

    def _resolve_sword(self, enemy, downstrike_hits):
        for sweep in self.player.attack_sweeps:
            if sweep.attack_id == enemy.last_hit_attack:
                continue
            vx, vy = sweep.velocity
            sword_x, sword_y = sweep.origin
            sword_start, sword_end = sweep.times
            for times, (x, y), (dx, dy), _ in enemy.motion:
                enemy_start, enemy_end = times
                start, end = max(sword_start, enemy_start), min(sword_end, enemy_end)
                if start > end:
                    continue
                duration = enemy_end - enemy_start
                enemy_vx, enemy_vy = dx / duration, dy / duration
                span = end - start
                x += enemy_vx * (start - enemy_start)
                y += enemy_vy * (start - enemy_start)
                relative_position = x - vx * (start - sword_start), y - vy * (start - sword_start)
                relative_motion = (enemy_vx - vx) * span, (enemy_vy - vy) * span
                contact = enemy.body.overlap_contact(
                    sweep.sword, relative_position, sweep.origin, (start, end), relative_motion,
                    sweep.active_window)
                if contact is None:
                    continue
                enemy_position = x + enemy_vx * (contact - start), y + enemy_vy * (contact - start)
                left, bottom, right, top = enemy.body.bounds_at(enemy_position)
                step = contact - sword_start
                sword_left, sword_bottom, sword_right, sword_top = sweep.sword.bounds_at(
                    (sword_x + vx * step, sword_y + vy * step))
                if sweep.sword is self.player.down_blade:
                    point_x = (max(left, sword_left) + min(right, sword_right)) / 2
                    point_y = min(top, sword_top)
                    if point_y < sword_top:
                        path = Collider((-1, point_y - sword_top, 1, 0), 'player', blocks={'terrain'})
                        if self.collision_overlaps(self.player, path, (point_x, sword_top),
                                                   response=CollisionResponse.BLOCK):
                            continue
                    downstrike_hits.append((contact, enemy, sweep.attack_id, (point_x, point_y), sword_top))
                    return
                facing = 1 if sweep.sword is self.player.swords[1] else -1
                point = (max(left, sword_left) if facing > 0 else min(right, sword_right),
                         (max(bottom, sword_bottom) + min(top, sword_top)) / 2)
                enemy.last_hit_attack = sweep.attack_id
                enemy.take_hit(facing)
                self.spawn(SpriteEffect(self.combat_clips['hit_spark'], point, facing, 1,
                                        draw_order=1))
                self._sword_stop_remaining = SWORD_HIT_STOP
                return

    def _resolve_enemy_contact(self, dt, player_position, protected_until, strike=None):
        if dt == 0:
            return
        x0, y0 = player_position
        # shortcut: 한 갱신의 워든 궤적은 선형 근사, 프레임 내 세부 궤적이 필요해지면 행동별 경로를 전달한다.
        vx, vy = (self.player.x - x0) / dt, (self.player.y - y0) / dt
        player_box = self.player.body.bounds_at(player_position)
        # 칼이 먼저 맞으면 반동 전 궤적은 그 시각에 끝난다.
        until = strike[0] if strike else float('inf')
        contacts = []
        for enemy in self.enemies:
            if enemy.level is not self:
                continue
            for hit, charge_id in self._enemy_impacts(enemy, player_position, player_box, (vx, vy)):
                if hit is not None and hit[0] < until:
                    contacts.append((hit, enemy, charge_id))
        # 같은 순간 몸통과 공격이 함께 닿으면 기존 피격 우선순위를 적용한다.
        contacts.sort(key=lambda entry: (entry[0][0], entry[2] is None))
        downstrike = strike is not None or self.player.state == 'downstrike'
        first = damage = None
        for hit, enemy, charge_id in contacts:
            if charge_id is None:
                if downstrike and hit[3] == 0:
                    first = hit, enemy
                    break
                if strike is None and first is None:
                    first = hit, enemy
            else:
                if charge_id == enemy.last_contact_charge:
                    continue
                enemy.last_contact_charge = charge_id
                if hit[0] + TIME_EPSILON < protected_until:
                    continue
                damage = damage or (hit, enemy)
                if downstrike:
                    break
        impact = damage or first
        if impact is not None:
            (contact, x, y, side, attack_point), enemy = impact
            self._push_player(enemy, x, y, side, dt - contact, damage is not None, attack_point)
        elif strike:
            _, struck, attack_id, point, feet_y = strike
            struck.last_hit_attack = attack_id
            struck.take_hit()
            self.player.rebound_from_downstrike(feet_y)
            self.spawn(SpriteEffect(self.combat_clips['hit_spark'], point, 1, 1, draw_order=1, angle=90))
            self._sword_stop_remaining = SWORD_HIT_STOP

    def _enemy_impacts(self, enemy, player_position, player_box, velocity):
        for motion in enemy.motion:
            charge_id = motion[3]
            impact = self._enemy_impact(enemy, enemy.body, motion, player_position, player_box, velocity)
            yield impact, None
            if charge_id is None:
                continue
            if enemy.attack_body is not enemy.body:
                impact = self._enemy_impact(enemy, enemy.attack_body, motion,
                                            player_position, player_box, velocity)
            yield impact, charge_id
        for collider, motion in enemy.extra_attacks:
            charge_id = motion[3]
            impact = self._enemy_impact(enemy, collider, motion, player_position, player_box,
                                        velocity, separate=True)
            yield impact, charge_id

    @staticmethod
    def _enemy_impact(enemy, collider, motion, player_position, player_box, velocity, *, separate=False):
        (start, end), (x, y), (dx, dy), _ = motion
        vx, vy = velocity
        span = end - start
        relative_position = x - vx * start, y - vy * start
        box = collider.bounds_at(relative_position)
        relative_motion = dx - vx * span, dy - vy * span
        fraction = 0 if overlaps(box, player_box) else blocking_contact(box, player_box, relative_motion)
        if fraction is None:
            return None
        contact = start + span * fraction
        player_x = player_position[0] + vx * contact
        player_y = player_position[1] + vy * contact
        enemy_x = x + dx * fraction
        left, bottom, right, top = collider.bounds_at((enemy_x, y + dy * fraction))
        side = -1 if player_x < enemy_x else 1 if player_x > enemy_x else enemy.facing
        if (collider is enemy.body and relative_motion[1] > 0 and abs(player_y - top) <= TIME_EPSILON
                and player_box[0] + vx * contact < right and left < player_box[2] + vx * contact):
            side = 0
        point = None
        if separate:
            px = player_box[2 if side < 0 else 0] + vx * contact
            py = (max(bottom, player_y) + min(top, player_box[3] + vy * contact)) / 2
            point = min(right, max(left, px)), py
        return contact, player_x, player_y, side, point

    def _push_player(self, enemy, contact_x, contact_y, side, elapsed, damaged, attack_point):
        player = self.player
        if not side:
            self._eject_from_enemy_top(enemy, contact_x, elapsed, damaged)
            return
        if damaged:
            player.x, player.y = contact_x, contact_y
            left, bottom, right, top = player.hurt_box
            impact_x = right if side < 0 else left
            impact_y = (max(bottom, enemy.y) + min(top, enemy.hurt_box[3])) / 2
            if player.take_hit(side, elapsed):
                self._show_player_hit(attack_point or (impact_x, impact_y), side)
            if attack_point is not None:
                return
        else:
            if side * (player.x - contact_x) < 0:
                player.x = contact_x
            player.begin_enemy_push(side, elapsed)

        _, bottom, _, top = player.hurt_box
        _, enemy_bottom, _, enemy_top = enemy.hurt_box
        if bottom >= enemy_top or enemy_bottom >= top:
            return
        player_left, _, player_right, _ = player.body.bounds
        enemy_left, _, enemy_right, _ = enemy.body.bounds
        gap = enemy_right - player_left if side > 0 else player_right - enemy_left
        target = enemy.x + side * gap
        if side * (player.x - target) < 0:
            player.move_enemy_push(target)
            if side * (player.x - target) < 0:
                enemy.x += enemy.horizontal_distance(player.x - side * gap - enemy.x)

    def _eject_from_enemy_top(self, enemy, contact_x, elapsed, damaged):
        player = self.player
        player.x, player.y = contact_x, enemy.hurt_box[3]
        preferred = 1 if contact_x > enemy.x else -1
        if enemy.state == 'charge' or contact_x == enemy.x:
            preferred = -enemy.facing
        options = []
        for side in (preferred, -preferred):
            gap = (enemy.body.bounds[2] - player.body.bounds[0] if side > 0
                   else player.body.bounds[2] - enemy.body.bounds[0])
            pursuit = 0.0
            if enemy.state == 'charge' and side == enemy.facing:
                pursuit = enemy.CHARGE_SPEED * enemy.state_remaining
            edge = enemy.x + side * (gap + pursuit)
            target = player.clamped_horizontal_target(edge + side * TOP_EXIT_MARGIN)
            options.append((side * (target - edge), target, side))
        clearance, target, side = options[0]
        if clearance + TIME_EPSILON < TOP_EXIT_MARGIN and options[1][0] > clearance + TIME_EPSILON:
            _, target, side = options[1]
        speed = max(0.0, side * (target - player.x)) / PUSHBACK_SECONDS
        if damaged:
            height = player.y
            if player.take_hit(side, elapsed, speed):
                self._show_player_hit((contact_x, height), side)
        else:
            player.bounce_from_enemy(side, speed, elapsed)

    def _show_player_hit(self, position, facing):
        self.spawn(SpriteEffect(self.combat_clips['hurt'], position, facing, 1.3,
                                draw_order=1))


class CharacterScene(LevelScene):
    def __init__(self, *, power_supply=False, story_intro=False, run=None, entry=None):
        images = ImageStore(ASSETS)
        super().__init__(GameplayLevel(images, power_supply=power_supply),
                         view_height=DEFAULT_SIZE[1] if power_supply else HEIGHT, images=images)
        self.power_canvas = Canvas(DEFAULT_SIZE)
        self.power_hint = self.power_canvas.add(Label('', anchor=(.5, 1), x=-102, y=-53,
                                                      size=26, font_path=MENU_FONT, visible=False))
        self.level.mode.event_to_world = self.event_to_world
        self.level.mode.cursor_to_world = self.cursor_to_world
        self.active_room = None
        self._pixel_target = None
        self._pixel_size = None
        self._story_intro = story_intro
        self.opening = None
        self.map_open = False
        self.service_run = run or ServiceRun()
        self.service_entry = entry
        self.leaving = False
        self.arrival_guard = None

    def _update_power_hint(self):
        hint = None
        if self.opening is None:
            if self.character.hp == 0:
                hint = 'WARDEN DOWN  /  R RESTART'
            elif not self.level.power_supply:
                if standby_mouth().nearby(self.character):
                    hint = 'FAN INTAKE  >'
            elif power_mouths(self.level.layout)[1].nearby(self.character):
                hint = '<  STANDBY POWER'
            elif self.level.layout.reached_output and power_mouths(self.level.layout)[0].nearby(self.character):
                hint = '<  SECONDARY OUTPUT FILTER'
            else:
                layout = self.level.layout
                hint = layout.interaction_hint(self.character) or layout.navigation_hint(self.character)
        if self.map_open:
            hint = self.level.layout.room_names[self.active_room] + '  /  GOLD PASSAGE  /  RED LOCKED  /  MINT DEVICE'
        self.power_hint.visible = hint is not None
        if hint is not None:
            self.power_hint.text = hint

    def draw(self):
        if not self.engine.output_valid:
            return super().draw()
        if self.power_hint is not None:
            self._update_power_hint()
        width, height = self.engine.viewport[2:]
        grid_height = WORLD_PIXEL_HEIGHT
        grid_width = max(1, round(width * grid_height / height))
        if self._pixel_size != (grid_width, grid_height):
            target = pico.SDL_CreateTexture(pico.renderer, pico.SDL_PIXELFORMAT_RGBA8888,
                                            pico.SDL_TEXTUREACCESS_TARGET, grid_width, grid_height)
            if not target:
                raise RuntimeError(f'픽셀 격자 텍스처 생성 실패: {pico.SDL_GetError()!r}')
            try:
                _sdl(pico.SDL_SetTextureScaleMode(target, pico.SDL_ScaleModeNearest))
            except BaseException:
                pico.SDL_DestroyTexture(target)
                raise
            if self._pixel_target:
                pico.SDL_DestroyTexture(self._pixel_target)
            self._pixel_target = target
            self._pixel_size = grid_width, grid_height

        camera_center, view_height = self.camera_center, self.view_height
        previous_target = pico.SDL_GetRenderTarget(pico.renderer)
        scale_x, scale_y = c_float(), c_float()
        pico.SDL_RenderGetScale(pico.renderer, byref(scale_x), byref(scale_y))
        _sdl(pico.SDL_SetRenderTarget(pico.renderer, self._pixel_target))
        try:
            # 월드·입력 좌표를 유지한 채 같은 픽셀 격자에 합성한다.
            _sdl(pico.SDL_RenderSetScale(pico.renderer, grid_width / width, grid_height / height))
            _sdl(pico.SDL_RenderClear(pico.renderer))
            if self.opening is not None:
                self.camera_center, self.view_height = self.opening.camera(
                    camera_center, view_height, width / height)
            entry = self.level.power_entry_effect
            if entry is not None:
                since_impact = entry.player.elapsed - self.level.power_entry_impact
                if 0 <= since_impact < POWER_ENTRY_SHAKE_STEP * len(POWER_ENTRY_SHAKE):
                    dx, dy = POWER_ENTRY_SHAKE[int(since_impact / POWER_ENTRY_SHAKE_STEP)]
                    pixel = self.view_height / grid_height
                    cx, cy = self.camera_center
                    self.camera_center = cx + dx * pixel, cy + dy * pixel
            super().draw()
            if self.opening is not None:
                self.opening.draw(self.transform)
            if self.map_open:
                self.level.layout.draw_map(self.transform, self.active_room, self.character)
        finally:
            self.camera_center, self.view_height = camera_center, view_height
            _sdl(pico.SDL_SetRenderTarget(pico.renderer, previous_target))
            _sdl(pico.SDL_RenderSetScale(pico.renderer, scale_x.value, scale_y.value))
        _sdl(pico.SDL_RenderCopy(pico.renderer, self._pixel_target, None, None))
        if self.opening is not None:
            canvas = self.opening.canvas
            self.renderer.draw_ui(canvas, canvas.transform(self.engine.viewport))
        elif self.power_hint is not None and self.power_hint.visible:
            canvas = self.power_canvas
            self.renderer.draw_ui(canvas, canvas.transform(self.engine.viewport))

    def exit(self):
        try:
            if self._pixel_target:
                pico.SDL_DestroyTexture(self._pixel_target)
                self._pixel_target = self._pixel_size = None
            if self.opening is not None:
                opening, self.opening = self.opening, None
                opening.close()
            if self.power_canvas is not None:
                self.power_canvas.close()
                self.power_canvas = None
        finally:
            super().exit()

    def cursor_to_world(self):
        if not pico.SDL_GetWindowFlags(pico.window) & pico.SDL_WINDOW_MOUSE_FOCUS:
            return None
        x, y = c_int(), c_int()
        pico.SDL_GetMouseState(byref(x), byref(y))
        point = self.engine.window_to_output(x.value, y.value)
        return None if point is None else self.transform.inverse(*point)

    @property
    def character(self):
        return self.level.player

    def enter(self, engine):
        super().enter(engine)
        if self.service_entry:
            self._restore_service_entry()
        if self.level.power_supply:
            self.camera_center = (self.character.x, self.level.layout.start_camera_y)
            self._follow_camera(0, self.character.x)
            if self._story_intro:
                self.opening = PowerOpening(self.level, DEFAULT_SIZE)
        elif self.service_entry:
            self._follow_camera(0, self.character.x)
        self.character.view_bounds = self.transform.bounds
        self._set_title()
        self._restore_passage_camera()

    def _remember_passage_camera(self):
        transform = self.transform
        if not transform.valid:
            self.service_run.screen_feet_y = None
            return
        _, y = transform.point(self.character.x, self.character.y)
        _, top, _, height = transform.viewport
        self.service_run.screen_feet_y = (y-top)/height

    def _restore_passage_camera(self):
        fraction = self.service_run.screen_feet_y
        if self.service_entry and fraction is not None:
            self.camera_center = (self.camera_center[0],
                                  self.character.y+(fraction-.5)*self.view_height)
            self.character.view_bounds = self.transform.bounds

    def _restore_service_entry(self):
        if self.level.power_supply:
            layout = self.level.layout
            for key, value in self.service_run.power.items():
                setattr(layout, key, value)
            layout.visited.update(self.service_run.visited)
            layout._place_devices()
            for enemy, hp in zip(self.level.enemies, self.service_run.enemy_hp):
                enemy.hp = hp
                if hp == 0:
                    enemy.destroy()
            if layout.boss_defeated and self.level.boss.hp:
                self.level.boss.hp = 0
                self.level.boss.destroy()
            self.level.finish_power_entry()
            mouth = next(m for m in power_mouths(layout) if m.destination == self.service_entry)
        else:
            mouth = standby_mouth()
            self.level.standby_buffer_cell = self.service_run.buffer
        mouth.land(self.character)
        self.level.passage.arrival = 1.
        self.arrival_guard = mouth
        self.service_run.restore_player(self.character)
        self.camera_center = self.character.center if self.level.power_supply else (self.character.x, 0)

    def _set_title(self):
        name = b'Circuit Warden'
        if self.level.power_supply:
            name += b' | Power Supply'
            if self.level.layout.reached_output:
                name += b' | Output reached'
        if self.level.power_supply:
            name += b' | W: interact | Tab: map'
        else:
            name += b' | Standby Power'
        pico.SDL_SetWindowTitle(pico.window, name + b' | A/D | Space: jump | J: attack | Air S+J: downstrike | E: create charge | Shift: dash | LMB: charge / attack | RMB: nearest charge | R: restart | F6 / F11 | Esc')

    def handle_event(self, event):
        if event.type == pico.SDL_KEYDOWN:
            if event.key == pico.SDLK_F6:
                size = ALTERNATE_SIZE if self.engine.window_size == DEFAULT_SIZE else DEFAULT_SIZE
                self.engine.set_display(fullscreen=False, window_size=size)
            elif event.key == pico.SDLK_F11:
                self.engine.set_display(fullscreen=not self.engine.fullscreen)
        if self.opening is not None:
            if event.type in (pico.SDL_RENDER_DEVICE_RESET, pico.SDL_RENDER_TARGETS_RESET):
                super().handle_event(event)
            viewport = self.engine.viewport if self.engine.output_valid else (0, 0, 0, 0)
            self.opening.input.handle_event(event, self.opening.canvas.transform(viewport),
                                            self.engine.event_to_output(event))
            if self.opening.skipped:
                self._finish_opening()
            return
        if self.level.power_supply:
            if event.type in (pico.SDL_KEYDOWN, pico.SDL_KEYUP) and event.key == pico.SDLK_TAB:
                self.map_open = event.type == pico.SDL_KEYDOWN
                return
            if event.type == pico.SDL_WINDOWEVENT and event.event in (pico.SDL_WINDOWEVENT_FOCUS_LOST,
                                                                       pico.SDL_WINDOWEVENT_MINIMIZED):
                self.map_open = False
        previous_player = self.character
        previous_player.view_bounds = self.transform.bounds
        if self.level.power_entry_effect is not None and (
                event.type == pico.SDL_KEYDOWN and event.key in POWER_ENTRY_KEYS
                or event.type == pico.SDL_MOUSEBUTTONDOWN
                and event.button in (pico.SDL_BUTTON_LEFT, pico.SDL_BUTTON_RIGHT)):
            self.level.finish_power_entry()
        super().handle_event(event)
        if self.character is not previous_player:
            self.service_entry = None
            if self.level.power_supply:
                self.service_run = ServiceRun()
            elif self.service_run.induction:
                self.character.induction_jump = True
            self.arrival_guard = None
            self.leaving = False
            self.map_open = False
            self.active_room = None
            y = self.level.layout.start_camera_y if self.level.power_supply else 0
            self.camera_center = (self.character.x, y)
            self._set_title()
        self._follow_camera(0, self.character.x)
        self.character.view_bounds = self.transform.bounds

    def handle_escape(self):
        if self.opening is None:
            return False
        self._finish_opening()
        return True

    def _finish_opening(self):
        opening, self.opening = self.opening, None
        opening.close()
        self.character.view_bounds = self.transform.bounds

    def update(self, dt):
        if self.opening is not None:
            self._follow_camera(0, self.character.x)
            if self.engine.output_valid and self.opening.update(dt):
                self._finish_opening()
            return
        self.character.view_bounds = self.transform.bounds
        previous_x = self.character.x
        super().update(dt)
        self.level.mode.after_update()
        if self.level.power_supply and self.level.layout.check_output(self.character):
            self._set_title()
        self._check_service_crossing()
        if not self.leaving:
            self._follow_camera(dt, previous_x)
        self.character.view_bounds = self.transform.bounds

    def _check_service_crossing(self):
        if not self.map_open and self.level.mode.teleport_link is None:
            guard = self.arrival_guard
            if guard and (self.character.move_direction != guard.side or guard.depth(self.character.x) < -85):
                self.arrival_guard = None
            for mouth in self.level.service_mouths():
                if mouth != self.arrival_guard and mouth.entered(self.character):
                    self._service_transfer(mouth.destination)
                    break

    def _service_transfer(self, destination):
        if self.leaving or not self.character.hp or self.level.mode.teleport_link is not None:
            return
        run = self.service_run
        if self.level.power_supply:
            layout = self.level.layout
            if destination == 'S01' and not layout.reached_output:
                return
            run.power = {key: getattr(layout, key) for key in (
                'power_restored', 'hatch_released', 'boss_defeated', 'reached_output', 'induction', 'buffer_cell')}
            run.visited = set(layout.visited)
            run.enemy_hp = tuple(enemy.hp for enemy in self.level.enemies)
            run.buffer = layout.buffer_cell
        run.leave(self.character)
        self._remember_passage_camera()
        if destination == 'S01':
            from .region_scene import RegionScene
            scene = RegionScene('storage', hp=run.hp, induction_jump=run.induction, buffer_cell=run.buffer, run=run)
        elif destination == 'standby':
            scene = CharacterScene(run=run, entry='power-intake')
        else:
            scene = CharacterScene(power_supply=True, run=run, entry='standby')
        self.leaving = True
        self.engine.change_scene(scene)

    def _follow_camera(self, dt, previous_x):
        transform = self.transform
        if not transform.valid:
            return
        player = self.character
        left, bottom, right, top = self.level.world_bounds
        cut = False
        initial = self.active_room is None
        old_camera = self.camera_center
        crossed = None
        if self.level.power_supply:
            layout = self.level.layout
            room = layout._visible_room()
            left, bottom, right, top = layout.rooms[room]
            cut = room != self.active_room
            if cut and not initial:
                crossed = next((gate for gate in layout.exit_views[self.active_room]
                                if gate.destination == room
                                and gate.low <= player.center[1-gate.axis] <= gate.high
                                and 0 < (player.center[gate.axis]-gate.edge)*gate.side <= EXIT_REVEAL), None)
                if crossed:
                    back = next(gate for gate in layout.exit_views[room] if gate.destination == self.active_room)
                    shift = back.edge-crossed.edge
                    if crossed.axis == 0:
                        player.x += shift
                    else:
                        player.y += shift
            self.active_room = room
            layout.visited.add(room)
        width, height = transform.viewport[2:]
        view_half_width = self.view_height * width / height / 2
        half_width = min(view_half_width, (right - left) / 2)
        low, high = left + half_width, right - half_width
        camera_x = (self.camera_center[0] if self.level.power_supply
                    else min(max(self.camera_center[0], low), high))
        target_x = min(max(player.x, low), high)
        if not cut and target_x != camera_x and abs(player.x - previous_x) <= CONTACT_EPSILON:
            direction = player.move_direction or (1 if target_x > camera_x else -1)
            contact = self.level.blocking_contact(player, player.body, (direction, 0))
            if contact is not None and contact <= CONTACT_EPSILON:
                target_x = camera_x
        follow = -expm1(-dt / CAMERA_FOLLOW_SECONDS)
        camera_x = target_x if cut else camera_x + (target_x - camera_x) * follow
        camera_y = self.camera_center[1]
        if self.level.power_supply:
            half_height = min(self.view_height / 2, (top - bottom) / 2)
            low, high = bottom + half_height, top - half_height
            target_y = player.center[1]
            if room == layout.start_room:
                intake_y = layout.player_start[1]
                target_y = max(layout.start_camera_y, player.y) + min(0, player.y - intake_y)
            target_y = min(max(target_y, low), high)
            camera_y = target_y if cut else camera_y + (target_y - camera_y) * follow
            if crossed:
                if crossed.axis == 0:
                    camera_y = old_camera[1]
                else:
                    camera_x = old_camera[0]
            # 방의 기존 구도를 유지하다가 통로 끝이나 빠른 낙하에서만 배우의 윤곽을 따라간다.
            body_left, feet, body_right, head = player.hurt_box
            margin = 24
            camera_x = min(max(camera_x, body_right+margin-view_half_width), body_left-margin+view_half_width)
            camera_y = min(max(camera_y, head+margin-self.view_height/2), feet-margin+self.view_height/2)
        else:
            camera_y += (0-camera_y)*follow
        exits = list(self.level.layout.exit_views[self.active_room]) if self.level.power_supply else []
        exits.extend(mouth.view(player) for mouth in self.level.service_mouths())
        self.camera_center = frame_exits((camera_x, camera_y), old_camera, player.center,
                                        (view_half_width, self.view_height/2), exits, follow,
                                        snap=cut or initial or bool(self.service_entry and dt == 0))


def main():
    parser = argparse.ArgumentParser(description='Circuit Warden')
    entry = parser.add_mutually_exclusive_group()
    entry.add_argument('--training', action='store_true', help='PSU 대기전원부에서 시작')
    entry.add_argument('--area', choices=('storage', 'cooling'), help='지정한 탐색 구역에서 시작')
    args = parser.parse_args()
    print('게임플레이: A/D 이동 / Space 점프 / J 공격 / 공중 S+J 아래 베기 / E 커서 위치에 전하 생성 / Shift 대시 / 좌클릭: 활성 전하 순간이동·그 외 공격 / 우클릭: 가장 가까운 활성 전하 / W 장치 조작 / Tab 탐색 지도 / R 전투 재시작 / F6 창 크기 / F11 전체화면 / Escape 종료', flush=True)
    if args.area:
        from .region_scene import RegionScene
        Engine(*DEFAULT_SIZE).run(RegionScene(args.area))
        return
    scene = CharacterScene() if args.training else TitleScene(
        lambda: CharacterScene(power_supply=True, story_intro=True),
        sizes=(DEFAULT_SIZE, ALTERNATE_SIZE),
        art_path=ASSETS / 'levels/layered/power/far.png')
    Engine(*DEFAULT_SIZE).run(scene)
