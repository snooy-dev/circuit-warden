"""금속 먼지와 전원 구역 설비 몬스터."""

import json
from bisect import bisect_right
from functools import partial
from math import inf, isfinite
from pathlib import Path

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl
from game_framework import Collider, GameObject, RenderItem, SpriteFrame, SpritePlayer, draw_sprite
from game_framework.collision import CollisionResponse

from .character import BODY_HEIGHT as PLAYER_BODY_HEIGHT, GROUND_Y, _load_clip
from .combat_feedback import REFERENCE_SCALE
from .enemy_effects import draw_enemy_effects, load_enemy_effects


ASSETS = Path(__file__).resolve().parents[1] / 'assets' / 'enemies'
FLASH_ASSETS = ASSETS.parent / 'combat' / 'flash'
BODY_HEIGHT = 62
HURT_HALF_WIDTH = 34
SPAWN_X = 220.0
IDLE_SECONDS = .18
APPROACH_SPEED = 100
RETURN_SPEED = 65
PATROL_SPEED = 40
TURN_SECONDS = .18
PERCEPTION_SECONDS = 1 / 120
MOVEMENT_CLIPS = {'patrol': 'approach', 'return': 'approach', 'turn': 'idle'}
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


def _frame_at(clip, elapsed):
    index = bisect_right(clip._ends, max(0., elapsed) + clip._epsilon)
    return clip.frames[min(index, len(clip.frames) - 1)]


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
            state = enemy_type.CLIP_STATES.get(name, name)
            if not clip.loop and abs(sum(clip.durations) - enemy_type.TIMINGS[state]) > 1e-9:
                raise ValueError(f'{name} 클립 시간이 전투 시간과 다릅니다.')
        body_images = {frame.image for name, clip in clips.items() if name != 'bolt' for frame in clip.frames}
        for image in body_images:
            mask = images.load(FLASH_ASSETS / (image.path.stem + '-flash.png'))
            if (mask.width, mask.height) != (image.width, image.height):
                raise ValueError(f'{mask.path.name} 크기가 원본과 다릅니다.')
            image.flash_image = mask
    except (KeyError, TypeError, ValueError, OverflowError) as error:
        raise ValueError(f'적 애니메이션 설정 오류: {path}: {error}') from error
    if enemy_type.DRAW_SCALE >= 2:
        clip_images = {frame.image for clip in clips.values() for frame in clip.frames}
        for image in clip_images | {image.flash_image for image in body_images}:
            _sdl(pico.SDL_SetTextureScaleMode(image._borrow().texture, pico.SDL_ScaleModeNearest))
    if not hasattr(images, 'enemy_combat_effects'):
        images.enemy_combat_effects = load_enemy_effects(images)
    clips['idle'].frames[0].image.enemy_combat_effects = images.enemy_combat_effects
    return clips


class Enemy(GameObject):
    CLIP_STATES = {}
    PATROLS = True
    MAX_HP = 2
    CHARGE_SPEED = CHARGE_SPEED
    HITS_WHILE_BLOCKED = True
    DRAW_SCALE = 2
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
        self.combat_effects = getattr(clips['idle'].frames[0].image, 'enemy_combat_effects', {})
        self.kind = next((kind for kind, cls in ENEMY_TYPES.items() if type(self) is cls), 'metal_dust')
        self.x, self.y = position
        self.home_x = self.x
        self.x_limits = x_limits
        self._patrol_enabled = room is not None and all(map(isfinite, x_limits))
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
        self._engaged = False
        self._turn_facing = self.facing
        self._turn_resume = 'approach'
        self._decision_remaining = 0.0
        self._decision_speed = 0.0

    def on_spawn(self):
        if self.PATROLS:
            self._limit_to_support()

    def _limit_to_support(self):
        # 같은 높이로 이어진 원래 발판 안에서 순찰·도약·귀환한다.
        spans = []
        for obj in self.level.objects:
            for collider in obj.colliders:
                if collider.layer != 'terrain':
                    continue
                left, _, right, top = collider.bounds_at(obj.collision_position)
                if abs(top - self.y) < 1e-7:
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
        else:
            self.x_limits = (self.home_x, self.home_x)

    @property
    def frame(self):
        return self.animation.frame

    @property
    def state_elapsed(self):
        return max(0., self.TIMINGS.get(self.state, 0.) - self.state_remaining)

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
            self._decision_remaining = 0.0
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
            self._engaged = False
            self._decision_remaining = 0.0
            self._recoil_remaining = 0.0
            self._turn_facing = self.facing
            self._turn_resume = 'approach'
            self._wait_for_target()
            return
        self.animation.play(self.clips[MOVEMENT_CLIPS.get(self.state, self.state)])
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
            if self.state in ('approach', 'patrol', 'return'):
                step, distance, ready = self._advance_movement(target, dt)
                if ready:
                    self.state, self.state_remaining = 'windup', self.TIMINGS['windup']
                    self._charge_id += 1
            else:
                self._decision_remaining = 0.0
                step = min(dt, self.state_remaining)
                if self.state == 'charge':
                    distance = self.facing * self.CHARGE_SPEED * step
                    charge_id = self._charge_id
                self.state_remaining -= step
                if self.state_remaining == 0:
                    if self.state == 'turn':
                        self.facing = self._turn_facing
                        self.state, self.state_remaining = self._turn_resume, 0.0
                    else:
                        self.state = NEXT_STATE[self.state]
                        self.state_remaining = self.TIMINGS[self.state]
            if step > 0:
                self.animation.update(step)
                self._record_motion(elapsed, step, distance, charge_id)
            self.animation.play(self.clips[MOVEMENT_CLIPS.get(self.state, self.state)])
            elapsed += step
            dt -= step

    def _advance_movement(self, target, dt):
        # 판단 주기의 잔여 시간을 보존해 호출 프레임 길이가 감지 시점을 바꾸지 않게 한다.
        if self._decision_remaining <= 1e-9:
            span, distance, ready = self._approach(target, PERCEPTION_SECONDS)
            if span <= 1e-9:
                return 0.0, 0.0, ready
            self._decision_remaining = span
            self._decision_speed = distance / span
        step = min(dt, self._decision_remaining)
        self._decision_remaining = max(0.0, self._decision_remaining - step)
        return step, self._decision_speed * step, False

    def _can_see(self, target):
        target_y = getattr(target, 'center', (target.x, target.y + PLAYER_BODY_HEIGHT / 2))[1]
        height = (self.body.bounds[1] + self.body.bounds[3]) / 2
        probe = Collider((-.5, height - .5, .5, height + .5), 'enemy', blocks={'terrain'})
        movement = target.x - self.x, target_y - self.y - height
        if self.level.collision_overlaps(self, probe, response=CollisionResponse.BLOCK):
            return False
        return self.level.blocking_contact(self, probe, movement) is None

    def _turn_to(self, facing, resume):
        if facing == self.facing:
            return False
        self._turn_facing, self._turn_resume = facing, resume
        self.state, self.state_remaining = 'turn', TURN_SECONDS
        return True

    def _approach(self, target, dt):
        gap = target.x - self.x
        detected = abs(gap) <= 280 + 1e-9 and abs(target.y - self.y) <= 90 and self._can_see(target)
        if not detected:
            returning = (self._engaged or self.state == 'return'
                         or (self.state != 'patrol' and abs(self.home_x - self.x) > 1e-7))
            self._engaged = False
            if returning:
                self.state = 'return'
                home_gap = self.home_x - self.x
                if abs(home_gap) <= 1e-7:
                    return self._wait_for_target()
                direction = 1 if home_gap > 0 else -1
                if self._turn_to(direction, 'return'):
                    return 0.0, 0.0, False
                step = min(self._detection_step(target, dt, direction * RETURN_SPEED),
                           abs(home_gap) / RETURN_SPEED)
                distance = direction * RETURN_SPEED * step
                if abs(self.horizontal_distance(distance)) < 1e-9:
                    return self._wait_for_target()
                return step, distance, False
            return self._patrol(target, dt)
        direction = (1 if gap > 0 else -1) if gap else self.facing
        if not self._engaged:
            self.facing = direction
            self._engaged = True
        elif self._turn_to(direction, 'approach'):
            return 0.0, 0.0, False
        self.state = 'approach'
        time_to_windup = max(0.0, (abs(gap) - WINDUP_RANGE) / APPROACH_SPEED)
        step = min(dt, time_to_windup)
        distance = self.facing * APPROACH_SPEED * step
        if step == time_to_windup and distance:
            if abs(gap - self.horizontal_distance(distance)) > WINDUP_RANGE + 1e-9:
                return dt, self.facing * APPROACH_SPEED * dt, False
        return step, distance, time_to_windup <= 1e-9

    def _detection_step(self, target, dt, velocity):
        gap = target.x - self.x
        if gap * velocity > 0 and abs(gap) > 280 + 1e-9 and abs(target.y - self.y) <= 90:
            return min(dt, (abs(gap) - 280) / abs(velocity))
        return dt

    def _patrol(self, target, dt):
        left, right = self.x_limits
        if self.room is None or not self._patrol_enabled or right - left < 1e-7:
            return self._wait_for_target()
        self.state = 'patrol'
        dt = self._detection_step(target, dt, self.facing * PATROL_SPEED)
        requested = self.facing * PATROL_SPEED * dt
        distance = self.horizontal_distance(requested)
        if abs(requested - distance) <= 1e-9:
            return dt, distance, False
        if abs(distance) < 1e-9:
            self._turn_to(-self.facing, 'patrol')
            return 0.0, 0.0, False
        # 경계까지 이동한 시간만 소비해 긴 갱신에서도 정지·전환 시간을 보존한다.
        return min(dt, abs(distance) / PATROL_SPEED), distance, False

    def _wait_for_target(self):
        self.state, self.state_remaining = 'idle', self.TIMINGS['idle']
        self.animation.play(self.clips['idle'])
        return 0.0, 0.0, False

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
        width, height = frame.rect[2:]
        size = width * self.DRAW_SCALE, height * self.DRAW_SCALE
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

    BODY_DRAW_ORDER = 0

    def render_items(self):
        body = self._room_item(self._draw, self.BODY_DRAW_ORDER)
        if not self.combat_effects:
            return (body,)
        def effect(layer, transform, opacity):
            draw_enemy_effects(self, self.combat_effects, transform, opacity, layer, self.kind)
        return (self._room_item(partial(effect, 'back'), -1), body,
                self._room_item(partial(effect, 'front'), 1))


class CoolingFan(Enemy):
    PATROLS = False
    MAX_HP = 2
    DRAW_SCALE = 2
    HITS_WHILE_BLOCKED = False
    HIT_RECOIL_SECONDS = .25
    FLIGHT_SPEED = 400
    TIMINGS = Enemy.TIMINGS | {'windup': .48, 'charge': .46, 'recover': .72}
    body = Collider((-39, 0, 39, 57), 'enemy', blocks={'terrain'}, overlaps={'player', 'sword'})
    attack_body = body
    colliders = (body,)

    def _approach(self, target, dt):
        if (abs(target.x - self.x) > 200 or abs(target.center[1] - (self.y + 28.5)) > 110
                or not self._can_see(target)):
            return self._wait_for_target()
        reach = self.FLIGHT_SPEED * self.TIMINGS['charge']
        left, right = self.horizontal_distance(-reach), self.horizontal_distance(reach)
        distance = right if target.x >= self.x else left
        if abs(distance) < self.body.bounds[2] - self.body.bounds[0]:
            return self._wait_for_target()
        if not distance:
            return self._wait_for_target()
        self.facing = 1 if distance > 0 else -1
        self.CHARGE_SPEED = abs(distance) / self.TIMINGS['charge']
        return 0.0, 0.0, True


class LeakingCapacitor(Enemy):
    PATROLS = False
    MAX_HP = 3
    CHARGE_SPEED = 0
    DRAW_SCALE = 2
    TIMINGS = Enemy.TIMINGS | {'windup': .72, 'charge': .16, 'recover': 1.00}
    body = Collider((-36, 0, 36, 99), 'enemy', blocks={'terrain'}, overlaps={'player', 'sword'})
    attack_body = Collider((-132, 0, 132, 78), 'enemy-pulse')
    colliders = (body,)

    def _approach(self, target, dt):
        if abs(target.x - self.x) > 186 or abs(target.y - self.y) > 70 or not self._can_see(target):
            return self._wait_for_target()
        return 0.0, 0.0, True


class DiodeHopper(Enemy):
    PATROLS = False
    MAX_HP = 3
    DRAW_SCALE = 2
    CHARGE_SPEED = 220
    TIMINGS = Enemy.TIMINGS | {'windup': .56, 'charge': .64, 'recover': .80}
    body = Collider((-39, 0, 39, 66), 'enemy', blocks={'terrain'}, overlaps={'player', 'sword'})
    attack_body = body
    colliders = (body,)
    JUMP_HEIGHT = 72

    def __init__(self, clips, **kwargs):
        super().__init__(clips, **kwargs)
        self.floor = self.y
        self.takeoff = self.collision_position
        self._jump_time = 0.0
        self._velocity_y = 0.0
        self._jump_blocked = False
        self._ceiling_blocked = False
        self._landed = True

    def on_spawn(self):
        self._limit_to_support()

    @property
    def frame(self):
        if self.state == 'charge' and self._ceiling_blocked and not self._landed:
            return self.clips['charge'].frames[0]
        if self._landed and self.state in ('charge', 'recover'):
            age = self.state_elapsed - self._jump_time
            if self.state == 'recover':
                age += self.TIMINGS['charge']
            return _frame_at(self.clips['recover'], age)
        return super().frame

    def update(self, dt):
        if self.room is not None and self.level.layout._visible_room() != self.room:
            self.x, self.y = self.home_x, self.floor
            self._landed = True
            self._recoil_remaining = 0.0
            self._wait_for_target()
        super().update(dt)

    def _approach(self, target, dt):
        gap = target.x - self.x
        if abs(gap) > 240 or abs(target.y - self.floor) > 90 or not self._can_see(target):
            home_gap = self.home_x - self.x
            if abs(home_gap) <= 1e-7:
                return self._wait_for_target()
            self.facing = 1 if home_gap > 0 else -1
            step = min(dt, abs(home_gap) / RETURN_SPEED)
            return step, self.facing * RETURN_SPEED * step, False
        if gap:
            self.facing = 1 if gap > 0 else -1
        self.takeoff = self.collision_position
        self.CHARGE_SPEED = min(type(self).CHARGE_SPEED, abs(gap) / self.TIMINGS['charge'])
        self._jump_time = 0.0
        self._velocity_y = 4 * self.JUMP_HEIGHT / self.TIMINGS['charge']
        self._jump_blocked = False
        self._ceiling_blocked = False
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
                        self._ceiling_blocked = self._ceiling_blocked or dy > 0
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


class VolleyEnemy(Enemy):
    """같은 예고에서 나온 여러 탄은 하나의 공격 ID와 피격 이력을 공유한다."""

    SHOT_INTERVAL = .32
    MUZZLE_OFFSET = 0
    BOLT_HEIGHTS = (36, 36)

    def __init__(self, clips, **kwargs):
        super().__init__(clips, **kwargs)
        self.extra_attacks = []
        self.bolts = []
        self._volley_time = 0.
        self._shots_fired = 0
        self.bolt_animation = SpritePlayer(clips['bolt'])

    @property
    def volley_clip(self):
        return self.clips[self.VOLLEY_STATE]

    @property
    def frame(self):
        if self.state == self.VOLLEY_STATE and self._shots_fired:
            age = max(0., self.state_elapsed - (self._shots_fired - 1) * self.SHOT_INTERVAL)
            return _frame_at(self.volley_clip, age)
        return super().frame

    @property
    def bolt(self):
        return self.bolts[0] if self.bolts else None

    def take_hit(self, direction=0):
        super().take_hit()
        if self.hp == 0:
            self.bolts.clear()
            self.extra_attacks.clear()

    def _start_volley(self):
        self._volley_time = 0.
        self._shots_fired = 1
        self.bolts = [self._muzzle(0)]
        self.bolt_animation.play(self.clips['bolt'], restart=True)

    def _muzzle(self, index):
        return self.x + self.MUZZLE_OFFSET * self.facing, self.y + self.BOLT_HEIGHTS[index]

    def _projectile_limits(self):
        if self.room is None:
            return -inf, inf
        left, _, right, _ = self.level.layout.rooms[self.room]
        return left, right

    def _move_projectile(self, position, velocity, box, elapsed, step):
        x, y = position
        left, right = self._projectile_limits()
        requested = velocity * step
        low, bottom, high, top = box.bounds
        if x + low < left or x + high > right:
            return None
        distance = min(right - high, max(left - low, x + requested)) - x
        ox, oy = x - self.x, y - self.y
        probe = Collider((ox + low, oy + bottom, ox + high, oy + top), 'enemy', blocks={'terrain'})
        if self.level.collision_overlaps(self, probe, response=CollisionResponse.BLOCK):
            return None
        contact = self.level.blocking_contact(self, probe, (distance, 0)) if distance else None
        moved = distance if contact is None else distance * contact
        if moved:
            times = elapsed, elapsed + moved / velocity
            self.extra_attacks.append((box, (times, position, (moved, 0.), self._charge_id)))
        if contact is None and abs(moved - requested) <= 1e-9:
            return x + moved, y
        return None

    def _advance_bolt(self, elapsed, step):
        if self.last_contact_charge == self._charge_id:
            self.bolts.clear()
            return
        end = self._volley_time + step
        pending = [(position, 0.) for position in self.bolts]
        while self._shots_fired < self.shot_count:
            fire_at = self._shots_fired * self.SHOT_INTERVAL
            if fire_at > end + 1e-9:
                break
            pending.append((self._muzzle(self._shots_fired), min(step, max(0., fire_at - self._volley_time))))
            self._shots_fired += 1
        self._volley_time = end
        self.bolts = []
        for position, delay in pending:
            result = self._move_projectile(position, self.facing * self.BOLT_SPEED, self.bolt_box,
                                           elapsed + delay, step - delay)
            if result is not None:
                self.bolts.append(result)
        self.bolt_animation.update(step)

    def _draw(self, transform, opacity):
        super()._draw(transform, opacity)
        if not self.combat_effects and self.last_contact_charge != self._charge_id:
            frame = self.bolt_animation.frame
            size = tuple(value * self.DRAW_SCALE for value in frame.rect[2:])
            for position in self.bolts:
                draw_sprite(frame, transform, position, size, opacity, flip_x=self.facing < 0)


class CoilSentry(VolleyEnemy):
    VOLLEY_STATE = 'charge'
    PATROLS = False
    MAX_HP = 3
    DRAW_SCALE = 2
    CHARGE_SPEED = 0
    TIMINGS = Enemy.TIMINGS | {'windup': .80, 'charge': 1.32, 'recover': .90}
    CLIP_NAMES = (*TIMINGS, 'bolt')
    LOOP_CLIPS = (*Enemy.LOOP_CLIPS, 'bolt')
    body = Collider((-23, 0, 23, 72), 'enemy', blocks={'terrain'}, overlaps={'player', 'sword'})
    attack_body = body
    colliders = (body,)
    bolt_box = Collider((-10, -8, 10, 8), 'enemy-bolt')
    BOLT_SPEED = 330
    shot_count = 2

    def __init__(self, clips, **kwargs):
        super().__init__(clips, **kwargs)
        self._bolt_charge = None

    def update(self, dt):
        self.extra_attacks.clear()
        super().update(dt)
        if self.state != 'charge' or self.last_contact_charge == self._charge_id:
            self.bolts.clear()

    def _approach(self, target, dt):
        gap = target.x - self.x
        if abs(gap) > 360 or abs(target.y - self.y) > 80 or not self._can_see(target):
            return self._wait_for_target()
        probe = Collider((-10, 28, 10, 44), 'enemy', blocks={'terrain'})
        if (self.level.collision_overlaps(self, probe, response=CollisionResponse.BLOCK)
                or self.level.blocking_contact(self, probe, (gap, 0)) is not None):
            return self._wait_for_target()
        if gap:
            self.facing = 1 if gap > 0 else -1
        return 0.0, 0.0, True

    def _record_motion(self, elapsed, step, distance, charge_id):
        self.motion.append(((elapsed, elapsed + step), self.collision_position, (0, 0), None))
        if charge_id is None:
            self.bolts.clear()
            return
        if self._bolt_charge != charge_id:
            self._bolt_charge = charge_id
            self._start_volley()
        self._advance_bolt(elapsed, step)


class PowerAssembly(VolleyEnemy):
    VOLLEY_STATE = 'shot'
    BODY_DRAW_ORDER = -1
    PATROLS = False
    MAX_HP = 24
    DRAW_SCALE = 2
    CHARGE_SPEED = 0
    TIMINGS = {'idle': .36, 'intro': 1., 'lash_windup': .68, 'lash': .20, 'shot_windup': .72,
               'shot': 2.20, 'jump_windup': .64, 'leap': .70, 'slam': .20, 'recover': .90,
               'overload': 1.10, 'surge_windup': .85, 'surge': 1.35, 'stagger': 1.05}
    CLIP_STATES = {'lash_recover': 'recover', 'shot_recover': 'recover',
                   'shot_high': 'shot', 'shot_high_windup': 'shot_windup'}
    CLIP_NAMES = (*TIMINGS, *CLIP_STATES, 'bolt')
    LOOP_CLIPS = ('idle', 'bolt')
    NEXT = {'lash_windup': 'lash', 'shot_windup': 'shot', 'jump_windup': 'leap', 'leap': 'slam',
            'surge_windup': 'surge', 'surge': 'stagger', 'stagger': 'idle',
            'lash': 'recover', 'shot': 'recover', 'slam': 'recover', 'recover': 'idle'}
    body = Collider((-128, 0, 128, 272), 'enemy', blocks={'terrain'}, overlaps={'player', 'sword'})
    attack_body = body
    colliders = (body,)
    lash_boxes = {-1: Collider((-328, 12, -72, 120), 'boss-lash'),
                  1: Collider((72, 12, 328, 120), 'boss-lash')}
    slam_box = Collider((-292, 0, 292, 108), 'boss-slam')
    bolt_box = Collider((-24, -20, 24, 20), 'boss-bolt')
    wave_box = Collider((-16, 0, 16, 48), 'boss-wave')
    MUZZLE_OFFSET = 140
    SHOT_INTERVAL = .52
    BOLT_SPEED = 430
    BOLT_HEIGHTS = (88, 152)

    def __init__(self, clips, *, position, x_limits, room):
        super().__init__(clips, position=position, x_limits=x_limits, room=room)
        self.floor = self.y
        self.landing = self.leap_start = self.x
        self.phase = 1
        self.waves = []
        self.fx_events = []
        self._introduced = False
        self._first_attack = 'lash_windup'

    @property
    def shot_count(self):
        return self.phase + 1

    def _muzzle(self, index):
        # 과부하에서는 같은 두 총구 중 높은 쪽에서 교대로 시작한다.
        return super()._muzzle((index + self.phase - 1) % len(self.BOLT_HEIGHTS))

    def _shot_clip_name(self, index):
        _, muzzle_y = self._muzzle(index)
        return 'shot_high' if muzzle_y == self.y + self.BOLT_HEIGHTS[1] else 'shot'

    @property
    def volley_clip(self):
        return self.clips[self._shot_clip_name(max(0, self._shots_fired - 1))]

    @property
    def wave_speed(self):
        return 320 if self.phase == 2 else 290

    def take_hit(self, direction=0):
        super().take_hit()
        if self.hp == 0:
            self.waves.clear()

    def _projectile_limits(self):
        left, right = super()._projectile_limits()
        gate_left, _, gate_right, _ = self.level.layout.boss_gate
        if gate_left <= left < gate_right:
            left = gate_right
        elif gate_left < right <= gate_right:
            right = gate_left
        return left, right

    def update(self, dt):
        self.motion.clear()
        self.extra_attacks.clear()
        self.fx_events.clear()
        self.hit_remaining = max(0.0, self.hit_remaining - dt)
        target = self.level.player
        if self.level.layout._visible_room() != self.room:
            if self.state != 'idle':
                self.y = self.floor
                self.bolts.clear()
                self.waves.clear()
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
            if self.state in ('idle', 'intro', 'overload'):
                gap = target.x - self.x
                if abs(gap) > 540:
                    self._set_state('idle')
                elif not self._introduced:
                    self._introduced = True
                    self._set_state('intro')
                elif self.phase == 1 and self.hp <= self.MAX_HP // 2:
                    self._set_state('overload')
                else:
                    self._choose_attack(target, gap)
            elif self.state in ('recover', 'stagger') and self.phase == 1 and self.hp <= self.MAX_HP // 2:
                self._set_state('overload')
            else:
                self._set_state(self.NEXT[self.state])

    def _set_state(self, state):
        recovery = f'{self.state}_recover'
        clip = recovery if state == 'recover' and recovery in self.CLIP_STATES else state
        if state == 'shot_windup':
            clip = self._shot_clip_name(0) + '_windup'
        self.state = state
        self.state_remaining = self.TIMINGS[state]
        self.animation.play(self.clips[clip], restart=True)
        if state not in ('idle', 'recover'):
            self.fx_events.append((state, self.x, self.y))
        if state == 'shot':
            self._start_volley()
        elif state == 'surge':
            self.waves = [(self.x + side * 132, self.floor, side) for side in (-1, 1)]
        elif state == 'overload':
            self.phase = 2
        elif state in ('recover', 'stagger'):
            self.bolts.clear()
            self.waves.clear()

    def _choose_attack(self, target, gap):
        if gap:
            self.facing = 1 if gap > 0 else -1
        slot = self._charge_id % 4
        self._charge_id += 1
        if slot == 0:
            self._first_attack = 'lash_windup' if abs(gap) <= 340 else 'shot_windup'
            state = self._first_attack
        elif slot == 1:
            state = 'shot_windup' if self._first_attack == 'lash_windup' else 'jump_windup'
        elif slot == 2:
            state = 'jump_windup' if self._first_attack == 'lash_windup' else 'lash_windup'
        else:
            state = 'surge_windup'
        if state == 'jump_windup':
            self.leap_start = self.x
            left, right = self.x_limits
            self.landing = min(right, max(left, target.x + self.facing * 40))
        self._set_state(state)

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
        elif self.state == 'shot':
            fired = self._shots_fired
            self._advance_bolt(elapsed, step)
            for index in range(fired, self._shots_fired):
                self.fx_events.append(('shot', *self._muzzle(index)))
        elif self.state == 'surge':
            surviving = []
            if self.last_contact_charge != self._charge_id:
                for wx, wy, side in self.waves:
                    result = self._move_projectile((wx, wy), side * self.wave_speed, self.wave_box, elapsed, step)
                    if result is not None:
                        surviving.append((*result, side))
            self.waves = surviving



ENEMY_TYPES = {'metal_dust': Enemy, 'cooling_fan': CoolingFan, 'leaking_capacitor': LeakingCapacitor,
               'diode_hopper': DiodeHopper, 'coil_sentry': CoilSentry,
               'power_assembly': PowerAssembly}
