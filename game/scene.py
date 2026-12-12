"""플레이 레벨 배치와 장면·창 조작."""

import argparse
import json
from ctypes import byref, c_float
from functools import cache
from itertools import combinations
from math import dist, hypot
from pathlib import Path
from random import choice

import pico2d.pico2d as pico

from engine import Engine, HEIGHT
from engine.rendering.drawing import _sdl, draw_image, draw_rect as draw_screen_rect
from game_framework import Canvas, Collider, CollisionResponse, ImageStore, Label, Level, LevelScene, SpriteClip
from game_framework.collision import CONTACT_EPSILON, TIME_EPSILON, blocking_contact, overlaps

from .audio import BOSS_CUES, audio
from .character import DASH_SECONDS, DASH_KEYS, MOVE_KEYS, WARDEN_FX, Character, _load_clip, load_clips
from .effects import DashEffect, SpriteEffect, TransientEffect
from .impact_effects import ImpactBurst, FallenEnemy, AssemblyCollapse
from .combat_feedback import ImpactClock, ImpactShake, KILL_FREEZE, HURT_FREEZE, BOSS_DEATH_FREEZE
from .encounters import room_encounters
from .enemy import ENEMY_TYPES, Enemy, PowerAssembly, load_enemy_clips
from .charge import ACTIVATION_DISTANCE, CLICK_RADIUS, MAX_CAST_CHARGES, SIZE as CHARGE_SIZE, Charge, ChargeArt
from .mode import GameplayMode
from .gameplay_hud import HudEffects, draw_gameplay_hud
from .level_pits import LevelPits
from .pause_menu import PauseMenu
from .player_death import PlayerDeath, DEATH_SECONDS, RESPAWN_FADE_SECONDS
from .power_supply_map import PowerSupplyMap
from .service_passage import PassageArt, ServiceRun, power_mouths, power_seams, standby_mouth
from .room_camera import CameraRig, CameraZone, clamp_camera
from .story_intro import PowerOpening
from .teleport_link import DURATION, LinkArt, TeleportLink
from .title import MENU_FONT, TitleScene
from .training_map import WORLD_BOUNDS, TrainingMap


ASSETS = Path(__file__).resolve().parents[1] / 'assets'
COMBAT_ASSETS = ASSETS / 'combat'
POWER_SUPPLY_ASSETS = ASSETS / 'levels' / 'power-supply'
DEFAULT_SIZE = (1280, 720)
ALTERNATE_SIZE = (1024, 720)
WORLD_PIXEL_HEIGHT = 360
POWER_ENTRY_SHAKE_STEP = .025
POWER_ENTRY_SHAKE = ((2, 3), (0, -2), (1, 1), (0, -1))
POWER_ENTRY_KEYS = MOVE_KEYS | DASH_KEYS | {pico.SDLK_SPACE, pico.SDLK_j, pico.SDLK_r}
CAST_LIMIT = 3
CAST_LIFETIME = 6.0
CAST_COOLDOWN = 8.0
CAST_SPACING = 2 * CLICK_RADIUS
CAST_GRID_STEP = 24
CAST_CLEARANCE = Collider((-CHARGE_SIZE / 2, -CHARGE_SIZE / 2, CHARGE_SIZE / 2, CHARGE_SIZE / 2),
                          'player', blocks={'terrain'}, overlaps={'enemy'})
ENVIRONMENT_RECHARGE = 2.5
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
        for name in ('dash', 'dash_front', 'dash_air', 'dash_air_front'):
            clip = clips[name]
            # 원본 FX의 첫 12프레임이 200ms 이동이며 이후는 제자리 잔광이다.
            durations = tuple(dt * DASH_SECONDS / .2 for dt in clip.durations[:12]) + clip.durations[12:]
            clips[name] = SpriteClip(clip.frames, durations, loop=clip.loop)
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
    music = 'power'

    def __init__(self, images, *, power_supply=False):
        super().__init__(GameplayMode())
        self.images = images
        self.player = None
        self.enemies = []
        self.boss = None
        self.impact_clock = ImpactClock()
        self.impact_shake = ImpactShake()
        self.charges = []
        self.residual_charge = None
        self.charge_art = None
        self.skill_charges = []
        self.cast_charges = MAX_CAST_CHARGES
        self._cast_lifetimes = {}
        self._cast_cooldown = 0.0
        self.hud_effects = HudEffects()
        self.hud_recharge_duration = CAST_COOLDOWN
        self.link_art = None
        self.combat_clips = {}
        self.power_supply = power_supply
        self.power_entry_effect = None
        self.world_bounds = WORLD_BOUNDS
        self.environment_sites = ENVIRONMENT_SITES
        self.standby_buffer_cell = False
        self.pits = None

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
            kinds = {entry['kind'] for entry in room_encounters('training')}
            self._enemy_clips = {kind: load_enemy_clips(self.images, kind) for kind in kinds}
        seams = power_seams(self.layout) if self.power_supply else ()
        shell = self.images.load('levels/layered/power/section-roof.png')._borrow()
        self.passage = self.spawn(PassageArt(self.service_mouths, self.images, material=lambda: shell, seams=seams))
        self._spawn_combatants(clips)
        self.pits = self.spawn(LevelPits('power' if self.power_supply else 'standby',
                              self.layout._visible_room if self.power_supply else lambda: 'standby'))
        self.pits.observe(self.player)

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
            for entry in room_encounters('training'):
                self.enemies.append(self.spawn(ENEMY_TYPES[entry['kind']](
                    self._enemy_clips[entry['kind']], position=tuple(entry['position']),
                    x_limits=tuple(entry['x_limits']))))

    def _show_motion_fx(self, name, position, facing):
        audio.cue(name)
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
        self._clear_residual_charge()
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
        if self.power_supply:
            if self.layout.contact_phase == 'recovery' and self.layout._visible_room() == 'sump':
                if self.residual_charge is None:
                    self.residual_charge = self.spawn(Charge(self.charge_art, self.layout.residual_position))
                    self.charges.append(self.residual_charge)
            else:
                self._clear_residual_charge()

    def _clear_residual_charge(self):
        charge = self.residual_charge
        if charge is not None:
            if self.mode.pending_charge is charge:
                self.mode.pending_charge = None
            self.charges.remove(charge)
            charge.destroy()
            self.residual_charge = None

    def _clear_of_charges(self, position):
        return all(
            dist(position, charge.position) >= (CAST_SPACING if charge in self.skill_charges else CLICK_RADIUS)
            for charge in self.charges if charge.level is self and not charge.spent)

    def _cast_positions(self):
        origin = self.mode.activation_origin
        x, y = origin
        radius = self.charge_range
        extent = int(radius // CAST_GRID_STEP) * CAST_GRID_STEP
        offsets = range(-extent, extent + 1, CAST_GRID_STEP)
        layout = getattr(self, 'layout', None)
        room = layout._visible_room() if layout is not None else None
        occupied = [charge.position for charge in self.charges
                    if charge.level is self and not charge.spent]
        candidates = []
        for dx in offsets:
            for dy in offsets:
                position = x + dx, y + dy
                if (CLICK_RADIUS <= hypot(dx, dy) <= radius
                        and (layout is None or layout.room_at(position) == room)
                        and all(dist(position, point) >= CAST_SPACING for point in occupied)):
                    candidates.append(position)

        can_place = cache(self._can_place_skill_charge)
        target = x + self.player.facing * radius * .45, y + radius * .4

        def height_band(point):
            return 0 if point[1] >= y + 72 else 1 if point[1] >= y else 2

        first = next(filter(can_place, sorted(candidates, key=lambda point: (
            height_band(point), (point[0] - x) * self.player.facing <= 0, dist(point, target)))), None)
        if first is None:
            return ()
        positions = [first]
        while len(positions) < CAST_LIMIT:
            ranked = sorted(((min(dist(point, prior) for prior in positions), point) for point in candidates),
                            key=lambda item: (height_band(item[1]), -item[0], dist(item[1], target)))
            best = next((point for clearance, point in ranked if clearance >= CAST_SPACING and can_place(point)),
                        None)
            if best is not None:
                positions.append(best)
                continue
            break
        if len(positions) < CAST_LIMIT:
            # 우선 후보가 다른 자리를 가로막아도 배치 가능한 세 점을 놓치지 않는다.
            valid = list(filter(can_place, sorted(candidates, key=lambda point: (
                height_band(point), (point[0] - x) * self.player.facing <= 0, dist(point, target)))))
            for a, b in combinations(valid, 2):
                if dist(a, b) < CAST_SPACING:
                    continue
                third = next((point for point in valid
                              if dist(point, a) >= CAST_SPACING and dist(point, b) >= CAST_SPACING), None)
                if third is not None:
                    return [a, b, third]
                if len(positions) < 2:
                    positions = [a, b]
        return positions

    def _can_place_skill_charge(self, position):
        return (self.player.can_teleport(position)
                and self.player.can_place_center((position[0], position[1] - CAST_GRID_STEP))
                and not self.collision_overlaps(self.player, CAST_CLEARANCE, position,
                                                response=CollisionResponse.BLOCK)
                and not self.collision_overlaps(self.player, CAST_CLEARANCE, position))

    def cast_charge(self):
        if not self.player.hp or self.player.view_bounds is None or not self.cast_charges:
            return
        positions = self._cast_positions()
        if not positions:
            return
        for position in positions:
            charge = self.spawn(Charge(self.charge_art, position))
            self.skill_charges.append(charge)
            self.charges.append(charge)
            self._cast_lifetimes[charge] = CAST_LIFETIME
        if self.cast_charges == MAX_CAST_CHARGES:
            self._cast_cooldown = CAST_COOLDOWN
        self.cast_charges -= 1
        audio.cue('charge')

    def spend_charge(self, charge):
        charge.spend()
        audio.cue('warp')
        if charge in self.skill_charges:
            self._remove_skill_charge(charge)

    def _remove_skill_charge(self, charge):
        self.skill_charges.remove(charge)
        self.charges.remove(charge)
        del self._cast_lifetimes[charge]
        if self.mode.pending_charge is charge:
            self.mode.pending_charge = None
        charge.destroy()

    def _clear_skill_charges(self):
        for charge in tuple(self.skill_charges):
            self._remove_skill_charge(charge)

    def _discard_outdated_skill_charges(self):
        if self.skill_charges and (not self.player.hp or (
                self.power_supply and self.layout.room_at(self.skill_charges[0].position)
                != self.layout._visible_room())):
            self._clear_skill_charges()

    def reset_combat(self):
        self.hud_effects = HudEffects()
        clips = self.player.clips
        view_bounds = self.player.view_bounds
        for obj in self.objects:
            if isinstance(obj, (TransientEffect, TeleportLink)):
                obj.destroy()
        self.mode.pending_charge = self.mode.teleport_link = None
        self._clear_skill_charges()
        self.cast_charges = MAX_CAST_CHARGES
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
        self.impact_clock.clear()
        self.impact_shake.clear()
        self.pits.reset()
        self.pits.observe(self.player)

    def update(self, dt):
        hud_dt = dt
        link = self.mode.teleport_link
        if isinstance(link, TeleportLink) and link.level is self:
            link.begin_frame()
        if self.player is not None:
            self.player.downstrike_impact = False
        if dt == 0:
            self._update_step(0)
        # 긴 프레임에서도 접촉 반응을 프레임 끝까지 지연시키지 않는다.
        while dt > 1e-10:
            step = min(dt, .01)
            clock = self.impact_clock
            if clock.profile is not None:
                remaining = sum(clock.profile[:3]) - clock.elapsed
                if remaining < 1e-9:
                    clock.clear()
                    continue
                step = min(step, remaining)
            self._update_step(step)
            dt -= step
        self._discard_outdated_skill_charges()
        if self.player is not None:
            self.hud_effects.advance(hud_dt, self.player.hp, self.cast_charges)

    def _update_step(self, dt):
        if self.player is None or self.player.level is not self:
            return
        real_dt = dt
        self.player.impact_frozen = self.impact_clock.profile == HURT_FREEZE
        dt = self.impact_clock.advance(dt)
        self.impact_shake.advance(real_dt, dt)
        if real_dt > 0 and not dt:
            return
        if self.player.hp == 0:
            for obj in self.objects:
                if isinstance(obj, TransientEffect):
                    obj.update(dt)
            return
        if self.cast_charges < MAX_CAST_CHARGES:
            self._cast_cooldown -= dt
            if self._cast_cooldown <= TIME_EPSILON:
                self.cast_charges += 1
                self._cast_cooldown = (self._cast_cooldown + CAST_COOLDOWN
                                       if self.cast_charges < MAX_CAST_CHARGES else 0.0)
        for charge in tuple(self.skill_charges):
            self._cast_lifetimes[charge] -= dt
            if self._cast_lifetimes[charge] <= TIME_EPSILON:
                self._remove_skill_charge(charge)
        player_position = self.player.collision_position
        if self.pits is not None:
            self.pits.observe(self.player)
        protected_until = max(self.player.invulnerability_remaining, self.player.teleport_guard_remaining)
        super().update(dt)
        if self.boss is not None:
            for state, _, _ in self.boss.fx_events:
                if state in BOSS_CUES:
                    audio.cue(BOSS_CUES[state])
                if state in ('intro', 'overload', 'slam', 'surge'):
                    self.impact_shake.trigger(boss_event=state)
            self.boss.fx_events.clear()
        if self.pits is not None and self.pits.resolve(self.player):
            # 복귀 변위를 검격·적 접촉 sweep의 이동 경로로 취급하지 않는다.
            return
        if self.power_entry_effect is not None:
            self._update_power_entry()
        self._update_environment()
        if not self.player.hp:
            return
        damage_candidates = []
        if dt:
            velocity = ((self.player.x - player_position[0]) / dt,
                        (self.player.y - player_position[1]) / dt)
            box = self.player.body.bounds_at(player_position)
            for enemy in self.enemies:
                if enemy.level is not self:
                    continue
                for hit, charge_id in self._enemy_impacts(enemy, player_position, box, velocity, protected_until):
                    if (hit is not None
                            and (charge_id is None or charge_id != enemy.last_contact_charge)
                            and hit[0] + TIME_EPSILON >= protected_until):
                        damage_candidates.append((hit[0], enemy))
        downstrike_hits = []
        sword_hits = []
        interrupted = {}
        for enemy in self.enemies:
            if enemy.level is self:
                hit = self._resolve_sword(enemy, downstrike_hits)
                if hit is not None:
                    sword_hits.append(hit)
        for contact, enemy, attack_id, point, facing in sorted(sword_hits, key=lambda hit: hit[0]):
            first_damage = min((time for time, source in damage_candidates
                                if source.level is self
                                and time <= interrupted.get(source, float('inf')) + TIME_EPSILON),
                               default=float('inf'))
            if contact > first_damage + TIME_EPSILON:
                continue
            enemy.last_hit_attack = attack_id
            enemy.take_hit(facing)
            self.player.recoil_from_attack(facing, attack_id)
            self._show_sword_hit(enemy, point, (facing, 0))
            if enemy._recoil_remaining > 0:
                interrupted[enemy] = contact
        strike = min(downstrike_hits, key=lambda hit: hit[0], default=None)
        self._resolve_enemy_contact(dt, player_position, protected_until, strike, interrupted)
        if self.pits is not None and self.pits.resolve(self.player):
            return
        if self.power_supply:
            if self.boss.hp == 0 and not self.layout.boss_defeated:
                self.layout.defeat_boss()
            direction = self.layout.damage_on_contacts(self.player)
            if direction is not None:
                self._show_player_hit(self.player.center, direction)
        for obj in self.objects:
            if isinstance(obj, DashEffect):
                obj.synchronize(dt)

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
                return contact, enemy, sweep.attack_id, point, facing

    def _resolve_enemy_contact(self, dt, player_position, protected_until, strike=None, interrupted=None):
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
            for hit, charge_id in self._enemy_impacts(enemy, player_position, player_box, (vx, vy), protected_until):
                if (hit is not None and interrupted and enemy in interrupted
                        and hit[0] > interrupted[enemy] + TIME_EPSILON):
                    continue
                if hit is not None and hit[0] < until:
                    contacts.append((hit, enemy, charge_id))
        # 같은 순간 몸통과 공격이 함께 닿으면 기존 피격 우선순위를 적용한다.
        contacts.sort(key=lambda entry: (entry[0][0], entry[2] is None))
        damage = None
        for hit, enemy, charge_id in contacts:
            if charge_id is not None:
                if charge_id == enemy.last_contact_charge:
                    continue
                enemy.last_contact_charge = charge_id
            if hit[0] + TIME_EPSILON < protected_until:
                continue
            damage = hit, enemy
            break
        if damage is not None:
            (contact, x, y, side, point), enemy = damage
            self.player.x, self.player.y = x, y
            if self.player.take_hit(side):
                self._show_player_hit(point, side)
        elif strike:
            _, struck, attack_id, point, feet_y = strike
            struck.last_hit_attack = attack_id
            struck.take_hit((0, -1))
            self.player.rebound_from_downstrike(feet_y)
            self._show_sword_hit(struck, point, (0, -1))

    def _enemy_impacts(self, enemy, player_position, player_box, velocity, protected_until=0):
        for motion in enemy.motion:
            charge_id = motion[3]
            impact = self._enemy_impact(enemy, enemy.body, motion, player_position, player_box, velocity,
                                        not_before=protected_until)
            yield impact, None
            if charge_id is not None and enemy.attack_body is not enemy.body:
                impact = self._enemy_impact(enemy, enemy.attack_body, motion,
                                            player_position, player_box, velocity)
                yield impact, charge_id
        for collider, motion in enemy.extra_attacks:
            charge_id = motion[3]
            impact = self._enemy_impact(enemy, collider, motion, player_position, player_box,
                                        velocity)
            yield impact, charge_id

    @staticmethod
    def _enemy_impact(enemy, collider, motion, player_position, player_box, velocity, *, not_before=0):
        (start, end), (x, y), (dx, dy), _ = motion
        if not_before >= end:
            return None
        if not_before > start:
            fraction = (not_before - start) / (end - start)
            x, y = x + dx * fraction, y + dy * fraction
            dx, dy = dx * (1 - fraction), dy * (1 - fraction)
            start = not_before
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
        px = player_box[2 if side < 0 else 0] + vx * contact
        py = (max(bottom, player_y) + min(top, player_box[3] + vy * contact)) / 2
        point = min(right, max(left, px)), py
        return contact, player_x, player_y, side, point

    def _show_sword_hit(self, enemy, point, direction):
        if enemy.hp:
            audio.cue('hit')
        else:
            audio.cue('victory' if isinstance(enemy, PowerAssembly) else 'kill')
        facing = direction[0] or 1
        self.spawn(SpriteEffect(self.combat_clips['hit_spark'], point, facing, 1.5,
                                draw_order=1, angle=90 if direction[1] else 0))
        self.spawn(ImpactBurst(point, direction, strong=enemy.hp == 0))
        self.impact_shake.trigger(hit=enemy.hp > 0)
        if enemy.hp == 0:
            if isinstance(enemy, PowerAssembly):
                self.spawn(AssemblyCollapse(enemy, enemy.combat_effects))
                self.impact_shake.trigger(boss_event='death')
                self.impact_clock.trigger(BOSS_DEATH_FREEZE)
                return
            frame = enemy.frame
            size = tuple(value * enemy.DRAW_SCALE for value in frame.rect[2:])
            self.spawn(FallenEnemy(frame, (enemy.x, enemy.y), size, enemy.facing, direction))
            self.impact_clock.trigger(KILL_FREEZE)

    def _show_player_hit(self, position, facing):
        self.impact_clock.trigger(HURT_FREEZE, 2)
        self.impact_shake.trigger(hurt=True)
        for direction in (-1, 1):
            self.spawn(ImpactBurst(position, (direction, 0), strong=True))
        self.spawn(SpriteEffect(self.combat_clips['hurt'], position, facing, 1.3,
                                draw_order=1))


class CharacterScene(LevelScene):
    def __init__(self, *, power_supply=False, story_intro=False, run=None, entry=None,
                 boss_test=False, respawning=False):
        images = ImageStore(ASSETS)
        super().__init__(GameplayLevel(images, power_supply=power_supply),
                         view_height=DEFAULT_SIZE[1] if power_supply else HEIGHT, images=images)
        self.power_canvas = Canvas(DEFAULT_SIZE)
        self.power_hint = self.power_canvas.add(Label('', anchor=(.5, 1), x=-102, y=-53,
                                                      size=26, font_path=MENU_FONT, visible=False))
        self.level.mode.event_to_world = self.event_to_world
        self.active_room = None
        self.camera_rig = CameraRig()
        self._pixel_target = None
        self._pixel_size = None
        self._story_intro = story_intro
        self.boss_test = boss_test
        self.opening = None
        self.pause_menu = None
        self.map_open = False
        self.service_run = run or ServiceRun()
        self.service_entry = entry
        self.leaving = False
        self.arrival_guard = None
        self.respawning = respawning

    def _update_power_hint(self):
        hint = None
        if self.opening is None:
            if self.character.hp == 0:
                hint = 'WARDEN DOWN  /  REBOOTING'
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
            stable_center = self.camera_center
            dx, dy = self.level.impact_shake.offset
            self.camera_center = stable_center[0] + dx, stable_center[1] + dy
            self.level.automatic_charge_target = (self.level.mode.automatic_target
                if self.opening is None and not self.map_open else None)
            super().draw()
            if self.death is not None:
                self.death.draw(self.transform)
            self.camera_center = stable_center
            if self.opening is not None:
                self.opening.draw(self.transform)
            draw_image(self.vignette._borrow().texture, (0, 0, width, height), 1.)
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
        else:
            if not self.map_open:
                draw_gameplay_hud(self.level, self.engine.viewport)
            self._draw_hud()
        blackout = (self.death.blackout if self.death is not None
                    else self.respawn_fade / RESPAWN_FADE_SECONDS)
        if blackout:
            draw_screen_rect(self.engine.viewport, (0, 0, 0), blackout)
        if self.pause_menu.visible:
            self.pause_menu.draw(self.renderer)

    def _draw_hud(self):
        self._update_power_hint()
        if self.power_hint.visible:
            canvas = self.power_canvas
            self.renderer.draw_ui(canvas, canvas.transform(self.engine.viewport))

    def exit(self):
        audio.close()
        self.death = None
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
            if self.pause_menu is not None:
                self.pause_menu.close()
                self.pause_menu = None
        finally:
            super().exit()

    @property
    def character(self):
        return self.level.player

    def enter(self, engine):
        self.death = None
        self.respawn_fade = RESPAWN_FADE_SECONDS if getattr(self, 'respawning', False) else 0.
        super().enter(engine)
        self.vignette = self.images.load('effects/vignette.png')
        _sdl(pico.SDL_SetTextureScaleMode(self.vignette._borrow().texture, pico.SDL_ScaleModeLinear))
        self.pause_menu = PauseMenu(engine, (DEFAULT_SIZE, ALTERNATE_SIZE),
                                    self.restart_from_pause, self._main_menu_from_pause)
        if self.service_entry:
            self._restore_service_entry()
        if getattr(self, 'boss_test', False):
            self._place_boss_test()
        elif self.respawn_fade:
            self.level.finish_power_entry()
        self._follow_camera(0, self.character.x)
        if self.level.power_supply and self._story_intro:
            self.opening = PowerOpening(self.level, DEFAULT_SIZE)
        audio.start('title' if self.opening else self.level.music)
        self._restore_passage_camera()
        self.character.view_bounds = self.transform.bounds
        self._set_title()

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
        if self.service_entry and fraction is not None and self.transform.valid:
            center = (self.camera_center[0], self.character.y+(fraction-.5)*self.view_height)
            self.camera_center = clamp_camera(center, self.camera_rig.zone.bounds, self._camera_half_size())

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
            for enemy, hp in zip(self.level.enemies, self.service_run.standby_enemy_hp):
                enemy.hp = hp
                if hp == 0:
                    enemy.destroy()
        mouth.land(self.character)
        self.level.passage.arrival = 1.
        self.arrival_guard = mouth
        self.service_run.restore(self.level)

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
        pico.SDL_SetWindowTitle(pico.window, name + b' | A/D | Space: jump | J: attack | Air S+J: downstrike | R: create charge | Shift: dash | LMB: charge / attack | RMB: nearest charge | F8: boss test | F6 / F11 | Esc: pause')

    def handle_event(self, event):
        if event.type == pico.SDL_KEYDOWN and event.key == pico.SDLK_F8:
            if not self.leaving and not getattr(event, 'repeat', False):
                self.level.mode.clear_input()
                self.leaving = True
                self.engine.change_scene(CharacterScene(power_supply=True, boss_test=True))
            return
        if self.pause_menu.visible:
            if event.type in (pico.SDL_RENDER_DEVICE_RESET, pico.SDL_RENDER_TARGETS_RESET):
                super().handle_event(event)
            elif not self.leaving:
                self.pause_menu.handle_event(event)
            return
        if event.type == pico.SDL_KEYDOWN:
            if event.key == pico.SDLK_F6:
                size = ALTERNATE_SIZE if self.engine.window_size == DEFAULT_SIZE else DEFAULT_SIZE
                self.engine.set_display(fullscreen=False, window_size=size)
            elif event.key == pico.SDLK_F11:
                self.engine.set_display(fullscreen=not self.engine.fullscreen)
        if self.leaving or not self.character.hp or self.respawn_fade:
            if event.type in (pico.SDL_RENDER_DEVICE_RESET, pico.SDL_RENDER_TARGETS_RESET):
                super().handle_event(event)
            return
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
                if event.type == pico.SDL_KEYDOWN:
                    self.map_open = not self.map_open
                return
            if event.type == pico.SDL_WINDOWEVENT and event.event in (pico.SDL_WINDOWEVENT_FOCUS_LOST,
                                                                       pico.SDL_WINDOWEVENT_MINIMIZED):
                self.map_open = False
        self.character.view_bounds = self.transform.bounds
        if self.level.power_entry_effect is not None and (
                event.type == pico.SDL_KEYDOWN and event.key in POWER_ENTRY_KEYS
                or event.type == pico.SDL_MOUSEBUTTONDOWN
                and event.button in (pico.SDL_BUTTON_LEFT, pico.SDL_BUTTON_RIGHT)):
            self.level.finish_power_entry()
        super().handle_event(event)
        self._follow_camera(0, self.character.x)
        self.character.view_bounds = self.transform.bounds

    def handle_escape(self):
        if self.leaving:
            return True
        if self.pause_menu.visible:
            self.pause_menu.handle_escape()
        else:
            self.map_open = False
            self.level.mode.clear_input()
            if self.opening is not None:
                self.opening.input.reset()
            self.pause_menu.show()
        return True

    def restart_from_pause(self):
        if not self.character.hp and not getattr(self, 'boss_test', False):
            self._update_death(0)
            self.death.elapsed = DEATH_SECONDS
            self._respawn()
            self.pause_menu.hide()
            return
        self.death = None
        self.respawn_fade = 0.
        if self.opening is not None:
            self._finish_opening()
        self.level.reset_combat()
        if getattr(self, 'boss_test', False):
            self._place_boss_test()
        self.service_entry = None
        if self.level.power_supply:
            self.service_run = ServiceRun()
        elif self.service_run.induction:
            self.character.induction_jump = True
        if not self.level.power_supply and not hasattr(self.level, 'enemy_health'):
            self.service_run.standby_enemy_hp = ()
        self.arrival_guard = None
        self.leaving = False
        self.map_open = False
        self.active_room = None
        self._set_title()
        self._follow_camera(0, self.character.x)
        self.character.view_bounds = self.transform.bounds
        self.pause_menu.hide()

    def _place_boss_test(self):
        self.level.finish_power_entry()
        self.level.layout.power_restored = True
        self.level.layout.induction = self.character.induction_jump = True
        self.level.layout._place_devices()
        self.character.x = self.level.boss.x - 430
        self.character.y = self.level.boss.floor

    def _main_menu_from_pause(self):
        self.leaving = True
        self.engine.change_scene(_title_scene())

    def _finish_opening(self):
        opening, self.opening = self.opening, None
        opening.close()
        audio.play(self.level.music)
        self.character.view_bounds = self.transform.bounds

    def update(self, dt):
        if self.pause_menu.visible or self.leaving:
            return
        if self.respawn_fade:
            self.respawn_fade = max(0., self.respawn_fade - dt)
            return
        if not self.character.hp:
            self._update_death(dt)
            return
        if self.opening is not None:
            self._follow_camera(0, self.character.x)
            if self.engine.output_valid and self.opening.update(dt):
                self._finish_opening()
            return
        self.character.view_bounds = self.transform.bounds
        previous_x = self.character.x
        recovery_serial = self.level.pits.recovery_serial
        super().update(dt)
        if self.level.pits.recovery_serial != recovery_serial:
            self.active_room = None
            previous_x = self.character.x
        self.level.mode.after_update()
        boss = self.level.boss
        if boss is not None:
            engaged = boss.hp and self.active_room == boss.room and (
                boss.state != 'idle' or audio.track == 'boss')
            audio.play('boss' if engaged else self.level.music)
        if not self.character.hp:
            self._update_death(0)
            return
        if self.level.power_supply and self.level.layout.check_output(self.character):
            self._set_title()
        self._check_service_crossing()
        if not self.leaving:
            self._follow_camera(dt, previous_x)
        self.character.view_bounds = self.transform.bounds

    def _update_death(self, dt):
        if self.death is None:
            audio.play(None)
            audio.cue('death')
            self.death = PlayerDeath(self.character)
            self.character.spawn_opacity = 0.
            self.map_open = False
            self.level.mode.clear_input()
            self.level.mode.after_update()
            self.level._clear_skill_charges()
            self.level.impact_clock.clear()
        self.level.update(dt)
        self.death.elapsed = min(DEATH_SECONDS, self.death.elapsed + dt)
        if self.death.elapsed >= DEATH_SECONDS:
            self._respawn()

    def _respawn(self):
        self.leaving = True
        self.engine.change_scene(CharacterScene(power_supply=True, respawning=True,
                                               boss_test=getattr(self, 'boss_test', False)))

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
        else:
            run.standby_enemy_hp = tuple(enemy.hp for enemy in self.level.enemies)
        run.leave(self.level)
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

    def _camera_half_size(self):
        _, _, width, height = self.transform.viewport
        return self.view_height*width/height/2, self.view_height/2

    def _track_camera(self, dt, previous_x, room, zones, exits, focus_y):
        player = self.character
        reset = self.active_room != room
        self.active_room = room
        frame = self.camera_rig.frame(room, zones, player.center, exits, view_height=self.view_height,
                                      reset=reset, grounded=player.grounded)
        dx = player.x-previous_x
        lead_x = max(-54., min(54., dx/dt*.085)) if dt and not reset else 0.
        falling = player.velocity_y < -300 and room != 'standby'
        if falling:
            focus_y += max(-80., player.velocity_y*.08)
        self.camera_center = self.camera_rig.follow(
            self.camera_center, (player.x+lead_x, focus_y), frame, self.level.world_bounds,
            self._camera_half_size(), dt, reset=reset, falling=falling, focus=player.center)

    def _follow_camera(self, dt, previous_x):
        if not self.transform.valid:
            return
        player = self.character
        mouths = [mouth.view(player) for mouth in self.level.service_mouths()]
        if self.level.power_supply:
            layout = self.level.layout
            room = layout._visible_room()
            layout.visited.add(room)
            focus_y = player.center[1]
            if room == layout.start_room:
                focus_y = max(layout.start_camera_y, player.y) + min(0, player.y-layout.player_start[1])
            self._track_camera(dt, previous_x, room, layout.camera_zones[room], mouths, focus_y)
        else:
            self._track_camera(dt, previous_x, 'standby', (CameraZone(self.level.world_bounds),), mouths, 0)


def _title_scene():
    return TitleScene(lambda: CharacterScene(power_supply=True, story_intro=True),
                      sizes=(DEFAULT_SIZE, ALTERNATE_SIZE),
                      art_path=ASSETS / 'levels/layered/power/far.png')


def main():
    parser = argparse.ArgumentParser(description='Circuit Warden')
    entry = parser.add_mutually_exclusive_group()
    entry.add_argument('--training', action='store_true', help='PSU 대기전원부에서 시작')
    entry.add_argument('--area', choices=('storage', 'cooling'), help='지정한 탐색 구역에서 시작')
    args = parser.parse_args()
    print('게임플레이: A/D 이동 / Space 점프 / J 공격 / 공중 S+J 아래 베기 / R 공중 전하 3개 생성 / Shift 대시 / 좌클릭: 활성 전하 순간이동·그 외 공격 / 우클릭: 가장 가까운 활성 전하 / W 장치 조작 / Tab 탐색 지도 / F8 보스전 테스트(진행 초기화) / F6 창 크기 / F11 전체화면 / Esc 일시정지 메뉴', flush=True)
    if args.area:
        from .region_scene import RegionScene
        Engine(*DEFAULT_SIZE).run(RegionScene(args.area))
        return
    scene = CharacterScene() if args.training else _title_scene()
    Engine(*DEFAULT_SIZE).run(scene)
