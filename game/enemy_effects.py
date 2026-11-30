"""적의 전투 시계와 실제 공격 원점을 읽어 PNG 효과를 그린다."""

from dataclasses import dataclass
import json
from pathlib import Path

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl
from game_framework import SpriteFrame, draw_sprite


ASSETS = Path(__file__).resolve().parents[1] / 'assets' / 'enemies' / 'combat-quality'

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
