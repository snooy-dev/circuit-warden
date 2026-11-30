"""금속 먼지와 전원 구역 설비 몬스터."""

import json
from functools import partial
from math import inf
from pathlib import Path

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl
from game_framework import Collider, GameObject, RenderItem, SpriteFrame, SpritePlayer, draw_rect, draw_sprite
from game_framework.collision import CollisionResponse

from .character import GROUND_Y, _load_clip
from .combat_feedback import REFERENCE_SCALE


ASSETS = Path(__file__).resolve().parents[1] / 'assets' / 'enemies'
FLASH_ASSETS = ASSETS.parent / 'combat' / 'flash'
BODY_HEIGHT = 78
HURT_HALF_WIDTH = 42
SPAWN_X = 220.0
IDLE_SECONDS = .18
APPROACH_SPEED = 100
RETURN_SPEED = 65
WINDUP_RANGE = 72
WINDUP_SECONDS = .45
CHARGE_SPEED = 350
CHARGE_SECONDS = .28
RECOVER_SECONDS = .60
HIT_FLASH_AMOUNT = .85
HIT_FLASH_RISE = .01
HIT_FLASH_HOLD = .01
HIT_FLASH_DECAY = .35
HIT_REACTION_SECONDS = HIT_FLASH_RISE + HIT_FLASH_HOLD + HIT_FLASH_DECAY
HIT_RECOIL_SPEED = 15 * REFERENCE_SCALE

NEXT_STATE = {'idle': 'approach', 'windup': 'charge', 'charge': 'recover', 'recover': 'idle'}


def load_enemy_clips(images, kind='metal_dust'):
    enemy_type = ENEMY_TYPES[kind]
    path = ASSETS / ('animations.json' if kind == 'metal_dust' else 'field-enemies.json')
    try:
        animations = json.loads(path.read_text(encoding='utf-8'))
        if kind != 'metal_dust':
            animations = animations[kind]
        clips = {name: _load_clip(images, animations[name], ASSETS)
                 for name in enemy_type.CLIP_NAMES}
        for name, clip in clips.items():
            if clip.loop != (name in enemy_type.LOOP_CLIPS):
                raise ValueError(f'{name}의 반복 설정이 전투 상태와 다릅니다.')
            if not clip.loop and abs(sum(clip.durations) - enemy_type.TIMINGS[name]) > 1e-9:
                raise ValueError(f'{name} 클립 시간이 전투 시간과 다릅니다.')
        body_images = {frame.image for name, clip in clips.items() if name != 'bolt' for frame in clip.frames}
        for image in body_images:
            mask = images.load(FLASH_ASSETS / (image.path.stem + '-flash.png'))
            if (mask.width, mask.height) != (image.width, image.height):
                raise ValueError(f'{mask.path.name} 크기가 원본과 다릅니다.')
            image.flash_image = mask
    except (KeyError, TypeError, ValueError, OverflowError) as error:
        raise ValueError(f'적 애니메이션 설정 오류: {path}: {error}') from error
    if enemy_type.DRAW_SCALE == 2:
        clip_images = {frame.image for clip in clips.values() for frame in clip.frames}
        for image in clip_images | {image.flash_image for image in body_images}:
            _sdl(pico.SDL_SetTextureScaleMode(image._borrow().texture, pico.SDL_ScaleModeNearest))
    return clips


class Enemy(GameObject):
    MAX_HP = 3
    CHARGE_SPEED = CHARGE_SPEED
    HITS_WHILE_BLOCKED = True
    DRAW_SCALE = 1
    HIT_RECOIL_SECONDS = .15
    TIMINGS = {'idle': IDLE_SECONDS, 'approach': 0, 'windup': WINDUP_SECONDS,
               'charge': CHARGE_SECONDS, 'recover': RECOVER_SECONDS}
    CLIP_NAMES = tuple(TIMINGS)
    LOOP_CLIPS = ('idle', 'approach')
    body = Collider((-HURT_HALF_WIDTH, 0, HURT_HALF_WIDTH, BODY_HEIGHT), 'enemy',
                    blocks={'terrain'}, overlaps={'player', 'sword'})
    attack_body = body
    colliders = (body,)
    extra_attacks = ()

    def __init__(self, clips, *, position=(SPAWN_X, float(GROUND_Y)), x_limits=(-inf, inf), room=None):
        super().__init__()
        self.clips = clips
        self.animation = SpritePlayer(clips['idle'])
        self.x, self.y = position
        self.home_x = self.x
        self.x_limits = x_limits
        self.room = room
        self.facing = -1
        self.hp = self.MAX_HP
        self.hit_remaining = 0.0
        self._recoil_remaining = 0.0
        self._recoil_direction = (0, 0)
        self.state = 'idle'
        self.state_remaining = self.TIMINGS['idle']
        self.motion = []
        self._charge_id = 0
        self.last_hit_attack = 0
        self.last_contact_charge = None

    @property
    def frame(self):
        return self.animation.frame

    @property
    def hurt_box(self):
        return self.hurt_box_at(self.x)

    def hurt_box_at(self, x):
        return self.body.bounds_at((x, self.y))

    @property
    def collision_position(self):
        return self.x, self.y

    def take_hit(self, direction=0):
        if self.hp > 0:
            self.hp -= 1
            self.hit_remaining = HIT_REACTION_SECONDS
            if direction and not self._recoil_remaining:
                self._recoil_remaining = self.HIT_RECOIL_SECONDS
                self._recoil_direction = direction if isinstance(direction, tuple) else (direction, 0)
            if self.hp == 0:
                self.destroy()

    def update(self, dt):
        self.motion.clear()
        self.hit_remaining = max(0.0, self.hit_remaining - dt)
        target = self.level.player
        if self.room is not None and self.level.layout._visible_room() != self.room:
            if self.state in ('windup', 'charge'):
                self._wait_for_target(0)
            return
        self.animation.play(self.clips[self.state])
        elapsed = min(dt, self._recoil_remaining)
        if elapsed:
            dx, dy = self._recoil_direction
            distance = HIT_RECOIL_SPEED * elapsed
            if dy:
                self._record_vertical_recoil(elapsed, dy * distance)
            else:
                self._record_motion(0.0, elapsed, dx * distance, None)
            self._recoil_remaining -= elapsed
            dt -= elapsed
        while dt > 0:
            charge_id = None
            distance = 0.0
            if self.state == 'approach':
                step, distance, ready = self._approach(target, dt)
                if ready:
                    self.state, self.state_remaining = 'windup', self.TIMINGS['windup']
                    self._charge_id += 1
            else:
                step = min(dt, self.state_remaining)
                if self.state == 'charge':
                    distance = self.facing * self.CHARGE_SPEED * step
                    charge_id = self._charge_id
                self.state_remaining -= step
                if self.state_remaining == 0:
                    self.state = NEXT_STATE[self.state]
                    self.state_remaining = self.TIMINGS[self.state]
            if step > 0:
                self.animation.update(step)
                self._record_motion(elapsed, step, distance, charge_id)
            self.animation.play(self.clips[self.state])
            elapsed += step
            dt -= step

    def _approach(self, target, dt):
        gap = target.x - self.x
        if self.room is not None and (abs(gap) > 280 or abs(target.y - self.y) > 90):
            home_gap = self.home_x - self.x
            if abs(home_gap) <= 1e-7:
                return self._wait_for_target(dt)
            self.facing = 1 if home_gap > 0 else -1
            step = min(dt, abs(home_gap) / RETURN_SPEED)
            return step, self.facing * RETURN_SPEED * step, False
        if gap:
            self.facing = 1 if gap > 0 else -1
        time_to_windup = max(0.0, (abs(gap) - WINDUP_RANGE) / APPROACH_SPEED)
        step = min(dt, time_to_windup)
        distance = self.facing * APPROACH_SPEED * step
        if step == time_to_windup and distance:
            if abs(gap - self.horizontal_distance(distance)) > WINDUP_RANGE + 1e-9:
                return dt, self.facing * APPROACH_SPEED * dt, False
        return step, distance, step == time_to_windup

    def _wait_for_target(self, dt):
        self.state, self.state_remaining = 'idle', self.TIMINGS['idle']
        self.animation.play(self.clips['idle'])
        return dt, 0.0, False

    def horizontal_distance(self, distance):
        left, right = self.x_limits
        distance = min(right, max(left, self.x + distance)) - self.x
        contact = self.level.blocking_contact(self, self.body, (distance, 0)) if distance else None
        return distance if contact is None else distance * contact

    def _record_motion(self, elapsed, step, distance, charge_id):
        moved = self.horizontal_distance(distance) if distance else 0.0
        fraction = min(1, max(0, moved / distance)) if distance else 1
        end = elapsed + step
        travel_end = elapsed + step * fraction
        if travel_end > elapsed:
            self.motion.append(((elapsed, travel_end), self.collision_position, (moved, 0), charge_id))
        self.x += moved
        if travel_end < end:
            stationary_hit = charge_id if self.HITS_WHILE_BLOCKED else None
            self.motion.append(((travel_end, end), self.collision_position, (0, 0), stationary_hit))

    def _record_vertical_recoil(self, step, distance):
        position = self.collision_position
        contact = self.level.blocking_contact(self, self.body, (0, distance))
        fraction = 1 if contact is None else contact
        if self.room is None and distance < 0:
            # 훈련장 바닥은 워든만 막는 콜라이더를 쓴다.
            fraction = min(fraction, max(0, (self.y - GROUND_Y) / -distance))
        moved = distance * fraction
        self.y += moved
        end = step * fraction
        if end > 0:
            self.motion.append(((0, end), position, (0, moved), None))
        if end < step:
            self.motion.append(((end, step), self.collision_position, (0, 0), None))

    def _draw(self, transform, opacity):
        frame = self.frame
        size = tuple(value * self.DRAW_SCALE for value in frame.rect[2:])
        position = self.collision_position
        flip_x = self.facing < 0
        draw_sprite(frame, transform, position, size, opacity, flip_x=flip_x)
        mask = getattr(frame.image, 'flash_image', None)
        if mask is not None and 0 < self.hit_remaining < HIT_REACTION_SECONDS:
            elapsed = HIT_REACTION_SECONDS - self.hit_remaining
            strength = HIT_FLASH_AMOUNT * min(1, elapsed / HIT_FLASH_RISE, self.hit_remaining / HIT_FLASH_DECAY)
            draw_sprite(SpriteFrame(mask, frame.rect, frame.pivot), transform, position, size,
                        opacity * strength, flip_x=flip_x)

    def _room_item(self, draw, order=0):
        if self.room is not None:
            draw = partial(self.level.layout.scenery.draw_in_room, self.room, draw)
        return RenderItem(draw, order)

    def render_items(self):
        return (self._room_item(self._draw),)


class CoolingFan(Enemy):
    MAX_HP = 2
    DRAW_SCALE = 2
    HITS_WHILE_BLOCKED = False
    HIT_RECOIL_SECONDS = .25
    TIMINGS = Enemy.TIMINGS | {'windup': .48, 'charge': .46, 'recover': .64}
    body = Collider((-26, 0, 26, 38), 'enemy', blocks={'terrain'}, overlaps={'player', 'sword'})
    attack_body = body
    colliders = (body,)

    def _approach(self, target, dt):
        if abs(target.x - self.x) > 200 or abs(target.center[1] - (self.y + 19)) > 110:
            return self._wait_for_target(dt)
        reach = CHARGE_SPEED * self.TIMINGS['charge']
        left, right = self.horizontal_distance(-reach), self.horizontal_distance(reach)
        distance = right if target.x >= self.x else left
        if abs(distance) < self.body.bounds[2] - self.body.bounds[0]:
            distance = max((left, right), key=abs)
        if not distance:
            return self._wait_for_target(dt)
        self.facing = 1 if distance > 0 else -1
        self.CHARGE_SPEED = abs(distance) / self.TIMINGS['charge']
        return 0.0, 0.0, True


class LeakingCapacitor(Enemy):
    MAX_HP = 2
    CHARGE_SPEED = 0
    DRAW_SCALE = 2
    TIMINGS = Enemy.TIMINGS | {'windup': .66, 'charge': .16, 'recover': .85}
    body = Collider((-24, 0, 24, 66), 'enemy', blocks={'terrain'}, overlaps={'player', 'sword'})
    attack_body = Collider((-88, 0, 88, 52), 'enemy-pulse')
    colliders = (body,)

    def _approach(self, target, dt):
        if abs(target.x - self.x) > 142 or abs(target.y - self.y) > 70:
            return self._wait_for_target(dt)
        return 0.0, 0.0, True


class DiodeHopper(Enemy):
    MAX_HP = 2
    DRAW_SCALE = 2
    CHARGE_SPEED = 220
    TIMINGS = Enemy.TIMINGS | {'windup': .52, 'charge': .64, 'recover': .72}
    body = Collider((-26, 0, 26, 44), 'enemy', blocks={'terrain'}, overlaps={'player', 'sword'})
    attack_body = body
    colliders = (body,)
    JUMP_HEIGHT = 72

    def __init__(self, clips, **kwargs):
        super().__init__(clips, **kwargs)
        self.floor = self.y
        self._jump_time = 0.0
        self._velocity_y = 0.0
        self._jump_blocked = False
        self._landed = True

    def on_spawn(self):
        # 같은 높이로 이어진 원래 발판 안에서만 도약·귀환한다.
        spans = []
        for obj in self.level.objects:
            for collider in obj.colliders:
                if self.body.response_to(collider) != CollisionResponse.BLOCK:
                    continue
                left, _, right, top = collider.bounds_at(obj.collision_position)
                if abs(top - self.floor) < 1e-7:
                    spans.append((left, right))
        joined = []
        for left, right in sorted(spans):
            if joined and left <= joined[-1][1]:
                joined[-1] = joined[-1][0], max(right, joined[-1][1])
            else:
                joined.append((left, right))
        for left, right in joined:
            if left <= self.home_x <= right:
                low = max(self.x_limits[0], left - self.body.bounds[0])
                high = min(self.x_limits[1], right - self.body.bounds[2])
                self.x_limits = (low, high) if low <= high else (self.home_x, self.home_x)
                break

    def update(self, dt):
        if self.room is not None and self.level.layout._visible_room() != self.room:
            self.x, self.y = self.home_x, self.floor
            self._landed = True
            self._recoil_remaining = 0.0
            self._wait_for_target(0)
        super().update(dt)

    def _approach(self, target, dt):
        gap = target.x - self.x
        if abs(gap) > 240 or abs(target.y - self.floor) > 90:
            home_gap = self.home_x - self.x
            if abs(home_gap) <= 1e-7:
                return self._wait_for_target(dt)
            self.facing = 1 if home_gap > 0 else -1
            step = min(dt, abs(home_gap) / RETURN_SPEED)
            return step, self.facing * RETURN_SPEED * step, False
        if gap:
            self.facing = 1 if gap > 0 else -1
        self._jump_time = 0.0
        self._velocity_y = 4 * self.JUMP_HEIGHT / self.TIMINGS['charge']
        self._jump_blocked = False
        self._landed = False
        return 0.0, 0.0, True

    def _record_motion(self, elapsed, step, distance, charge_id):
        gravity = 8 * self.JUMP_HEIGHT / self.TIMINGS['charge'] ** 2
        if charge_id is None:
            if not self._landed or self.y <= self.floor:
                super()._record_motion(elapsed, step, distance, None)
                return
            # 높은 면에서 귀환할 때 지지면을 벗어나면 원래 바닥까지 낙하한다.
            remaining = step
            while remaining > 1e-9:
                span = min(remaining, 1 / 120)
                position = self.collision_position
                dx = self.horizontal_distance(distance * span / step)
                self.x += dx
                dy = max(self.floor - self.y, self._velocity_y * span - gravity * span * span / 2)
                contact = self.level.blocking_contact(self, self.body, (0, dy)) if dy else None
                dy *= 1 if contact is None else contact
                self.y += dy
                self._velocity_y = 0 if contact is not None or self.y <= self.floor else self._velocity_y - gravity * span
                self.motion.append(((elapsed, elapsed + span), position, (dx, dy), None))
                elapsed += span
                remaining -= span
            return
        remaining = step
        while remaining > 1e-9:
            span = min(remaining, 1 / 120)
            position = self.collision_position
            if self._landed:
                self.motion.append(((elapsed, elapsed + span), position, (0, 0), None))
            else:
                dx = 0 if self._jump_blocked else self.facing * self.CHARGE_SPEED * span
                left, right = self.x_limits
                bounded = min(right, max(left, self.x + dx)) - self.x
                if abs(bounded - dx) > 1e-9:
                    self._jump_blocked = True
                dy = self._velocity_y * span - gravity * span * span / 2
                if self._jump_time + span >= self.TIMINGS['charge'] - 1e-9:
                    dy = self.floor - self.y
                self._velocity_y -= gravity * span
                contact = self.level.blocking_contact(self, self.body, (bounded, dy))
                fraction = 1 if contact is None else contact
                moved = bounded * fraction, dy * fraction
                self.x += moved[0]
                self.y += moved[1]
                travel_end = elapsed + span * fraction
                if travel_end > elapsed:
                    self.motion.append(((elapsed, travel_end), position, moved, charge_id))
                if contact is not None:
                    if bounded and self.level.blocking_contact(self, self.body, (bounded, 0)) is not None:
                        self._jump_blocked = True
                    if dy and self.level.blocking_contact(self, self.body, (0, dy)) is not None:
                        self._velocity_y = min(0, self._velocity_y) if dy > 0 else 0
                        self._landed = dy < 0
                    if travel_end < elapsed + span:
                        self.motion.append(((travel_end, elapsed + span), self.collision_position,
                                            (0, 0), None if self._landed else charge_id))
                self._jump_time += span
                if self._jump_time >= self.TIMINGS['charge'] - 1e-9:
                    self._landed = True
            elapsed += span
            remaining -= span


class CoilSentry(Enemy):
    MAX_HP = 3
    DRAW_SCALE = 2
    CHARGE_SPEED = 0
    TIMINGS = Enemy.TIMINGS | {'windup': .80, 'charge': 1.00, 'recover': .90}
    CLIP_NAMES = (*TIMINGS, 'bolt')
    LOOP_CLIPS = (*Enemy.LOOP_CLIPS, 'bolt')
    body = Collider((-23, 0, 23, 72), 'enemy', blocks={'terrain'}, overlaps={'player', 'sword'})
    attack_body = body
    colliders = (body,)
    bolt_box = Collider((-10, -8, 10, 8), 'enemy-bolt')
    BOLT_SPEED = 330

    def __init__(self, clips, **kwargs):
        super().__init__(clips, **kwargs)
        self.extra_attacks = []
        self.bolt = None
        self._bolt_charge = None
        self.bolt_animation = SpritePlayer(clips['bolt'])

    def take_hit(self, direction=0):
        super().take_hit()

    def update(self, dt):
        self.extra_attacks.clear()
        super().update(dt)
        if self.state != 'charge' or self.last_contact_charge == self._charge_id:
            self.bolt = None

    def _approach(self, target, dt):
        gap = target.x - self.x
        if abs(gap) > 360 or abs(target.y - self.y) > 80:
            return self._wait_for_target(dt)
        if gap:
            self.facing = 1 if gap > 0 else -1
        return 0.0, 0.0, True

    def _record_motion(self, elapsed, step, distance, charge_id):
        self.motion.append(((elapsed, elapsed + step), self.collision_position, (0, 0), None))
        if charge_id is None:
            self.bolt = None
            return
        if self._bolt_charge != charge_id:
            self._bolt_charge = charge_id
            self.bolt = self.x, self.y + 36
            self.bolt_animation.play(self.clips['bolt'], restart=True)
        if self.bolt is None or self.last_contact_charge == charge_id:
            return
        x, y = self.bolt
        distance = self.facing * self.BOLT_SPEED * step
        if self.room is not None:
            left, _, right, _ = self.level.layout.rooms[self.room]
            distance = min(right - 10, max(left + 10, x + distance)) - x
        # 지형은 enemy 레이어를 막는다. 탄의 현재 위치만큼 로컬 판정을 옮겨 조회한다.
        offset_x, offset_y = x - self.x, y - self.y
        probe = Collider((offset_x - 10, offset_y - 8, offset_x + 10, offset_y + 8),
                         'enemy', blocks={'terrain'})
        contact = self.level.blocking_contact(self, probe, (distance, 0))
        moved = distance if contact is None else distance * contact
        if moved:
            self.extra_attacks.append((self.bolt_box, ((elapsed, elapsed + abs(moved) / self.BOLT_SPEED),
                                                      (x, y), (moved, 0), charge_id)))
        self.bolt = (x + moved, y) if contact is None and abs(moved) >= self.BOLT_SPEED * step - 1e-9 else None
        self.bolt_animation.update(step)

    def _draw(self, transform, opacity):
        super()._draw(transform, opacity)
        if self.bolt is not None and self.last_contact_charge != self._charge_id:
            frame = self.bolt_animation.frame
            width, height = frame.rect[2:]
            draw_sprite(frame, transform, self.bolt, (width * 2, height * 2), opacity,
                        flip_x=self.facing < 0)


class PowerAssembly(Enemy):
    MAX_HP = 8
    DRAW_SCALE = 2
    CHARGE_SPEED = 0
    TIMINGS = {'idle': .36, 'lash_windup': .58, 'lash': .18, 'shot_windup': .72, 'shot': 1.12,
               'jump_windup': .64, 'leap': .70, 'slam': .20, 'recover': .96}
    CLIP_NAMES = (*TIMINGS, 'bolt')
    LOOP_CLIPS = ('idle', 'bolt')
    NEXT = {'lash_windup': 'lash', 'shot_windup': 'shot', 'jump_windup': 'leap', 'leap': 'slam',
            'lash': 'recover', 'shot': 'recover', 'slam': 'recover', 'recover': 'idle'}
    body = Collider((-64, 0, 64, 136), 'enemy', blocks={'terrain'}, overlaps={'player', 'sword'})
    attack_body = body
    colliders = (body,)
    lash_boxes = {-1: Collider((-164, 6, -36, 96), 'boss-lash'),
                  1: Collider((36, 6, 164, 96), 'boss-lash')}
    slam_box = Collider((-146, 0, 146, 54), 'boss-slam')
    bolt_box = Collider((-12, -10, 12, 10), 'boss-bolt')

    def __init__(self, clips, *, position, x_limits, room):
        super().__init__(clips, position=position, x_limits=x_limits, room=room)
        self.floor = self.y
        self.extra_attacks = []
        self.landing = self.leap_start = self.x
        self.bolt = None
        self.bolt_animation = SpritePlayer(clips['bolt'])

    def take_hit(self, direction=0):
        super().take_hit()

    def update(self, dt):
        self.motion.clear()
        self.extra_attacks.clear()
        self.hit_remaining = max(0.0, self.hit_remaining - dt)
        target = self.level.player
        if self.level.layout._visible_room() != self.room:
            if self.state != 'idle':
                self.y = self.floor
                self.bolt = None
                self._set_state('idle')
            return
        elapsed = 0.0
        while elapsed + 1e-9 < dt:
            step = min(dt - elapsed, self.state_remaining)
            if self.state == 'leap':
                step = min(step, 1 / 60)
            self._advance(elapsed, step)
            elapsed += step
            self.state_remaining -= step
            if self.state_remaining > 1e-9:
                continue
            if self.state == 'idle':
                gap = target.x - self.x
                if abs(gap) <= 540:
                    self._choose_attack(target, gap)
                else:
                    self.state_remaining = self.TIMINGS['idle']
            else:
                self._set_state(self.NEXT[self.state])

    def _set_state(self, state):
        self.state = state
        self.state_remaining = self.TIMINGS[state]
        self.animation.play(self.clips[state], restart=True)
        if state == 'shot':
            self.bolt = self.x + 70 * self.facing, self.y + 44
            self.bolt_animation.play(self.clips['bolt'], restart=True)
        elif state == 'recover':
            self.bolt = None

    def _choose_attack(self, target, gap):
        if gap:
            self.facing = 1 if gap > 0 else -1
        self._charge_id += 1
        if self._charge_id % 3 == 0:
            self.leap_start = self.x
            left, right = self.x_limits
            self.landing = min(right, max(left, target.x + self.facing * 40))
            self._set_state('jump_windup')
        else:
            self._set_state('lash_windup' if abs(gap) <= 170 else 'shot_windup')

    def _advance(self, elapsed, step):
        times = elapsed, elapsed + step
        x, y = self.collision_position
        if self.state == 'leap':
            phase = 1 - max(0, self.state_remaining - step) / self.TIMINGS['leap']
            self.x = self.leap_start + phase * (self.landing - self.leap_start)
            self.y = self.floor + 760 * phase * (1 - phase)
        delta = self.x - x, self.y - y
        self.motion.append((times, (x, y), delta, None))
        self.animation.update(step)
        if self.state == 'lash':
            self.extra_attacks.append((self.lash_boxes[self.facing], (times, (x, y), delta, self._charge_id)))
        elif self.state == 'slam':
            self.extra_attacks.append((self.slam_box, (times, (x, y), delta, self._charge_id)))
        elif self.bolt is not None:
            self._advance_bolt(elapsed, step)

    def _advance_bolt(self, elapsed, step):
        x, y = self.bolt
        layout = self.level.layout
        left, _, right, _ = layout.rooms[self.room]
        gate_left, _, gate_right, _ = layout.boss_gate
        if gate_left <= left < gate_right:
            left = gate_right
        elif gate_left < right <= gate_right:
            right = gate_left
        speed = self.facing * 430
        distance = min(right - 12, max(left + 12, x + speed * step)) - x
        if distance and self._charge_id != self.last_contact_charge:
            ids = self._charge_id
            self.extra_attacks.append((self.bolt_box, ((elapsed, elapsed + distance / speed),
                                                      (x, y), (distance, 0), ids)))
        next_x = x + distance
        self.bolt = (next_x, y) if left + 12 < next_x < right - 12 else None
        self.bolt_animation.update(step)

    def _draw(self, transform, opacity):
        super()._draw(transform, opacity)
        if self.bolt is not None and self.last_contact_charge != self._charge_id:
            frame = self.bolt_animation.frame
            width, height = frame.rect[2:]
            draw_sprite(frame, transform, self.bolt, (width * 2, height * 2), opacity,
                        flip_x=self.facing < 0)

    def _draw_warning(self, transform, opacity):
        if self.state in ('jump_windup', 'leap', 'slam'):
            left, right = self.landing - 146, self.landing + 146
            color = (255, 202, 114) if self.state == 'slam' else (231, 101, 64)
        elif self.state in ('lash_windup', 'lash'):
            left, _, right, _ = self.lash_boxes[self.facing].bounds_at(self.collision_position)
            color = (255, 217, 130) if self.state == 'lash' else (194, 116, 58)
        else:
            return
        for x in range(round(left), round(right), 18):
            draw_rect(transform, (x, self.floor + 3, min(x + 11, right), self.floor + 7), color, opacity)
        for x in (left, right - 4):
            draw_rect(transform, (x, self.floor + 3, x + 4, self.floor + 15), color, opacity)

    def render_items(self):
        return (self._room_item(self._draw_warning, -1), *super().render_items())


ENEMY_TYPES = {'metal_dust': Enemy, 'cooling_fan': CoolingFan, 'leaking_capacitor': LeakingCapacitor,
               'diode_hopper': DiodeHopper, 'coil_sentry': CoilSentry,
               'power_assembly': PowerAssembly}
