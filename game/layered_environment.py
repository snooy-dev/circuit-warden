"""서로 다른 깊이의 환경 부품과 충돌면을 실제 월드 좌표에 그린다."""

from functools import partial
from math import ceil, floor
from pathlib import Path

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl
from game_framework import RenderItem, draw_image

from .environment_compositions import COMPOSITIONS


ART_ROOT = Path(__file__).resolve().parents[1] / 'assets/levels/layered'
DEPTH = {'far': .22, 'mid': .57, 'terrain': 1., 'front': 1.17}
ORDER = {'far': -9, 'mid': -6, 'terrain': -3, 'front': 4}


def intersects(first, second):
    return (first[0] < second[2] and first[2] > second[0] and
            first[1] < second[3] and first[3] > second[1])


def centered(x, y, width, height):
    return (x - width / 2, y - height / 2, x + width / 2, y + height / 2)


def parallax_bounds(bounds, camera, origin, layer):
    """카메라에서 본 변위가 x·y 모두 해당 깊이의 비율이 되도록 이동한다."""
    follow = 1 - DEPTH[layer]
    dx, dy = (camera[0] - origin[0]) * follow, (camera[1] - origin[1]) * follow
    l, b, r, t = bounds
    return l + dx, b + dy, r + dx, t + dy


class LayeredEnvironment:
    def __init__(self, images, region, rooms, terrain, current_room):
        self.region, self.rooms, self.current_room = region, rooms, current_room
        self.terrain = terrain
        self.shells = {}
        self.images = images
        self.textures = {}
        self.visible_layers = set(DEPTH)
        self.items = tuple(RenderItem(partial(self._draw, layer), order)
                           for layer, order in ORDER.items())
        self.compositions = {key: COMPOSITIONS[region, key] for key in rooms}
        for name in ('far', 'terrain', 'wall'):
            self.image(name)
        for composition in self.compositions.values():
            for layer in ('mid', 'front'):
                for name, *_ in composition[layer]:
                    self.image(name)

    def image(self, name):
        if name not in self.textures:
            image = self.images.load(ART_ROOT / self.region / (name + '.png'))._borrow()
            _sdl(pico.SDL_SetTextureScaleMode(image.texture, pico.SDL_ScaleModeNearest))
            self.textures[name] = image
        return self.textures[name]

    def _draw(self, layer, transform, opacity):
        if layer not in self.visible_layers:
            return
        key = self.current_room()
        room = self.rooms[key]
        l, b, r, t = room
        origin = ((l+r)/2, (b+t)/2)
        if layer == 'far':
            # 팬 제어 기판의 세 구간은 카메라 컷 없이 같은 배경을 지난다.
            if self.region == 'training':
                l = min(rect[0] for rect in self.rooms.values())
                r = max(rect[2] for rect in self.rooms.values())
                origin = ((l+r)/2, (b+t)/2)
            view = transform.bounds
            image = self.image('far')
            # 줌/화면비와 양쪽 끝에서의 최대 시차까지 덮는 동일 비율의 원화.
            width = view[2] - view[0] + (r-l)*DEPTH[layer]
            height = view[3] - view[1] + (t-b)*DEPTH[layer]
            scale = max(width/image.w, height/image.h)
            bounds = centered(*origin, image.w*scale, image.h*scale)
            draw_image(image, transform, parallax_bounds(bounds, transform.center, origin, layer), opacity)
        elif layer == 'terrain':
            for bounds in self.shells.get(key, ()):
                if intersects(bounds, transform.bounds):
                    self._tiles(self.image('wall'), bounds, 250, 130, transform, opacity)
            colliders = self.terrain() if callable(self.terrain) else self.terrain
            for collider in colliders:
                bounds = getattr(collider, 'bounds', collider)
                if intersects(bounds, transform.bounds):
                    self.draw_terrain(bounds, transform, opacity)
        else:
            keys = self.rooms if self.region == 'training' else (key,)
            for room_key in keys:
                self._draw_props(layer, room_key, transform, opacity)

    def _draw_props(self, layer, key, transform, opacity):
        l, b, r, t = self.rooms[key]
        origin = ((l+r)/2, (b+t)/2)
        for name, u, v, height in self.compositions[key][layer]:
            image = self.image(name)
            bounds = centered(l + (r-l)*u, b + (t-b)*v, height*image.w/image.h, height)
            bounds = parallax_bounds(bounds, transform.center, origin, layer)
            if layer == 'mid':
                # 기기 체결부를 지나는 두 기둥이 뒤쪽 구조대까지 이어진다.
                left, base, right, _ = bounds
                w = right - left
                depth = max(140, t - b)
                for u in (.12, .82):
                    x = left + u*w
                    post = (x, base-depth, x + min(42, w*.08), base+height*.10)
                    if intersects(post, transform.bounds):
                        self._tiles(self.image('wall'), post, 96, 185, transform, opacity*.54)
            if layer == 'front':
                # 잘린 프레임 끝의 원화 단면을 이어 화면 안에서 공중에 끊기지 않게 한다.
                left, base, right, top = bounds
                if name == 'front':
                    extension = (left-1100, base, left, top)
                    seam = (2, 0, 2, image.h)
                else:
                    extension = (left, top, right, top+800)
                    seam = (0, 2, image.w, 2)
                if intersects(extension, transform.bounds):
                    draw_image(image, transform, extension, opacity, source=seam)
            if intersects(bounds, transform.bounds):
                draw_image(image, transform, bounds, opacity*(.82 if layer == 'mid' else 1))

    def draw_terrain(self, bounds, transform, opacity):
        """짧은 발판은 끝까지 맞추고 긴 판재와 수직 벽은 보이는 타일만 그린다."""
        l, b, r, t = bounds
        width, height = r-l, t-b
        if width >= 1.15*height:
            cap_height = min(48, height)
            cap = self.image('terrain')
            tile_width = min(300, max(90, cap_height*cap.w/cap.h))
            if height > cap_height:
                self._tiles(self.image('wall'), (l, b, r, t-cap_height+2), 144, 96, transform, opacity)
            self._tiles(cap, (l, t-cap_height, r, t), tile_width, cap_height, transform, opacity)
        else:
            self._tiles(self.image('wall'), bounds, 144, 96, transform, opacity)

    @staticmethod
    def _tiles(image, bounds, tile_width, tile_height, transform, opacity):
        l, b, r, t = bounds
        vl, vb, vr, vt = transform.bounds
        cols, rows = max(1, round((r-l)/tile_width)), max(1, round((t-b)/tile_height))
        w, h = (r-l)/cols, (t-b)/rows
        for row in range(max(0, floor((vb-b)/h)), min(rows, ceil((vt-b)/h))):
            for col in range(max(0, floor((vl-l)/w)), min(cols, ceil((vr-l)/w))):
                draw_image(image, transform, (l+col*w, b+row*h, l+(col+1)*w, b+(row+1)*h), opacity)
