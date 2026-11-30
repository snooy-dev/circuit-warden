"""적의 전투 시계와 실제 공격 원점을 읽어 PNG 효과를 그린다."""

from dataclasses import dataclass
import json
from math import cos, pi, radians, sin
from pathlib import Path

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl
from game_framework import SpriteFrame, draw_sprite


ASSETS = Path(__file__).resolve().parents[1] / 'assets' / 'enemies' / 'combat-quality'

# 각 상태의 최대 가로/세로 신축과 진행 방향 기울기. 발 위치는 시각 회전 보정으로 고정한다.
_POSES = {
    'metal_dust': {'windup': (.035, -.055, -3), 'charge': (-.025, .04, 3.4), 'recover': (.02, -.04, 0)},
    'cooling_fan': {'windup': (.015, -.025, -2), 'charge': (-.015, .025, 4), 'recover': (.015, 0, -2)},
    'leaking_capacitor': {'windup': (.025, -.035, 0), 'charge': (-.025, .045, 0)},
    'diode_hopper': {'windup': (.045, -.060, -3), 'charge': (-.045, .080, 3.4), 'recover': (.050, -.07, 0)},
    'coil_sentry': {'windup': (.025, -.03, -2), 'charge': (.025, -.025, -2.5)},
    'power_assembly': {'lash_windup': (.014, -.025, -2), 'lash': (.012, -.018, 2),
                       'jump_windup': (.025, -.04, 0), 'leap': (-.018, .03, 1.2), 'slam': (.024, -.047, 0),
                       'stagger': (.018, -.035, -1.5), 'shot': (.012, -.018, -1.3)},
}


@dataclass(frozen=True, slots=True)
class _Clip:
    frames: tuple[SpriteFrame, ...]
    size: tuple[int, int]


def load_enemy_effects(images):
    """같은 ImageStore의 기존 텍스처를 재사용한다."""
    animations = json.loads((ASSETS / 'animations.json').read_text(encoding='utf-8'))
    clips = {}
    for name, data in animations.items():
        image = images.load(ASSETS / data['file'])
        _sdl(pico.SDL_SetTextureScaleMode(image._borrow().texture, pico.SDL_ScaleModeNearest))
        w, h = data['frameSize']
        px, py = data['pivot']
        columns, count, scale = data['columns'], data['count'], data['scale']
        frames = tuple(SpriteFrame(image, (index % columns * w, index // columns * h, w, h),
                                   (px / w, py / h)) for index in range(count))
        clips[name] = _Clip(frames, (w * scale, h * scale))
    return clips


def _draw(effects, name, progress, transform, opacity, position, facing=1):
    if progress < 0 or opacity <= 0:
        return
    clip = effects[name]
    index = min(len(clip.frames) - 1, int(progress * len(clip.frames)))
    draw_sprite(clip.frames[index], transform, position, clip.size, opacity, flip_x=facing < 0)


def _transient(effects, name, age, duration, transform, opacity, position, facing=1):
    if 0 <= age < duration:
        _draw(effects, name, age / duration, transform, opacity, position, facing)


def _draw_volley(enemy, effects, transform, opacity, prefix):
    if enemy.last_contact_charge == enemy._charge_id:
        return
    facing = enemy.facing
    elapsed = enemy.state_elapsed
    shot = min(int((elapsed + 1e-9) / enemy.SHOT_INTERVAL), enemy.shot_count - 1)
    flash_age = elapsed - shot * enemy.SHOT_INTERVAL
    muzzle = enemy._muzzle(shot) if prefix == 'boss-shot' else _coil_muzzle(enemy)
    _transient(effects, f'{prefix}-flash', max(0, flash_age), .12, transform, opacity, muzzle, facing)
    for position in enemy.bolts:
        _draw(effects, f'{prefix}-tracer', elapsed * 7 % 1, transform, opacity, position, facing)


def _draw_boss(enemy, effects, transform, opacity, layer, progress):
    state = enemy.state
    position = enemy.collision_position
    if layer == 'back':
        if state == 'lash_windup':
            _draw(effects, 'boss-cable-guide', progress, transform, opacity, position, enemy.facing)
        elif state in ('jump_windup', 'leap'):
            guide = progress * .70 if state == 'jump_windup' else .70 + progress * .30
            _draw(effects, 'boss-landing-target', guide, transform, opacity, (enemy.landing, enemy.floor))
        elif state == 'surge_windup':
            _draw(effects, 'boss-surge-guide', progress, transform, opacity, position)
        return

    if state == 'lash_windup':
        _draw(effects, 'boss-cable-windup', progress, transform, opacity, position, enemy.facing)
    elif state == 'lash':
        _draw(effects, 'boss-cable', progress, transform, opacity, position, enemy.facing)
    elif state == 'shot_windup':
        _draw(effects, 'boss-shot-windup', progress, transform, opacity, enemy._muzzle(0), enemy.facing)
        if enemy.phase == 2 or progress >= .60:
            _draw(effects, 'boss-shot-windup', progress, transform, opacity * .63, enemy._muzzle(1), enemy.facing)
    elif state == 'shot':
        _draw_volley(enemy, effects, transform, opacity, 'boss-shot')
    elif state == 'slam':
        _draw(effects, 'boss-landing', progress, transform, opacity, (enemy.landing, enemy.floor))
    elif state in ('intro', 'overload', 'surge_windup', 'surge', 'stagger'):
        _draw(effects, f'boss-{state.replace("_", "-")}', progress, transform, opacity, position)
        if state == 'surge' and enemy.last_contact_charge != enemy._charge_id:
            for x, y, side in enemy.waves:
                _draw(effects, 'boss-wave', enemy.state_elapsed * 5 % 1, transform, opacity, (x, y), side)


def _coil_muzzle(enemy):
    x, y = enemy._muzzle(0)
    # 탄 판정은 장치 중심에서 출발하고 화면의 섬광은 앞쪽 총구에 붙는다.
    return x + 17 * enemy.facing, y


def draw_enemy_effects(enemy, effects, transform, opacity, layer, kind):
    state = enemy.state
    duration = enemy.TIMINGS.get(state, 0.)
    if duration <= 0:
        return
    position, facing, elapsed = enemy.collision_position, enemy.facing, enemy.state_elapsed
    progress = elapsed / duration
    if kind == 'power_assembly':
        _draw_boss(enemy, effects, transform, opacity, layer, progress)
    elif kind == 'metal_dust' and layer == 'back' and state in ('windup', 'charge'):
        _draw(effects, f'dust-{state}', progress, transform, opacity, position, facing)
    elif kind == 'cooling_fan':
        if layer == 'front' and state == 'windup':
            _draw(effects, 'fan-core', progress, transform, opacity, position, facing)
        if layer == 'back' and state == 'charge':
            _draw(effects, 'fan-wake', elapsed * 5 % 1, transform, opacity, position, facing)
    elif kind == 'leaking_capacitor':
        if state == 'windup':
            clip = 'capacitor-guide' if layer == 'back' else 'capacitor-windup'
            _draw(effects, clip, progress, transform, opacity, position)
        elif layer == 'front' and state == 'charge':
            _draw(effects, 'capacitor-pulse', progress, transform, opacity, position)
    elif kind == 'diode_hopper' and layer == 'back':
        if state == 'windup':
            _draw(effects, 'diode-windup', progress, transform, opacity, position, facing)
        elif state == 'charge':
            _transient(effects, 'diode-takeoff', elapsed, .25, transform, opacity, enemy.takeoff, facing)
            if enemy._landed:
                _transient(effects, 'diode-land', max(0, elapsed - enemy._jump_time), .32,
                           transform, opacity, position, facing)
        elif state == 'recover' and enemy._landed:
            age = elapsed + max(0, enemy.TIMINGS['charge'] - enemy._jump_time)
            _transient(effects, 'diode-land', age, .32, transform, opacity, position, facing)
    elif kind == 'coil_sentry' and layer == 'front':
        if state == 'windup':
            _draw(effects, 'coil-windup', progress, transform, opacity, _coil_muzzle(enemy), facing)
        elif state == 'charge':
            _draw_volley(enemy, effects, transform, opacity, 'coil')


def enemy_pose(enemy, kind):
    """표시 배율과 회전만 바꾸고 발 피벗의 월드 위치를 유지한다."""
    state = enemy.state
    key = _POSES[kind].get(state)
    if key is None:
        return 0, 0, 1, 1, 0
    elapsed, duration = enemy.state_elapsed, enemy.TIMINGS[state]
    if ((kind == 'coil_sentry' and state == 'charge') or
            (kind == 'power_assembly' and state == 'shot')):
        elapsed = max(0., elapsed - max(0, enemy._shots_fired - 1) * enemy.SHOT_INTERVAL)
    progress = min(1., elapsed / duration)
    if state.endswith('windup'):
        strength = progress ** 1.6
    elif kind == 'cooling_fan' and state == 'charge':
        strength = .55 + .45 * sin(pi * progress)
    else:
        strength = max(0, 1 - elapsed / min(.20, duration)) ** 1.15
    change_x, change_y, lean = key
    scale_x, scale_y = 1 + change_x * strength, 1 + change_y * strength
    angle = lean * strength * enemy.facing
    frame = enemy.frame
    px, py = frame.pivot
    w, h = frame.rect[2:]
    dx = (px - .5) * w * enemy.DRAW_SCALE * scale_x * enemy.facing
    dy = (.5 - py) * h * enemy.DRAW_SCALE * scale_y
    rotation = radians(angle)
    return (dx - dx * cos(rotation) - dy * sin(rotation),
            dy + dx * sin(rotation) - dy * cos(rotation), scale_x, scale_y, angle)


def draw_enemy_death(effect, effects, transform, opacity, layer):
    elapsed = effect.elapsed
    x, y = effect.position
    if layer == 'back':
        _transient(effects, 'boss-death-dust', elapsed - .50, 1.10, transform, opacity, (x, effect.floor))
        return
    _transient(effects, 'boss-death', elapsed, .35, transform, opacity, (x, y))
    for side, delay in ((-effect.facing, .18), (effect.facing, .38)):
        _transient(effects, 'boss-shot-flash', elapsed - delay, .31, transform, opacity,
                   (x + side * 96, y + 88), side)
