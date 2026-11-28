"""서로 다른 깊이의 환경 부품과 충돌면을 실제 월드 좌표에 그린다."""

from functools import partial
from math import ceil, floor
from pathlib import Path

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl
from game_framework import RenderItem, draw_image, draw_rect

from .environment_compositions import COMPOSITIONS, COVERS
from .environment_edges import draw_sections, grounded_solids
from .environment_platforms import PlatformMounts


ART_ROOT = Path(__file__).resolve().parents[1] / 'assets/levels/layered'
DEPTH = {'far': .42, 'mid': .80, 'terrain': 1., 'front': 1.08}
ORDER = {'far': -9, 'mid': -6, 'terrain': -3, 'front': 4}


def intersects(first, second):
    return (first[0] < second[2] and first[2] > second[0] and
            first[1] < second[3] and first[3] > second[1])


def centered(x, y, width, height):
    return (x - width / 2, y - height / 2, x + width / 2, y + height / 2)


def outside_rects(rect, openings):
    """판재 단면에서 방 내부와 문 개구부를 도려낸다."""
    pieces = [rect]
    for opening in openings:
        next_pieces = []
        for piece in pieces:
            if not intersects(piece, opening):
                next_pieces.append(piece)
                continue
            l, b, r, t = piece
            a, d, c, e = opening
            x0, y0, x1, y1 = max(l,a), max(b,d), min(r,c), min(t,e)
            next_pieces.extend(rect for rect in ((l,b,x0,t), (x1,b,r,t), (x0,b,x1,y0), (x0,y1,x1,t))
                               if rect[2] > rect[0] and rect[3] > rect[1])
        pieces = next_pieces
    return pieces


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
        self.openings = {}
        self.doors = {}
        self.platform_faces = {}
        self.ceiling_faces = {}
        self.platform_footprints = {}
        self.platform_mounts = PlatformMounts(region)
        self.images = images
        self.textures = {}
        self.shade = images.load(ART_ROOT / 'ambient-shade.png')._borrow()
        _sdl(pico.SDL_SetTextureScaleMode(self.shade.texture, pico.SDL_ScaleModeLinear))
        self.visible_layers = set(DEPTH)
        self.items = tuple(RenderItem(partial(self._draw, layer), order)
                           for layer, order in ORDER.items())
        self.compositions = {key: COMPOSITIONS[region, key] for key in rooms}
        for name in ('far', 'terrain', 'wall', 'section-roof', 'section-foot'):
            self.image(name)
        for bay in self.compositions.values():
            self.image(bay.far)
            self.image(bay.front[0])
            for section in (bay.section, bay.adjacent):
                self.image(section)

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
            image = self.image(self.compositions[key].far)
            # 줌/화면비와 양쪽 끝에서의 최대 시차까지 덮는 동일 비율의 원화.
            width = view[2] - view[0] + (r-l)*DEPTH[layer]
            height = view[3] - view[1] + (t-b)*DEPTH[layer]
            scale = max(width/image.w, height/image.h)
            bounds = centered(*origin, image.w*scale, image.h*scale)
            draw_image(image, transform, parallax_bounds(bounds, transform.center, origin, layer), opacity)
        elif layer == 'terrain':
            if key in self.openings:
                for solid in outside_rects(transform.bounds, self.openings[key]):
                    draw_rect(transform, solid, (25, 31, 37), opacity)
            for bounds in self.shells.get(key, ()):
                if intersects(bounds, transform.bounds):
                    self._tiles(self.image('wall'), bounds, 440, 210, transform, opacity*.24)
            colliders = self.terrain() if callable(self.terrain) else self.terrain
            solids = tuple(getattr(collider, 'bounds', collider) for collider in colliders)
            self.platform_mounts.draw(solids, room, self.image('wall'), transform, opacity,
                                      fixed=self.platform_faces.get(key, ()),
                                      footprint=self.platform_footprints.get(key, ()))
            ceilings = self.ceiling_faces.get(key, ())
            casing = self.platform_faces.get(key)
            grounded = casing if casing is not None else grounded_solids(solids, room[1])
            for bounds in solids:
                if not intersects(bounds, transform.bounds):
                    continue
                if bounds in ceilings:
                    draw_rect(transform, bounds, (27,33,40), opacity)
                elif bounds in grounded:
                    left, bottom, right, top = bounds
                    draw_rect(transform, bounds, (26,33,40), opacity)
                    if self.region in ('storage','cooling') or right-left >= 1.15*(top-bottom):
                        cap = min(19, top-bottom)
                        self._tiles(self.image('terrain'), (left,top-cap,right,top), 255, cap, transform, opacity)
                else:
                    self.draw_terrain(bounds, transform, opacity, surface=self.region in ('storage', 'cooling'))
            draw_sections(solids, room, self.image, transform, opacity,
                          rim=self.platform_faces.get(key, ()), footprint=self.platform_footprints.get(key, ()),
                          doorways=self.doors.get(key, ()))
        else:
            keys = self.rooms if self.region == 'training' else (key,)
            for room_key in keys:
                if layer == 'mid':
                    self._draw_bay(room_key, transform, opacity)
                else:
                    self._draw_front(room_key, transform, opacity)
            if layer == 'mid':
                self._draw_shade(key, transform, opacity)

    def _draw_shade(self, key, transform, opacity):
        l, b, r, t = self.rooms[key]
        bay = self.compositions[key]
        x = l + (r-l)*max(.22, min(.59, bay.center-.08))
        y = b + (t-b)*.61
        origin = ((l+r)/2, (b+t)/2)
        if self.region == 'training':
            # 긴 정비대의 등은 구간을 건널 때도 같은 자리에 있다.
            x, origin = -280, (0, (b+t)/2)
            width = 4320
        else:
            width = max(1350, (r-l)*1.31)
        field = centered(x, y, width, max(810, (t-b)*1.46))
        bounds = parallax_bounds(field, transform.center, origin, 'mid')
        draw_image(self.shade, transform, bounds, opacity)
        for exterior in outside_rects(transform.bounds, (bounds,)):
            draw_rect(transform, exterior, (11,19,29), opacity * (122/255))

    def bay_bounds(self, key):
        """후판 밑틀의 월드 좌표는 방 바닥에서 정하고 부품 폭은 방마다 지정한다."""
        l, b, r, t = self.rooms[key]
        bay = self.compositions[key]
        image = self.image(bay.section)
        left = l + (r-l)*bay.center - bay.width/2
        base = b - min(85, (t-b)*.09) + bay.lift
        return left, base, left + bay.width, base + bay.width*image.h/image.w

    def _draw_bay(self, key, transform, opacity):
        bay = self.compositions[key]
        l, b, r, t = self.rooms[key]
        # 세 훈련 구간은 같은 연속된 작업대다. 경계 양쪽이 같은 축을 사용한다.
        origin = (0 if self.region == 'training' else (l+r)/2, (b+t)/2)
        left, base, right, top = parallax_bounds(self.bay_bounds(key), transform.center, origin, 'mid')
        vl, vb, vr, vt = transform.bounds
        first, last = floor((vl-left)/bay.width), ceil((vr-left)/bay.width)
        if self.region == 'training':
            first = first if key == 'left' else max(0, first)
            last = last if key == 'right' else min(1, last)
        for col in range(first, last):
            x = left + col*bay.width
            section = bay.adjacent if col else bay.section
            image = self.image(section)
            bounds = (x, base, x+bay.width+1, top)
            if intersects(bounds, transform.bounds):
                draw_image(image, transform, bounds, opacity)
            # 위아래의 절단면은 같은 깊이로 화면 너머까지 이어진다. 구멍의 알파도 보존한다.
            if vb < base:
                draw_image(image, transform, (x,vb,x+bay.width+1,base+1), opacity,
                           source=(0,image.h-2,image.w,2))
            if vt > top:
                draw_image(image, transform, (x,top-1,x+bay.width+1,vt), opacity,
                           source=(0,0,image.w,2))

    def _draw_front(self, key, transform, opacity):
        l, b, r, t = self.rooms[key]
        name, u, v, height = self.compositions[key].front
        image = self.image(name)
        origin = ((l+r)/2, (b+t)/2)
        cover = COVERS.get((self.region, key))
        if cover:
            start, end, drop = cover
            soffit = (l+(r-l)*start, t-drop, l+(r-l)*end, t+34)
            soffit = parallax_bounds(soffit, transform.center, origin, 'front')
            if intersects(soffit, transform.bounds):
                draw_image(self.image('section-roof'), transform, soffit, opacity)
        bounds = centered(l+(r-l)*u, b+(t-b)*v, height*image.w/image.h, height)
        left, base, right, top = parallax_bounds(bounds, transform.center, origin, 'front')
        vl, _, _, vt = transform.bounds
        if name == 'front':
            root = (vl, base, left+1, top)
            seam = (2, 0, 2, image.h)
        else:
            root = (left, top-1, right, vt)
            seam = (0, 2, image.w, 2)
        if root[0] < root[2] and root[1] < root[3] and intersects(root, transform.bounds):
            draw_image(image, transform, root, opacity, source=seam)
        if intersects((left, base, right, top), transform.bounds):
            draw_image(image, transform, (left, base, right, top), opacity)

    def draw_terrain(self, bounds, transform, opacity, *, surface=False):
        """짧은 발판은 끝까지 맞추고 긴 판재와 수직 벽은 보이는 타일만 그린다."""
        l, b, r, t = bounds
        width, height = r-l, t-b
        if surface or width >= 1.15*height:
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
