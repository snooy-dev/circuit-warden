"""Warden의 이동·점프·대시·단발 공격과 스프라이트 상태."""

import json
from dataclasses import dataclass
from itertools import accumulate
from math import isfinite, pi, sin, sqrt
from pathlib import Path

import pico2d.pico2d as pico
from transitions import Machine

from game_framework import (Collider, CollisionResponse, GameObject, RenderItem, SpriteClip,
                            SpriteFrame, SpritePlayer, draw_sprite)
from game_framework.collision import CONTACT_EPSILON

from . import downstrike
from .combat_feedback import REFERENCE_SCALE
from .teleport_link import DURATION as LINK_SECONDS


GROUND_Y = -180
SPEED = 240
DISPLAY_SCALE = 1
# 이동·점프·충돌에서 사용하는 월드 키.
BODY_HEIGHT = 83 * DISPLAY_SCALE
HURT_SECONDS = .2
FAN_EJECTION_SECONDS = .75
FAN_EJECTION_SCALE = 2.15
HURT_INVULNERABILITY = 1.3
HURT_PUSH_SPEED = 15 * REFERENCE_SCALE
HURT_RISE_SPEED = HURT_PUSH_SPEED / 2
HURT_FLASH_HOLD = .05
HURT_FLASH_END = .10
HURT_FLASH_AMOUNT = .85
ATTACK_RECOIL_SECONDS = 9 * .02
ATTACK_RECOIL_SPEED = 3.75 * REFERENCE_SCALE
JUMP_HEIGHT = BODY_HEIGHT * 2
JUMP_APEX_SECONDS = .4
GRAVITY = 2 * JUMP_HEIGHT / JUMP_APEX_SECONDS ** 2
JUMP_SPEED = GRAVITY * JUMP_APEX_SECONDS
JUMP_RELEASE_FACTOR = .65
MOVING_LAND_SECONDS = .075
TELEPORT_RISE_SECONDS = .24
ARRIVAL_BLEND_SECONDS = .045
DASH_DISTANCE = BODY_HEIGHT * 2
DASH_SECONDS = .2 / 1.5
AIR_DASH_POSE_RETURN_SECONDS = .05
ATTACK_SECONDS = .35
ATTACK_ACTIVE_START = .02
ATTACK_ACTIVE_END = .10
ATTACK_COOLDOWN_SECONDS = .41
# 지상·공중 전방 검광의 선명한 외곽을 감싸는 공통 판정.
ATTACK_REACH = 134
INPUT_BUFFER_SECONDS = .1
HURT_INPUT_BUFFER_SECONDS = .15
AIR_JUMP_BUFFER_SECONDS = .12
LEDGE_JUMP_SECONDS = .08
DASH_KEYS = {pico.SDLK_LSHIFT, pico.SDLK_RSHIFT}
LEFT_KEYS = {pico.SDLK_a}
RIGHT_KEYS = {pico.SDLK_d}
MOVE_KEYS = LEFT_KEYS | RIGHT_KEYS


@dataclass(frozen=True)
class AttackSweep:
    attack_id: int
    sword: Collider
    origin: tuple[float, float]
    velocity: tuple[float, float]
    times: tuple[float, float]
    active_window: tuple[float, float]


def _load_clip(images, animation, root=None):
    filename = animation['file']
    if Path(filename).name != filename or Path(filename).suffix.lower() != '.png':
        raise ValueError('file은 에셋 폴더의 PNG 파일명이어야 합니다.')
    width, height = animation['frameSize']
    columns, count = animation['columns'], animation['count']
    if any(type(value) is not int or value <= 0 for value in (width, height, columns, count)):
        raise ValueError('frameSize, columns, count는 양의 정수여야 합니다.')
    durations = animation['durationsMs']
    if len(durations) != count or any(type(value) not in (int, float) for value in durations):
        raise ValueError('durationsMs는 프레임마다 하나의 밀리초 값이 필요합니다.')
    if type(animation['loop']) is not bool:
        raise ValueError('loop는 bool이어야 합니다.')
    x, y = animation['pivot']
    if any(type(value) not in (int, float) for value in (x, y)):
        raise ValueError('pivot은 숫자 픽셀 좌표 두 개여야 합니다.')
    pivot = (x / width, y / height)
    indices = animation.get('frameIndices', range(count))
    if len(indices) != count or any(type(i) is not int or i < 0 for i in indices):
        raise ValueError('frameIndices는 프레임마다 하나의 비음수 정수여야 합니다.')
    image = images.load(root / filename if root is not None else filename)
    frames = tuple(SpriteFrame(image, (i % columns * width, i // columns * height, width, height), pivot)
                   for i in indices)
    return SpriteClip(frames, tuple(ms / 1000 for ms in durations), loop=animation['loop'])


WARDEN_ART = Path(__file__).resolve().parents[1] / 'assets/warden'
WARDEN_FX = Path(__file__).resolve().parents[1] / 'assets/warden-fx'
WARDEN_HURT_FLASH = WARDEN_FX.parent / 'combat' / 'flash' / 'warden-hurt.png'
WARDEN_MOTIONS = (
    'idle', 'walk', 'run-start', 'run', 'sprint', 'jump-start', 'jump-rise', 'jump-fall',
    'jump-land', 'ground-dash', 'air-dash', 'ground-attack', 'air-attack', 'downstrike',
    'rebound', 'hurt', 'dash-end', 'teleport-front',
)


def _timed_clip(clip, seconds, selection=slice(None)):
    frames, times = clip.frames[selection], clip.durations[selection]
    scale = seconds / sum(times)
    return SpriteClip(frames, tuple(t * scale for t in times), loop=clip.loop)


def _attack_clip(clip):
    source_windup, source_active_end = .10, .20
    source_recovery = sum(clip.durations) - source_active_end
    if source_recovery <= 0:
        raise ValueError('검격 클립은 준비와 유효타 이후 회수 구간을 포함해야 합니다.')

    def mapped_time(elapsed):
        windup = min(elapsed, source_windup) / source_windup
        active = min(max(0, elapsed - source_windup), source_active_end - source_windup) / (
            source_active_end - source_windup)
        recovery = max(0, elapsed - source_active_end) / source_recovery
        return (windup * ATTACK_ACTIVE_START + active * (ATTACK_ACTIVE_END - ATTACK_ACTIVE_START)
                + recovery * (ATTACK_SECONDS - ATTACK_ACTIVE_END))

    ends = tuple(map(mapped_time, accumulate(clip.durations)))
    return SpriteClip(clip.frames, tuple(end - start for start, end in zip((0, *ends), ends)), loop=clip.loop)


def _load_attack_fx(images, name, windup, active_end, duration):
    path = WARDEN_FX / f'{name}.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    image = images.load(WARDEN_FX / f'{name}.png')
    width, height = data['meta']['pixelfx']['frameSize']
    px, py = data['meta']['pixelfx']['pivot']
    frames, times = [], []
    for entry in data['frames']:
        if entry['rotated'] or entry['trimmed']:
            raise ValueError(f'{path}: 회전·잘린 프레임은 지원하지 않습니다.')
        rect = entry['frame']
        frames.append(SpriteFrame(image, tuple(rect[k] for k in ('x', 'y', 'w', 'h')),
                                  (px / width, py / height)))
        times.append(entry['duration'] / 1000)
    source = SpriteClip(tuple(frames), tuple(times), loop=False)
    # v8의 투명 준비 / 원호 전개 / 소멸을 기존 게임 공격 구간에 맞춘다.
    mapped = []
    for selection, seconds in ((slice(0, 1), windup), (slice(1, 7), active_end - windup),
                               (slice(7, None), duration - active_end)):
        segment = source.durations[selection]
        mapped.extend(t * seconds / sum(segment) for t in segment)
    return SpriteClip(source.frames, tuple(mapped), loop=False)


def load_clips(images):
    path = WARDEN_ART / 'animations.json'
    clips = {}
    name = 'manifest'
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        for name in WARDEN_MOTIONS:
            entry = data['clips'][name]
            sheet = Path(entry['sheet'])
            if sheet.anchor or '..' in sheet.parts:
                raise ValueError('sheet는 워든 폴더 안의 상대 경로여야 합니다.')
            animation = dict(entry, file=sheet.name, frameSize=data['frameSize'],
                             pivot=data['pivot'], count=len(entry['durationsMs']))
            clip = _load_clip(images, animation, WARDEN_ART / sheet.parent)
            if clip.loop != (name in ('idle', 'walk', 'run', 'sprint', 'jump-fall')):
                raise ValueError('동작의 loop 설정을 확인하세요.')
            clips[name] = clip
            if name in ('ground-attack', 'air-attack'):
                clips['attack' if name == 'ground-attack' else 'air_attack'] = _attack_clip(clip)
            if name == 'hurt':
                image = clip.frames[0].image
                mask = images.load(WARDEN_HURT_FLASH)
                if (mask.width, mask.height) != (image.width, image.height):
                    raise ValueError(f'{mask.path.name} 크기가 원본과 다릅니다.')
                image.flash_image = mask
    except (KeyError, TypeError, ValueError, OverflowError) as error:
        raise ValueError(f'애니메이션 설정 오류: {path} ({name}): {error}') from error

    clips['ground_fx'] = _load_attack_fx(images, 'electric-crescent',
                                        ATTACK_ACTIVE_START, ATTACK_ACTIVE_END, ATTACK_SECONDS)
    clips['air_fx'] = clips['ground_fx']
    clips['down_fx'] = _load_attack_fx(images, 'electric-down',
                                      downstrike.WINDUP, downstrike.ACTIVE_END, downstrike.DURATION)

    # 조작을 잠그는 구간은 기존 게임 시간에 맞춰 원본 프레임의 비율을 유지한다.
    clips['downstrike'] = _timed_clip(clips['downstrike'], downstrike.DURATION)
    clips['hurt'] = _timed_clip(clips['hurt'], HURT_SECONDS)
    phases = {'run': clips['run'], 'jump_start': _timed_clip(clips['jump-start'], .030),
              'jump_land': _timed_clip(clips['jump-land'], .180),
              'jump_rise': clips['jump-rise'], 'jump_fall': clips['jump-fall']}
    for source, prepare, dash in (('ground-dash', 'prepare_idle', 'dash'),
                                  ('air-dash', 'air_prepare', 'air_dash')):
        phases[prepare] = _timed_clip(clips[source], .100, slice(0, 2))
        phases[dash] = _timed_clip(clips[source], DASH_SECONDS, slice(2, None))
    phases['prepare_run'] = phases['prepare_idle']
    phases['recover_idle'] = phases['recover_run'] = _timed_clip(clips['dash-end'], .167)
    for side in ('left', 'right'):
        clips.update({f'{phase}_{side}': clip for phase, clip in phases.items()})
    return clips


class Character(GameObject):
    MAX_HP = 5
    body = Collider((-24, 0, 24, BODY_HEIGHT), 'player', blocks={'terrain'}, overlaps={'enemy'})
    colliders = (body,)
    swords = {
        -1: Collider((-ATTACK_REACH, -2, 0, 90), 'sword', overlaps={'enemy'}),
        1: Collider((0, -2, ATTACK_REACH, 90), 'sword', overlaps={'enemy'}),
    }
    down_blade = Collider((-downstrike.HALF_WIDTH, -downstrike.REACH, downstrike.HALF_WIDTH, 0),
                          'sword', overlaps={'enemy'})

    def __init__(self, clips, emit_motion_fx=None):
        super().__init__()
        self.clips = clips
        self.emit_motion_fx = emit_motion_fx
        self.player = SpritePlayer(clips['idle'])
        self.pose_player = SpritePlayer(clips['idle'])
        self.x = 0.0
        self.y = float(GROUND_Y)
        self.velocity_y = 0.0
        self.facing = 1
        self.hp = self.MAX_HP
        self.fan_ejection_elapsed = None
        self.spawn_opacity = 1.0
        self.invulnerability_remaining = 0.0
        self.hurt_remaining = 0.0
        self.impact_frozen = False
        self.teleport_guard_remaining = 0.0
        self.arrival_link = None
        self.hurt_direction = 0
        self._attack_recoil_id = 0
        self._attack_recoil_direction = 0
        self._attack_recoil_remaining = 0.0
        self._downstrike_rise_remaining = 0.0
        self.pressed = set()
        self.buffered_action = None
        self.buffered_attack_aim = None
        self.buffer_remaining = 0.0
        self.attack_id = 0
        self.attack_cooldown_remaining = 0.0
        self.attack_facing = 1
        self.airborne_swing = False
        self.downstrike_elapsed = 0.0
        self.downstrike_impact = False
        self.attack_sweeps = []
        self.jump_phase = None
        self.jump_elapsed = 0.0
        self.moving_land_elapsed = None
        self.jump_held = None  # 직접 시작한 점프만 Space 해제에 반응한다.
        self.ledge_jump_remaining = 0.0
        self.rise_pose_speed = JUMP_SPEED
        self.dash_remaining = 0.0
        self.dash_phase = None
        self.dash_airborne = False
        self.induction_jump = self.induction_spent = False
        self.air_dash_used = False
        self._machine = Machine(
            states=('idle', 'run', 'attack', 'downstrike', 'dash', 'jump', 'hurt'),
            initial='idle', auto_transitions=False,
            transitions=[['move', 'idle', 'run'], ['stop', 'run', 'idle'],
                         ['attack', ['idle', 'run', 'jump'], 'attack'], ['finish', 'attack', 'idle'],
                         ['downstrike', 'jump', 'downstrike'], ['end_downstrike', 'downstrike', 'jump'],
                         ['dash', ['idle', 'run', 'jump', 'attack'], 'dash'], ['end_dash', 'dash', 'idle'],
                         ['jump', ['idle', 'run'], 'jump'], ['end_jump', 'jump', 'idle'],
                         ['hurt', '*', 'hurt'], ['recover_hurt', 'hurt', 'idle'],
                         ['teleport', '*', 'idle']],
        )
        self.view_bounds = None
        self.world_bounds = None
        # 화면 가장자리 이동·전하 도착 한계는 시트의 투명 여백과 독립적이다.
        self._left_margin, self._right_margin = 64, 65
        self.ground_motion_elapsed = 0.0
        self.sprint_exit = False
        self.rebounding = False

    @property
    def state(self):
        return self._machine.state

    @property
    def move_direction(self):
        return bool(self.pressed & RIGHT_KEYS) - bool(self.pressed & LEFT_KEYS)

    @property
    def grounded(self):
        if self.velocity_y != 0:
            return False
        hit = self._blocking_contact((0, -1))
        return hit is not None and hit <= CONTACT_EPSILON

    @property
    def collision_position(self):
        return self.x, self.y

    @property
    def hurt_box(self):
        return self.body.bounds_at(self.collision_position)

    @property
    def active_attack(self):
        return self.attack_sweeps[0] if self.attack_sweeps else None

    def _blocking_contact(self, movement):
        if self.level is not None:
            return self.level.blocking_contact(self, self.body, movement)
        # 단독 캐릭터 시뮬레이션에는 레벨의 바닥 객체가 없다.
        dy = movement[1]
        if dy < 0 and self.y + dy <= GROUND_Y + 1e-9:
            return min(1, max(0, (GROUND_Y - self.y) / dy))
        return None

    def _horizontal_target(self, destination):
        distance = destination - self.x
        hit = self._blocking_contact((distance, 0)) if distance else None
        return destination if hit is None else self.x + distance * hit

    def _move_horizontal(self, destination):
        self.x = self._horizontal_target(destination)

    def _horizontal_limits(self):
        if self.world_bounds is not None:
            left, _, right, _ = self.world_bounds
            return left - self.body.bounds[0], right - self.body.bounds[2]
        left, _, right, _ = self.view_bounds
        return left + self._left_margin, right - self._right_margin

    def clamped_horizontal_target(self, destination):
        if self.world_bounds is not None or self.view_bounds is not None:
            low, high = self._horizontal_limits()
            if low > high:
                return self.x
            destination = min(max(destination, low), high)
        return self._horizontal_target(destination)

    def move_enemy_push(self, destination):
        self.x = self.clamped_horizontal_target(destination)

    def _cancel_dash(self):
        self.dash_phase, self.dash_remaining = None, 0.0

    def recoil_from_attack(self, direction, attack_id):
        if attack_id <= self._attack_recoil_id:
            return
        self._attack_recoil_id = attack_id
        if self.hp and self.state not in ('hurt', 'dash') and not self._attack_recoil_remaining:
            self._attack_recoil_direction = -direction
            self._attack_recoil_remaining = ATTACK_RECOIL_SECONDS

    def _advance_attack_recoil(self, dt):
        step = min(dt, self._attack_recoil_remaining)
        self._attack_recoil_remaining -= step
        if step:
            distance = self._attack_recoil_direction * ATTACK_RECOIL_SPEED * step
            self.move_enemy_push(self.x + distance)
        return step

    def _start_rebound(self, speed):
        self.rebounding = True
        self._downstrike_rise_remaining = 0.0
        self.jump_held = None
        self.ledge_jump_remaining = 0.0
        self.jump_phase, self.jump_elapsed = 'rise', 0.0
        self.velocity_y = self.rise_pose_speed = speed

    def take_hit(self, direction=None, elapsed=0):
        if self.hp == 0 or self.invulnerability_remaining > 0:
            return False
        self.hp -= 1
        self.invulnerability_remaining = max(0.0, HURT_INVULNERABILITY - elapsed)
        self.hurt_remaining = HURT_SECONDS
        self.downstrike_impact = False
        self.attack_sweeps.clear()
        self.arrival_link = None
        self.buffered_action, self.buffer_remaining = None, 0.0
        self._cancel_dash()
        self._attack_recoil_remaining = 0.0
        self.hurt_direction = -self.facing if direction is None else direction
        if self.hurt_direction:
            self.facing = -self.hurt_direction
        self._start_rebound(HURT_RISE_SPEED)
        self._machine.hurt()
        self.player.play(self.clips['hurt'], restart=True)
        if self.hp:
            self._update_hurt(elapsed)
        return True

    def _update_hurt(self, dt):
        step = min(dt, self.hurt_remaining)
        if step:
            self.move_enemy_push(self.x + self.hurt_direction * HURT_PUSH_SPEED * step)
            self._advance_constant_rise(step)
        self.player.update(step)
        self.hurt_remaining -= step
        if self.hurt_remaining <= CONTACT_EPSILON:
            self.hurt_remaining = 0.0
            self.velocity_y = 0.0
            self._machine.recover_hurt()
            if not self.grounded:
                self._machine.jump()
                self.jump_phase, self.jump_elapsed = 'fall', 0.0
                self._show_jump()
            else:
                self.jump_phase, self.jump_elapsed = None, 0.0
                self.player.play(self.clips['idle'])
        return step

    def recover_from_fall(self, feet):
        # 낙하는 전투 무적과 별개로 한 번 피해를 주고 기존 사망 상태를 유지한다.
        self.invulnerability_remaining = 0.0
        self.take_hit(direction=0)
        self.clear_input()
        self.teleport_guard_remaining = 0.0
        self.impact_frozen = False
        if self.hp:
            self.arrive_at_charge((feet[0], feet[1] + BODY_HEIGHT / 2))
            self.ground_motion_elapsed = 0.0
            self.sprint_exit = False

    def begin_fan_ejection(self):
        """정면 송풍에 잡힌 순간 사망을 확정하고 카메라가 따르는 월드 위치를 유지한다."""
        if not self.hp:
            return False
        self.hp = 0
        self.fan_ejection_elapsed = 0.
        self.clear_input()
        self._cancel_dash()
        self.buffered_attack_aim = None
        self.attack_sweeps.clear()
        self.downstrike_impact = False
        self.arrival_link = None
        self.velocity_y = 0.
        self._machine.hurt()
        self.player.play(self.clips['hurt'], restart=True)
        return True

    def update_fan_ejection(self, dt):
        if self.fan_ejection_elapsed is not None:
            self.fan_ejection_elapsed = min(FAN_EJECTION_SECONDS, self.fan_ejection_elapsed + dt)
            self.player.update(dt)

    @property
    def center(self):
        return self.x, self.y + BODY_HEIGHT / 2

    @property
    def visual_center(self):
        x, y = self.center
        link = self.arrival_link
        if link is None or link.level is None or link.elapsed >= ARRIVAL_BLEND_SECONDS:
            return x, y
        dx, dy = link.end
        blend = 1 - (1 - link.elapsed / ARRIVAL_BLEND_SECONDS) ** 2
        return dx + (x - dx) * blend, dy + (y - dy) * blend

    def can_teleport(self, position):
        if self.view_bounds is None:
            return False
        x, y = position
        left, bottom, right, top = self.view_bounds
        layout = getattr(self.level, 'layout', None)
        return (left + self._left_margin <= x <= right - self._right_margin
                and bottom + BODY_HEIGHT / 2 <= y <= top - BODY_HEIGHT / 2
                and self.can_place_center(position)
                and (layout is None or not layout.blocks_teleport(self, x, y)))

    def can_place_center(self, position):
        x, y = position
        ground = self.world_bounds[1] if self.world_bounds is not None else GROUND_Y
        if not isfinite(x) or not isfinite(y) or y < ground + BODY_HEIGHT / 2:
            return False
        if self.world_bounds is not None:
            low, high = self._horizontal_limits()
            if not (low <= x <= high and y <= self.world_bounds[3] - BODY_HEIGHT / 2):
                return False
        destination = x, y - BODY_HEIGHT / 2
        return self.level is None or not (self.level.collision_overlaps(
            self, self.body, destination, response=CollisionResponse.BLOCK)
            or self.level.collision_overlaps(self, self.body, destination))

    def teleport(self, position):
        if not self.can_teleport(position):
            return False
        return self.arrive_at_charge(position)

    def arrive_at_charge(self, position):
        self.downstrike_impact = False
        self.arrival_link = None
        self.hurt_remaining = 0.0
        self.attack_sweeps.clear()
        self.jump_held = None
        self.ledge_jump_remaining = 0.0
        self._machine.teleport()
        self.rebounding = False
        self.x, self.y = position[0], position[1] - BODY_HEIGHT / 2
        self.velocity_y = 0.0
        self.buffered_action, self.buffer_remaining = None, 0.0
        self._cancel_dash()
        self._attack_recoil_remaining = self._downstrike_rise_remaining = 0.0
        self.jump_phase, self.jump_elapsed = None, 0.0
        self.moving_land_elapsed = None
        if self.grounded:
            self.induction_spent = False
            self.air_dash_used = False
            self.player.play(self.clips['idle'])
        else:
            self._machine.jump()
            headroom = max(0, self.view_bounds[3] - self.y - BODY_HEIGHT)
            self.velocity_y = min(GRAVITY * TELEPORT_RISE_SECONDS, sqrt(2 * GRAVITY * headroom))
            self.jump_phase = 'rise' if self.velocity_y > 0 else 'fall'
            self.rise_pose_speed = self.velocity_y
            self._show_jump()
        return True

    def clear_input(self):
        self.pressed.clear()
        self.buffered_action = None
        self._release_jump()

    def control(self, event, attack_point=None):
        if event.type == pico.SDL_WINDOWEVENT and event.event in (
                pico.SDL_WINDOWEVENT_FOCUS_LOST, pico.SDL_WINDOWEVENT_MINIMIZED):
            self.clear_input()
        elif event.type == pico.SDL_KEYDOWN and event.key in MOVE_KEYS | DASH_KEYS | {
                pico.SDLK_SPACE, pico.SDLK_j, pico.SDLK_s}:
            if event.key == pico.SDLK_SPACE and event.key not in self.pressed:
                self._queue_action('jump')
            if event.key == pico.SDLK_j and event.key not in self.pressed:
                self._queue_action('attack')
            if event.key in DASH_KEYS and not self.pressed & DASH_KEYS:
                self._queue_action('dash')
            self.pressed.add(event.key)
        elif event.type == pico.SDL_KEYUP:
            self.pressed.discard(event.key)
            if event.key == pico.SDLK_SPACE:
                self._release_jump()
        elif event.type == pico.SDL_MOUSEBUTTONDOWN and event.button == pico.SDL_BUTTON_LEFT:
            self._queue_action('attack', attack_point)

    def _queue_action(self, action, attack_point=None):
        self.buffered_action = action
        self.buffered_attack_aim = None
        if action == 'attack' and attack_point is not None:
            dx, dy = attack_point[0] - self.center[0], attack_point[1] - self.center[1]
            self.buffered_attack_aim = (1 if dx > 0 else -1 if dx < 0 else self.facing,
                                        dy < -abs(dx))
        self.buffer_remaining = INPUT_BUFFER_SECONDS
        if action == 'jump' and not self.grounded:
            self.buffer_remaining = AIR_JUMP_BUFFER_SECONDS
        elif self.state == 'hurt' and action in ('attack', 'dash'):
            self.buffer_remaining = HURT_INPUT_BUFFER_SECONDS

    def _release_jump(self):
        if self.jump_held:
            self.jump_held = False

    def _consume_action(self):
        action = self.buffered_action
        landing = self.state == 'jump' and self.jump_phase == 'land' and self.grounded
        free = self.state in ('idle', 'run') or landing
        allowed = free and self.grounded
        if action == 'jump' and self.state == 'attack':
            allowed = self.grounded
        if action == 'jump' and self.jump_phase == 'fall':
            allowed = self.state == 'jump' and self.ledge_jump_remaining > 1e-9
        if (action == 'jump' and not allowed and self.induction_jump and not self.induction_spent
                and self.view_bounds is not None and self.state == 'jump' and self.jump_phase in ('rise', 'fall')):
            self.induction_spent = True
            allowed = True
        if action == 'attack':
            if self.state == 'jump' and not landing:
                allowed = self.jump_phase in ('rise', 'fall')
            allowed = allowed and self.attack_cooldown_remaining <= CONTACT_EPSILON
        if action == 'dash':
            attack_recovery = self.state == 'attack' and self.player.elapsed + 1e-9 >= ATTACK_ACTIVE_END
            allowed = (free or attack_recovery or self.state == 'jump' and self.jump_phase in ('rise', 'fall')) and (
                self.grounded or not self.air_dash_used)
        if action is None or not allowed or self.view_bounds is None:
            return None
        if landing and action != 'jump':
            self._finish_landing()
        self.buffered_action = None
        self.ledge_jump_remaining = 0.0
        if action == 'attack':
            self.attack_cooldown_remaining = ATTACK_COOLDOWN_SECONDS
        return action

    def update(self, dt):
        self.attack_sweeps.clear()
        if self.impact_frozen:
            return
        self.invulnerability_remaining = max(0.0, self.invulnerability_remaining - dt)
        self.teleport_guard_remaining = max(0.0, self.teleport_guard_remaining - dt)
        self._begin_fall()
        if self.view_bounds is None:
            self.buffered_action = None
            self.pressed.clear()
        action = self._consume_action()
        offset = 0.0
        cooldown = self.attack_cooldown_remaining
        if self.buffered_action == 'attack' and 0 < cooldown < min(dt, self.buffer_remaining):
            self._update(cooldown)
            offset, dt = cooldown, dt - cooldown
            self.buffer_remaining -= cooldown
            action = self._consume_action()
        # 만료 시점을 넘는 갱신도 오래된 입력을 실행하지 않도록 나눈다.
        step = min(dt, self.buffer_remaining) if self.buffered_action else dt
        self._update(step, action, offset=offset)
        if self.buffered_action:
            self.buffer_remaining -= step
            action = self._consume_action()
            if action is not None:
                self._update(dt - step, action, offset=offset + step)
                return
            elif self.buffer_remaining <= 1e-9:
                self.buffered_action = None
        if dt > step:
            self._update(dt - step, offset=offset + step)

    def _update(self, dt, action=None, offset=0):
        self.attack_cooldown_remaining = max(0.0, self.attack_cooldown_remaining - dt)
        self.ledge_jump_remaining = max(0.0, self.ledge_jump_remaining - dt)
        if self.moving_land_elapsed is not None:
            self.moving_land_elapsed += dt
            if (self.moving_land_elapsed >= MOVING_LAND_SECONDS or not self.move_direction
                    or action is not None or self.state not in ('idle', 'run')):
                self.moving_land_elapsed = None
        if self.state == 'hurt':
            step = self._update_hurt(dt)
            if self.state == 'hurt':
                return
            dt, offset = dt - step, offset + step
        start_x = self.x
        push_time = 0.0
        direction = self.move_direction
        if action == 'dash':
            self._attack_recoil_remaining = self._downstrike_rise_remaining = 0.0
            entry = 'prepare_run' if self.state == 'run' else 'prepare_idle'
            if direction:
                self.facing = direction
            self._machine.dash()
            self.dash_airborne = not self.grounded
            self._play_dash_phase(entry)
            self.air_dash_used = self.dash_airborne
        else:
            push_time = self._advance_attack_recoil(dt)
        if action == 'jump':
            self.jump_held = pico.SDLK_SPACE in self.pressed
            if self.state in ('jump', 'attack'):
                self._take_off()
            else:
                self._machine.jump()
                self.jump_phase, self.jump_elapsed = 'start', 0.0
        started = action == 'attack'
        aim = self.buffered_attack_aim if started else None
        down = aim[1] if aim is not None else pico.SDLK_s in self.pressed
        if started and self.state == 'jump' and not self.grounded and down:
            self._machine.downstrike()
            self.downstrike_elapsed = 0.0
            self.attack_id += 1
            self.attack_facing = aim[0] if aim is not None else direction or self.facing
            self.player.play(self.clips['downstrike'], restart=True)
            started = False
        if self.state == 'downstrike':
            remaining = self._update_downstrike(dt, offset, direction, push_time)
            if self.state == 'downstrike':
                return
            push_time = max(0.0, push_time - (dt - remaining))
            dt = remaining
        if started:
            if aim is not None:
                self.facing = aim[0]
            elif direction:
                self.facing = direction
            self._machine.attack()
            self.airborne_swing = not self.grounded
            self.player.play(self.clips['air_attack' if self.airborne_swing else 'attack'], restart=True)
            self.attack_id += 1
            self.attack_facing = self.facing
        if self.state == 'attack':
            remaining = self._update_attack(dt, offset, direction, push_time, start_x)
            if self.state == 'attack':
                return
            push_time = max(0.0, push_time - (dt - remaining))
            dt = remaining

        finished_dash = self.state == 'dash'
        move_dt = dt
        if finished_dash:
            remaining = self._update_dash(dt)
            if self.state == 'dash':
                return
            if self.jump_phase is not None:
                self._machine.jump()
                self._update_jump(remaining)
        elif self.state == 'jump':
            move_dt = self._update_jump(dt)
        else:
            self._advance_vertical(dt)

        clip = self.clips['idle']
        if self.view_bounds is None:
            self.pressed.clear()
        else:
            left, _, right, _ = self.view_bounds
            low, high = self._horizontal_limits()
            if low <= high:
                start = min(max(self.x, low), high)
                if self.jump_phase in ('start', 'land') and (move_dt == 0 or finished_dash):
                    direction = 0
                walk_time = min(move_dt, dt - push_time)
                destination = min(max(start + direction * SPEED * walk_time, low), high)
                # 대시 완료 갱신에서는 같은 시간을 이동에 중복 사용하지 않는다.
                self.x = start
                if not finished_dash:
                    walked_on_ground = destination != start and self.state in ('idle', 'run') and self.grounded
                    self._move_horizontal(destination)
                    destination = self.x
                    if walked_on_ground and not self.grounded:
                        self.ledge_jump_remaining = LEDGE_JUMP_SECONDS
                if destination != start:
                    self.facing = direction
                    clip = self.clips['run_right' if direction > 0 else 'run_left']
            else:
                self.x = (left + right) / 2

        self._begin_fall()
        if self.state == 'jump':
            self._show_jump()
            return
        continuing = self.state == 'run'
        if clip is self.clips['idle']:
            if continuing:
                self._machine.stop()
        elif self.state == 'idle':
            self._machine.move()

        if self.state == 'run':
            if continuing:
                self.ground_motion_elapsed += dt
            else:
                self.ground_motion_elapsed = 0.0 if finished_dash else dt
                self.sprint_exit = (finished_dash and not self.dash_airborne
                                    and self.dash_phase == 'recover_run' and self.facing == self.dash_facing)
        if clip is self.player.clip:
            if not finished_dash:
                self.player.update(dt)
        else:
            stride_time = self.player.elapsed
            self.player.play(clip)
            if continuing and self.state == 'run':
                self.player.update(stride_time + dt)

    def _begin_fall(self):
        if self.state in ('idle', 'run') and not self.grounded:
            self._machine.jump()
            self.jump_phase, self.jump_elapsed = 'fall', 0.0

    def _update_attack(self, dt, offset, direction, push_time, start_x):
        previous = self.player.elapsed
        remaining = sum(self.player.clip.durations) - previous
        start_y = self.y
        grounded = self.grounded
        step = min(dt, max(0, remaining))
        if not grounded and self.jump_phase is None:
            self.jump_phase, self.jump_elapsed = 'fall', 0.0
        flight = self._advance_vertical(step)
        self._walk_during_attack(direction, (step if grounded else flight) - push_time)
        landed = not grounded and self.grounded
        attack_time = flight if landed else step
        self.player.update(attack_time)
        first = max(0.0, ATTACK_ACTIVE_START - previous)
        last = ATTACK_ACTIVE_END - previous
        if landed:
            last = min(last, attack_time)
        if 0 < attack_time and 0 < last and first <= min(attack_time, last) + CONTACT_EPSILON:
            vx = (self.x - start_x) / attack_time
            vy = (self.y - start_y) / flight if flight else 0.0
            self.attack_sweeps.append(AttackSweep(
                self.attack_id, self.swords[self.attack_facing], (start_x, start_y), (vx, vy),
                (offset, offset + attack_time), (offset + min(first, attack_time), offset + last)))

        if landed or remaining - step <= CONTACT_EPSILON:
            self._machine.finish()
            if self.jump_phase is not None:
                self._machine.jump()
            return dt - attack_time
        return 0.0

    def _walk_during_attack(self, direction, dt):
        if self.view_bounds is not None and direction and dt > 0:
            low, high = self._horizontal_limits()
            if low <= high:
                self._move_horizontal(min(max(self.x + direction * SPEED * dt, low), high))
            self.facing = direction

    def _update_downstrike(self, dt, offset, direction, push_time):
        x, y = self.collision_position
        elapsed = self.downstrike_elapsed
        step = min(dt, max(0.0, downstrike.DURATION - elapsed))
        flight = self._advance_vertical(step)
        if self.view_bounds is not None and direction and flight > push_time:
            self.x = self.clamped_horizontal_target(x + direction * SPEED * (flight - push_time))
            self.facing = direction
        self.downstrike_elapsed += flight
        self.player.update(flight)
        start = max(0.0, downstrike.WINDUP - elapsed)
        end = min(flight, downstrike.ACTIVE_END - elapsed)
        if start < end:
            self.attack_sweeps.append(AttackSweep(
                self.attack_id, self.down_blade, (x, y), ((self.x - x) / flight, (self.y - y) / flight),
                (offset, offset + flight), (offset + start, offset + end)))
        if self.grounded or downstrike.DURATION - self.downstrike_elapsed <= CONTACT_EPSILON:
            self._machine.end_downstrike()
            return dt - flight
        return 0.0

    def rebound_from_downstrike(self, contact_height, *, speed=downstrike.BOUNCE_SPEED):
        rise = max(0.0, contact_height - self.y)
        if rise:
            ceiling = self._blocking_contact((0, rise))
            self.y += rise if ceiling is None else rise * ceiling
        if self.state == 'downstrike':
            self._machine.end_downstrike()
        elif self.state in ('idle', 'run'):
            self._machine.jump()
        self.air_dash_used = False
        self.induction_spent = False
        self._attack_recoil_remaining = 0.0
        self._start_rebound(speed)
        self._downstrike_rise_remaining = downstrike.BOUNCE_SECONDS
        self._show_jump()
        self.downstrike_impact = True

    def _update_jump(self, dt):
        remaining, airborne_time = dt, 0.0
        while self.state == 'jump':
            if self.jump_phase in ('start', 'land'):
                if (self.jump_phase == 'land' and self.buffered_action == 'jump'
                        and self.grounded and self.view_bounds is not None):
                    self.buffered_action = None
                    self.jump_held = pico.SDLK_SPACE in self.pressed
                    self._take_off()
                    continue
                if self.jump_phase == 'land' and self.move_direction and self.view_bounds is not None:
                    side = 'right' if self.facing > 0 else 'left'
                    duration = sum(self.clips[f'jump_land_{side}'].durations)
                    self.moving_land_elapsed = self.jump_elapsed / duration * MOVING_LAND_SECONDS + remaining
                    self._finish_landing()
                    return airborne_time + remaining
                direction = 'right' if self.facing > 0 else 'left'
                duration = sum(self.clips[f'jump_{self.jump_phase}_{direction}'].durations)
                step = min(remaining, max(0, duration - self.jump_elapsed))
                self.jump_elapsed += step
                remaining = max(0.0, remaining - step)
                if duration - self.jump_elapsed > 1e-9:
                    break
                if self.jump_phase == 'land':
                    self._finish_landing()
                    break
                self._take_off()
            else:
                step = self._advance_vertical(remaining)
                airborne_time += step
                remaining = max(0.0, remaining - step)
                if self.jump_phase == 'land':
                    continue
            if remaining <= 1e-9:
                break
        return airborne_time

    def _finish_landing(self):
        self.jump_phase = None
        self._machine.end_jump()

    def _take_off(self):
        self._emit_motion('jump')
        self.rebounding = False
        self._downstrike_rise_remaining = 0.0
        self.jump_phase, self.jump_elapsed = 'rise', 0.0
        self.velocity_y = self.rise_pose_speed = JUMP_SPEED
        self._apply_jump_release()

    def _show_jump(self, player=None):
        if player is None:
            player = self.player
        direction = 'right' if self.facing > 0 else 'left'
        clip = self.clips[f'jump_{self.jump_phase}_{direction}']
        elapsed = self.jump_elapsed
        if self.jump_phase == 'rise':
            elapsed = (1 - self.velocity_y / self.rise_pose_speed) * sum(clip.durations)
        elif self.jump_phase == 'fall':
            elapsed = max(0.0, -self.velocity_y / GRAVITY)
        player.play(clip, restart=True)
        player.update(elapsed)

    def _apply_jump_release(self):
        if self.jump_held is False and self.jump_phase == 'rise':
            self.velocity_y *= JUMP_RELEASE_FACTOR
            # 속도를 줄이는 순간의 자세를 유지하고, 남은 상승에서 정점 자세에 도달한다.
            self.rise_pose_speed *= JUMP_RELEASE_FACTOR
            self.jump_held = None

    def _advance_constant_rise(self, dt):
        distance = self.velocity_y * dt
        if distance > 0:
            hit = self._blocking_contact((0, distance))
            if hit is not None:
                self.y += distance * hit
                self.velocity_y = 0.0
                return dt * hit
        self.y += distance
        return dt

    def _advance_vertical(self, dt):
        self._apply_jump_release()
        remaining = dt
        while remaining > 0 and not self.grounded:
            if self._downstrike_rise_remaining:
                step = min(remaining, self._downstrike_rise_remaining)
                remaining -= self._advance_constant_rise(step)
                self._downstrike_rise_remaining -= step
                if not self.velocity_y or self._downstrike_rise_remaining <= CONTACT_EPSILON:
                    self._downstrike_rise_remaining = self.velocity_y = 0.0
                continue
            velocity = self.velocity_y
            rising = velocity > 0
            apex = velocity / GRAVITY
            step = min(remaining, apex) if rising else remaining
            distance = velocity * step - .5 * GRAVITY * step ** 2
            hit = self._blocking_contact((0, distance))
            if hit is None:
                self.y += distance
                self.velocity_y = 0.0 if rising and step == apex else velocity - GRAVITY * step
                remaining -= step
                continue
            distance *= hit
            self.y += distance
            speed = sqrt(max(0, velocity ** 2 - 2 * GRAVITY * distance))
            # 이차식의 작은 양의 근을 유리화해 접촉 직전의 정밀도를 유지한다.
            remaining -= abs(2 * distance) / (abs(velocity) + speed) if distance else 0
            self.velocity_y = 0.0
            if not rising:
                if self.level is None:
                    self.y = float(GROUND_Y)
                self.induction_spent = False
                self.air_dash_used = False
                self.rebounding = False
                self.jump_held = None
                self.ledge_jump_remaining = 0.0
                break
        if self.jump_phase in ('rise', 'fall'):
            if self.grounded:
                self.jump_phase, self.jump_elapsed = 'land', 0.0
                self._emit_motion('land')
            else:
                self.jump_phase = 'rise' if self.velocity_y > 1e-9 else 'fall'
        return dt - max(0.0, remaining)

    def _play_dash_phase(self, phase):
        self.dash_phase = phase
        if phase == 'dash':
            self._emit_motion('dash')
        self.dash_facing = self.facing
        direction = 'right' if self.facing > 0 else 'left'
        motion = phase
        if self.dash_airborne:
            if phase.startswith('prepare_'):
                motion = 'air_prepare'
            elif phase == 'dash':
                motion = 'air_dash'
        self.player.play(self.clips[f'{motion}_{direction}'], restart=True)
        self.dash_remaining = sum(self.player.clip.durations)

    def _emit_motion(self, name):
        if self.emit_motion_fx is not None:
            self.emit_motion_fx(name, self.collision_position, self.facing)

    def _update_dash(self, dt):
        remaining = dt
        while self.state == 'dash':
            step = min(remaining, self.dash_remaining)
            if self.dash_phase != 'dash':
                self._advance_vertical(step)
            can_continue = False
            if self.view_bounds is not None:
                left, _, right, _ = self.view_bounds
                low, high = self._horizontal_limits()
                if low <= high:
                    start = min(max(self.x, low), high)
                    distance = DASH_DISTANCE / DASH_SECONDS * step if self.dash_phase == 'dash' else 0
                    self.x = start
                    self._move_horizontal(min(max(start + self.facing * distance, low), high))
                    hit = self._blocking_contact((self.facing, 0))
                    can_continue = ((self.x < high if self.facing > 0 else self.x > low)
                                    and (hit is None or hit > CONTACT_EPSILON))
                else:
                    self.x = (left + right) / 2
            self.player.update(step)
            remaining = max(0.0, remaining - step)
            self.dash_remaining = max(0.0, self.dash_remaining - step)
            if self.dash_remaining > 1e-9:
                return
            if self.dash_phase.startswith('prepare_'):
                self._play_dash_phase('dash')
            elif self.dash_phase == 'dash':
                self._play_dash_phase('recover_run' if self.move_direction == self.facing and can_continue
                                      else 'recover_idle')
            else:
                self.dash_remaining = 0.0
                self._machine.end_dash()
                # 수평 일반 이동은 다음 갱신부터지만 중력 시간은 버리지 않는다.
                if self.jump_phase is None:
                    self._advance_vertical(remaining)
                return remaining
            if remaining <= 1e-9:
                return

    def _draw(self, transform, opacity):
        frame = self.player.frame
        flip_x = (self.attack_facing if self.state in ('attack', 'downstrike') else self.facing) < 0
        link = self.arrival_link
        pose = None
        if self.downstrike_impact:
            frame = self.clips['downstrike'].frames[downstrike.IMPACT_FRAME]
            flip_x = self.attack_facing < 0
        elif self.state in ('idle', 'run', 'jump') and link is not None and link.level is not None:
            pose = self.clips['teleport-front']
            elapsed = link.elapsed / LINK_SECONDS * sum(pose.durations)
            flip_x = False
        elif self.state == 'jump' and self.jump_phase == 'rise' and self.rebounding:
            pose = self.clips['rebound']
            progress = (1 - self._downstrike_rise_remaining / downstrike.BOUNCE_SECONDS
                        if self._downstrike_rise_remaining else 1 - self.velocity_y / self.rise_pose_speed)
            elapsed = progress * sum(pose.durations)
        elif (self.state == 'dash' and self.dash_phase.startswith('recover_')
              and self.dash_remaining <= AIR_DASH_POSE_RETURN_SECONDS and self.jump_phase in ('rise', 'fall')):
            self._show_jump(self.pose_player)
            frame = self.pose_player.frame
        elif (self.state in ('idle', 'run') and self.moving_land_elapsed is not None
              and self.moving_land_elapsed < MOVING_LAND_SECONDS):
            pose = self.clips['jump_land_right']
            elapsed = self.moving_land_elapsed / MOVING_LAND_SECONDS * sum(pose.durations)
        elif self.state == 'run':
            elapsed = self.ground_motion_elapsed
            if self.sprint_exit:
                pose = self.clips['sprint']
            else:
                pose = self.clips['walk']
                first_step = sum(pose.durations[:2])
                if elapsed >= first_step:
                    elapsed -= first_step
                    pose = self.clips['run-start']
            if elapsed >= sum(pose.durations):
                elapsed -= sum(pose.durations)
                pose = self.player.clip
        if pose is not None:
            self.pose_player.play(pose, restart=True)
            self.pose_player.update(max(0.0, elapsed))
            frame = self.pose_player.frame
        width, height = frame.rect[2:]
        if self.hp == 0 or (self.state != 'hurt' and self.invulnerability_remaining > 0
                            and int(self.invulnerability_remaining / .0625) % 2 == 0):
            opacity *= .35
        x, y = self.visual_center
        position = (x, y - BODY_HEIGHT / 2)
        size = (width * DISPLAY_SCALE, height * DISPLAY_SCALE)
        draw_sprite(frame, transform, position, size, opacity, flip_x=flip_x)
        mask = getattr(frame.image, 'flash_image', None)
        if self.hp and self.state == 'hurt' and mask is not None and self.player.elapsed < HURT_FLASH_END:
            strength = HURT_FLASH_AMOUNT * min(1, (HURT_FLASH_END - self.player.elapsed)
                                               / (HURT_FLASH_END - HURT_FLASH_HOLD))
            draw_sprite(SpriteFrame(mask, frame.rect, frame.pivot), transform, position, size,
                        opacity * strength, flip_x=flip_x)
        if self.state in ('attack', 'downstrike') or self.downstrike_impact:
            downward = self.state == 'downstrike' or self.downstrike_impact
            effect = self.clips.get('down_fx' if downward else 'air_fx' if self.airborne_swing else 'ground_fx')
            if effect is not None:
                if self.downstrike_impact:
                    overlay = effect.frames[2]
                else:
                    self.pose_player.play(effect, restart=True)
                    self.pose_player.update(self.downstrike_elapsed if downward else self.player.elapsed)
                    overlay = self.pose_player.frame
                scale = (1.7 if downward else 1.3) * DISPLAY_SCALE
                dx, dy = (-5, -31) if downward else (56, 46)
                socket = (position[0] + dx * self.attack_facing * DISPLAY_SCALE,
                          position[1] + dy * DISPLAY_SCALE)
                fx_width, fx_height = overlay.rect[2:]
                draw_sprite(overlay, transform, socket, (fx_width * scale, fx_height * scale),
                            opacity, flip_x=self.attack_facing > 0)

    def render_items(self):
        if self.fan_ejection_elapsed is not None:
            if self.fan_ejection_elapsed >= FAN_EJECTION_SECONDS:
                return ()
            return (RenderItem(self._draw_fan_ejection, draw_order=2),)
        return (RenderItem(self._draw, opacity=self.spawn_opacity),)

    def _draw_fan_ejection(self, transform, opacity):
        t = self.fan_ejection_elapsed/FAN_EJECTION_SECONDS
        # 첫 반동 후 두 눈이 보이는 정면 자세를 사용한다. 전하 폭발 프레임은 재생하지 않는다.
        turning = self.fan_ejection_elapsed < .105
        frame = self.player.frame if turning else self.clips['teleport-front'].frames[0]
        scale = DISPLAY_SCALE * (1 + (FAN_EJECTION_SCALE-1)*sin(.5*pi*t))
        width, height = frame.rect[2:]
        x, y = self.collision_position
        destination = transform.bounds[1] - height*DISPLAY_SCALE*FAN_EJECTION_SCALE - 8
        fall = max(0., (t-.14)/.86)
        y += .24*BODY_HEIGHT*sin(pi*t) + (destination-y)*fall**2.6
        angle = self.facing*(20*t - 5*sin(pi*2*t))
        draw_sprite(frame, transform, (x, y), (width*scale, height*scale), opacity,
                    flip_x=turning and self.facing < 0, angle=angle)
