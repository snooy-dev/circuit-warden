"""서로 다른 깊이의 환경 부품과 충돌면을 실제 월드 좌표에 그린다."""

from ctypes import byref, c_float, c_int
from functools import lru_cache, partial
from math import ceil, exp, floor, hypot
from pathlib import Path

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl
from game_framework import RenderItem, draw_image, draw_rect

from .environment_atmosphere import AtmosphereTarget, airborne, distant, tinted, soften_backdrop, atmospheric_pass
from .environment_assemblies import CLEAR_CORNERS, RECESSED_CORNERS, COMPONENTS, asset_path, assembly, component_width
from .environment_compositions import COMPOSITIONS, walk_section_for
from .environment_dust import deposits, draw_dust, draw_component_dust
from .environment_edges import draw_sections, grounded_solids
from .environment_platforms import draw_mounts, draw_walk_section
from .room_camera import EXIT_REVEAL


ART_ROOT = Path(__file__).resolve().parents[1] / 'assets/levels/layered'
DEPTH = {'far': .42, 'mid': .64, 'near': .88, 'backing': .96, 'terrain': 1., 'front': 1.12}
# 케이블 끝은 케이스 단면 뒤에 묻힌다. 전경 시차가 천장 위에 잘린 끝을 드러내지 않는다.
ORDER = {'far': -9, 'mid': -7, 'near': -5, 'backing': -4, 'terrain': -2, 'front': -3}
SHARED_STOCK = {'secondary-bus', 'board-edge', 'socket-sill', 'turned-lip',
                'folded-rail', 'bound-leads', 'fan-grille', 'insulation-flange',
                'settled-dust-1', 'settled-dust-2', 'settled-dust-3', 'settled-dust-4',
                'lint-mat', 'lint-web', 'lint-clumps', 'lint-residue'}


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


# 거리장과 재질 좌표는 카메라가 아닌 방의 강판 좌표에 고정한다.
STOCK_WIDTH, STOCK_HEIGHT = 1220, 762


@lru_cache(maxsize=192)
def _case_mesh(openings, left, bottom, reverse_x, reverse_y):
    right, top = left+STOCK_WIDTH, bottom+STOCK_HEIGHT
    corners, indices = [], []
    for l, b, r, t in outside_rects((left,bottom,right,top), openings):
        cols, rows = max(1, ceil((r-l)/80)), max(1, ceil((t-b)/80))
        first = len(corners)
        for row in range(rows+1):
            y = b+(t-b)*row/rows
            for col in range(cols+1):
                x = l+(r-l)*col/cols
                depth = min(hypot(max(a-x, 0, x-c), max(d-y, 0, y-e)) for a,d,c,e in openings)
                light = exp(-depth/54)
                # 지형 단면은 빛의 색만 바뀐다. 배경이 비치는 알파 음영은 쓰지 않는다.
                color = pico.SDL_Color(round(72+95*light), round(84+91*light),
                                       round(94+88*light), 255)
                u, v = (x-left)/STOCK_WIDTH, (top-y)/STOCK_HEIGHT
                uv = pico.SDL_FPoint(1-u if reverse_x else u, 1-v if reverse_y else v)
                corners.append((x, y, color, uv))
                if row < rows and col < cols:
                    i = first+row*(cols+1)+col
                    indices.extend((i,i+1,i+cols+2, i,i+cols+2,i+cols+1))
    return corners, (c_int*len(indices))(*indices)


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
        self.room_panels = None
        self.terrain_by_room = {}
        self.openings = {}
        self.doors = {}
        self.platform_faces = {}
        self.ceiling_faces = {}
        self.platform_footprints = {}
        self.images = images
        self.atmosphere = AtmosphereTarget()
        self.textures = {}
        self.shade = images.load(ART_ROOT / 'ambient-shade.png')._borrow()
        _sdl(pico.SDL_SetTextureScaleMode(self.shade.texture, pico.SDL_ScaleModeLinear))
        self.visible_layers = set(DEPTH)
        self.elapsed = 0.
        self.items = tuple(RenderItem(partial(self._draw, layer), order)
                           for layer, order in ORDER.items())
        self.compositions = {key: COMPOSITIONS[region, key] for key in rooms}
        for name in ('far', 'terrain', 'wall', 'section-roof', 'section-foot'):
            self.image(name)
        for bay in self.compositions.values():
            self.image(bay.far)
            for section in (bay.section, bay.adjacent):
                self.image(section)

    def update(self, dt):
        self.elapsed += dt

    def image(self, name):
        if name not in self.textures:
            folder = ART_ROOT if name in SHARED_STOCK else ART_ROOT / self.region
            image = self.images.load(asset_path(self.region, name) or folder / (name + '.png'))._borrow()
            _sdl(pico.SDL_SetTextureScaleMode(image.texture, pico.SDL_ScaleModeNearest))
            self.textures[name] = image
        return self.textures[name]

    def _terrain_for(self, key):
        if key in self.terrain_by_room:
            return self.terrain_by_room[key]
        return self.terrain() if callable(self.terrain) else self.terrain

    def draw_in_room(self, room, draw, transform, opacity):
        self.draw_panels(lambda _, tr, alpha: draw(tr, alpha), transform, opacity, only=room)

    def draw_panels(self, draw, transform, opacity, *, only=None):
        """연속 월드의 각 방은 화면에 남아 있는 자기 쪽 통로 단면만 그린다."""
        panels = self.room_panels(transform.bounds) if self.room_panels else ((self.current_room(), transform.bounds),)
        if len(panels) == 1:
            key = panels[0][0]
            if only is None or key == only:
                draw(key, transform, opacity)
            return
        if only is not None and all(key != only for key, _ in panels):
            return
        sx, sy = c_float(), c_float()
        pico.SDL_RenderGetScale(pico.renderer, byref(sx), byref(sy))
        previous = pico.SDL_Rect()
        clipped = pico.SDL_RenderIsClipEnabled(pico.renderer)
        _sdl(pico.SDL_RenderSetScale(pico.renderer, 1, 1))
        pico.SDL_RenderGetClipRect(pico.renderer, byref(previous))
        try:
            for key, (left, bottom, right, top) in panels:
                if only is not None and key != only:
                    continue
                x, y = transform.point(left, top)
                r, b = transform.point(right, bottom)
                x, r = round(x*sx.value), round(r*sx.value)
                y, b = round(y*sy.value), round(b*sy.value)
                if clipped:
                    x, y = max(x, previous.x), max(y, previous.y)
                    r, b = min(r, previous.x+previous.w), min(b, previous.y+previous.h)
                if x < r and y < b:
                    clip = pico.SDL_Rect(x, y, r-x, b-y)
                    _sdl(pico.SDL_RenderSetScale(pico.renderer, 1, 1))
                    _sdl(pico.SDL_RenderSetClipRect(pico.renderer, byref(clip)))
                    _sdl(pico.SDL_RenderSetScale(pico.renderer, sx.value, sy.value))
                    draw(key, transform, opacity)
        finally:
            _sdl(pico.SDL_RenderSetScale(pico.renderer, 1, 1))
            _sdl(pico.SDL_RenderSetClipRect(pico.renderer, byref(previous) if clipped else None))
            _sdl(pico.SDL_RenderSetScale(pico.renderer, sx.value, sy.value))

    def _draw(self, layer, transform, opacity):
        if layer not in self.visible_layers:
            return
        self.draw_panels(partial(self._draw_room, layer), transform, opacity)
        if layer in ('mid', 'backing'):
            soften_backdrop(self.atmosphere, 1.6 if layer == 'mid' else 1.1)

    def _draw_room(self, layer, key, transform, opacity):
        room = self.rooms[key]
        l, b, r, t = room
        origin = ((l+r)/2, (b+t)/2)
        if layer == 'terrain' and self.region != 'power':
            # 전환 카메라가 입구 높이를 유지하는 동안 케이스 바깥이 비치지 않는다.
            vl, vb, vr, vt = transform.bounds
            if vb < b:
                draw_rect(transform, (vl,vb,vr,b), (17,21,24), opacity)
            if vt > t:
                draw_rect(transform, (vl,t,vr,vt), (17,21,24), opacity)
        if layer == 'far':
            # 대기전원 회로의 세 구간은 카메라 컷 없이 같은 배경을 지난다.
            if self.region == 'training':
                l = min(rect[0] for rect in self.rooms.values())
                r = max(rect[2] for rect in self.rooms.values())
                origin = ((l+r)/2, (b+t)/2)
            view = transform.bounds
            image = self.image(self.compositions[key].far)
            # 줌/화면비와 양쪽 끝에서의 최대 시차까지 덮는 동일 비율의 원화.
            view_width, view_height = view[2]-view[0], view[3]-view[1]
            reveal = 2*EXIT_REVEAL if self.region == 'power' else 0
            width = view_width + max(0, r-l+reveal-view_width)*DEPTH[layer] + 4
            height = view_height + max(0, t-b+reveal-view_height)*DEPTH[layer] + 4
            scale = max(width/image.w, height/image.h)
            bounds = centered(*origin, image.w*scale, image.h*scale)
            far = parallax_bounds(bounds, transform.center, origin, layer)
            far_width, far_height = far[2]-far[0], far[3]-far[1]
            # 좁은 수직 통로에서도 원경 끝이 드러나지 않도록 그림의 시차만 제한한다.
            far_x = min(max(far[0], view[2]+2-far_width), view[0]-2)
            far_y = min(max(far[1], view[3]+2-far_height), view[1]-2)
            distant(image, transform, (far_x, far_y, far_x+far_width, far_y+far_height), opacity)
            for room_key in self.rooms if self.region == 'training' else (key,):
                self._draw_distant_parts(room_key, transform, opacity)
        elif layer == 'backing':
            atmospheric_pass(self.atmosphere, lambda: self._draw_backing(key, transform, opacity), .35)
        elif layer == 'terrain' and (self.region, key) == ('cooling', 'C03'):
            solids = self.terrain()
            base = grounded_solids(solids, b)
            # 냉각핀 뿌리와 열확산판은 한 압출물이다. 충돌 상자 사이를 지나는 홈도 이어진다.
            body = (l, b, r, max(rect[3] for rect in base))
            self._draw_fin_bank(base, body, transform, opacity)
            for bounds in solids:
                if bounds not in base and intersects(bounds, transform.bounds):
                    draw_rect(transform, bounds, (17,21,24), opacity)
                    draw_walk_section(bounds, walk_section_for('cooling','C02',bounds,room),
                                      self.image, transform, opacity, solids=solids)
            self._draw_deposits(key, solids, (), transform, opacity)
        elif layer == 'terrain':
            if key in self.openings:
                self._draw_case(key, transform, opacity)
            colliders = self._terrain_for(key)
            solids = tuple(getattr(collider, 'bounds', collider) for collider in colliders)
            ceilings = self.ceiling_faces.get(key, ())
            casing = self.platform_faces.get(key)
            grounded = casing if casing is not None else grounded_solids(solids, room[1])
            walk_faces = []
            view_l, view_b, view_r, view_t = transform.bounds
            for bounds in solids:
                left, bottom, right, top = bounds
                # 발판 윗면이 화면 바로 위에 있어도 원화의 아래 단면은 보일 수 있다.
                if right <= view_l or left >= view_r or top <= view_b:
                    continue
                if bounds in ceilings:
                    if bottom < view_t:
                        self._solid_body(key, bounds, transform, opacity)
                    continue
                width = right-left
                fixed = bounds in grounded
                horizontal = self.region in ('storage','cooling') or width >= 1.15*(top-bottom)
                short_step = self.region == 'training' and 44 <= width < 90
                broad_floor = fixed and (self.region == 'power' and width >= 650 or
                                         self.region == 'training' and width >= room[2]-room[0])
                if bottom < view_t:
                    # 판재 텍스처의 반투명 마모 자국 뒤에는 항상 불투명 몸체가 있다.
                    self._solid_body(key, bounds, transform, opacity)
                if width >= 40 and (horizontal or short_step) and not broad_floor:
                    section = walk_section_for(self.region, key, bounds, room)
                    skin = (left, max(bottom, top-section.height), right, top) if fixed else bounds
                    if min(skin[1], top-section.height) < view_t:
                        walk_faces.append((skin, section, not fixed))
                elif intersects(bounds, transform.bounds):
                    if fixed and horizontal:
                        cap = min(19, top-bottom)
                        self._tiles(self.image('terrain'), (left,top-cap,right,top), 255, cap, transform, opacity)
                    elif not fixed:
                        self.draw_terrain(bounds, transform, opacity)
            doorways = self.doors.get(key, ())
            draw_sections(solids, room, self.image, transform, opacity,
                          rim=self.platform_faces.get(key, ()), footprint=self.platform_footprints.get(key, ()),
                          doorways=doorways, region=self.region)
            for bounds, section, suspended in walk_faces:
                if suspended and bounds[2]-bounds[0] < 480:
                    draw_mounts(bounds, transform, opacity)
                draw_walk_section(bounds, section, self.image, transform, opacity, solids=solids, doorways=doorways)
            keys = self.rooms if self.region == 'training' else (key,)
            for room_key in keys:
                self._draw_deposits(room_key, solids, ceilings, transform, opacity)
        else:
            keys = self.rooms if self.region == 'training' else (key,)
            for room_key in keys:
                if layer in ('mid', 'near'):
                    self._draw_bay(room_key, transform, opacity, layer)
                else:
                    self._draw_front(room_key, transform, opacity)
            if layer == 'mid':
                self._draw_shade(key, transform, opacity)
            elif layer == 'near':
                airborne(self.region, key, room, transform, self.elapsed, opacity)

    def _draw_fin_bank(self, solids, body, transform, opacity):
        # 같은 구역의 무광 압출핀을 사용한다. 다른 광원·사진 질감의 협곡 원화를 대체한다.
        l, b, r, _ = body
        foot = min(rect[3] for rect in solids)
        draw_rect(transform, (l,b,r,foot), (38,47,53), opacity)
        self._tiles(self.image('wall'), (l,b,r,foot), 144, 96, transform, opacity)
        for left, bottom, right, top in solids:
            if top <= foot:
                continue
            draw_rect(transform, (left,foot,right,top), (36,44,50), opacity)
            count = max(1, round((right-left)/48))
            width = (right-left)/count
            for i in range(count):
                x = left+i*width
                # 압출물의 직선 몸체만 늘린다. 머리와 체결 발의 나사 비율은 보존한다.
                fin = self.image('fin')
                top_px, base_px = round(fin.h*.16), round(fin.h*.22)
                scale = width/fin.w
                head = min(top_px*scale, (top-foot)*.25)
                base = min(base_px*scale, (top-foot)*.25)
                for bounds, source in (
                    ((x,top-head,x+width,top), (0,0,fin.w,top_px)),
                    ((x,foot-5+base,x+width,top-head), (0,top_px,fin.w,fin.h-top_px-base_px)),
                    ((x,foot-5,x+width,foot-5+base), (0,fin.h-base_px,fin.w,base_px)),
                ):
                    tinted(fin, transform, bounds, opacity, (145,160,173), source=source)
            draw_walk_section((left,top-12,right,top), walk_section_for('cooling','C02',
                              (left,top-12,right,top), self.rooms['C03']),
                              self.image, transform, opacity, solids=solids)
        self._tiles(self.image('terrain'), (l,foot-18,r,foot), 255, 18, transform, opacity)

    def _draw_deposits(self, key, solids, ceilings, transform, opacity):
        layout = deposits(self.region, key, self.rooms[key], solids, tuple(ceilings),
                          tuple(self.platform_footprints.get(key, ())))
        draw_dust(layout, self.image, transform, opacity)

    def _draw_component(self, name, bounds, transform, opacity, color=(207,211,209)):
        if name == 'equipment-plinth':
            self._draw_extended_panel(self.image(name), bounds, transform, opacity, color, .24, .08)
            return
        tinted(self.image(name), transform, bounds, opacity, color)
        if name not in COMPONENTS and asset_path(self.region, name) is None:
            draw_component_dust(self.region, name, bounds, self.image, transform, opacity, color)

    def _solid_body(self, key, bounds, transform, opacity):
        # 케이스가 이미 채운 영역에 별도 직사각형 음영을 덧씌우지 않는다.
        if key not in self.openings:
            draw_rect(transform, bounds, (17,21,24), opacity)
            return
        l,b,r,t = bounds
        for a,d,c,e in self.openings[key]:
            clipped = max(l,a),max(b,d),min(r,c),min(t,e)
            if clipped[0] < clipped[2] and clipped[1] < clipped[3]:
                draw_rect(transform, clipped, (17,21,24), opacity)

    def _draw_case(self, key, transform, opacity):
        # 실제 지형과 문의 합집합을 빈 공간으로 남기고 외측 강판에만 빛을 얹는다.
        # 분할 조각들이 한 재질 좌표를 공유해 방이 꺾이는 곳에서도 결이 끊기지 않는다.
        origin_x, origin_y = self.rooms[key][:2]
        l, b, r, t = transform.bounds
        image = self.image('case-stock')
        openings = tuple(self.openings[key])
        blend = c_int()
        _sdl(pico.SDL_GetTextureBlendMode(image.texture, byref(blend)))
        try:
            _sdl(pico.SDL_SetTextureBlendMode(image.texture, pico.SDL_BLENDMODE_BLEND))
            for col in range(floor((l-origin_x)/STOCK_WIDTH), ceil((r-origin_x)/STOCK_WIDTH)):
                for row in range(floor((b-origin_y)/STOCK_HEIGHT), ceil((t-origin_y)/STOCK_HEIGHT)):
                    corners, indices = _case_mesh(openings, origin_x+col*STOCK_WIDTH, origin_y+row*STOCK_HEIGHT,
                                                  col % 2, row % 2)
                    if not corners:
                        continue
                    vertices = (pico.SDL_Vertex*len(corners))()
                    for i, (x, y, color, uv) in enumerate(corners):
                        vertex = vertices[i]
                        vertex.position.x, vertex.position.y = transform.point(x, y)
                        vertex.color = color
                        vertex.color.a = round(color.a*opacity)
                        vertex.tex_coord = uv
                    _sdl(pico.SDL_RenderGeometry(pico.renderer, image.texture, vertices, len(vertices),
                                                 indices, len(indices)))
        finally:
            _sdl(pico.SDL_SetTextureBlendMode(image.texture, blend.value))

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
        draw_image(self.shade, transform, bounds, opacity*.08)
        # 원화 가장자리의 알파 122와 같은 농도로 연장해야 사각형 경계가 생기지 않는다.
        for exterior in outside_rects(transform.bounds, (bounds,)):
            draw_rect(transform, exterior, (11,19,29), opacity * .08 * 122 / 255)

    def bay_bounds(self, key):
        """밑틀 높이는 방 바닥에서, 부품 폭은 공통 거리별 규격에서 정한다."""
        l, b, r, t = self.rooms[key]
        bay = self.compositions[key]
        image = self.image(bay.section)
        width = component_width(bay.section, 'mid')
        left = l + (r-l)*bay.center - width/2
        base = b - min(85, (t-b)*.09) + bay.lift
        return left, base, left + width, base + width*image.h/image.w

    def _installation_floor(self, key, x=None):
        """공중 발판이나 방 높이 대신 케이스 바닥의 연속된 몸체를 기준으로 삼는다."""
        l, b, r, t = self.rooms[key]
        colliders = self._terrain_for(key)
        solids = tuple(getattr(collider, 'bounds', collider) for collider in colliders)
        local = tuple((max(a,l), max(d,b), min(c,r), min(e,t)) for a,d,c,e in solids
                      if a < r and l < c and d < t and b < e)
        structural = grounded_solids(local, b)
        if x is not None:
            openings = self.openings.get(key)
            tops = [e for a,d,c,e in structural if a <= x <= c and c-a >= 80 and e < t-80
                    and (not openings or any(vl <= x <= vr and vb <= e+1 < vt
                                            for vl,vb,vr,vt in openings))]
            if tops:
                return max(tops)
        floors = [e for a,d,c,e in local if d <= b+1 and c-a >= 80 and b < e < t-80]
        return min(floors, default=b+24)

    def _draw_bay(self, key, transform, opacity, layer):
        visible = tuple(self._bay_parts(key, transform, layer))
        if not visible:
            return

        def draw():
            for component, bounds, color in visible:
                self._draw_component(component, bounds, transform, opacity, color)

        atmospheric_pass(self.atmosphere, draw, .55 if layer == 'mid' else .28)

    def _bay_parts(self, key, transform, layer):
        bay = self.compositions[key]
        l, b, r, t = self.rooms[key]
        origin = (0 if self.region == 'training' else (l+r)/2, (b+t)/2)
        left, base, right, _ = self.bay_bounds(key)
        if layer == 'mid':
            # 같은 깊이의 부품과 실장대는 함께 움직인다. 큰 주 부품 뒤로 작은 반복을 남긴다.
            width = right-left
            base = self._installation_floor(key)+64
            if self.region == 'training':
                base = self._installation_floor(key, (left+right)/2)+18
            yield from self._assembly_parts(bay.section, left, base, width,
                                            origin, layer, transform, (183,199,217), b-720)
        else:
            # 가까운 조립군은 한쪽으로 치우쳐 배우 뒤 중앙 여백을 보존한다.
            width = component_width(bay.adjacent, 'near')
            u = .30 if bay.center >= .48 else .72
            if (self.region, key) == ('power', 'intake'):
                # 입구의 회전 팬이 방의 표지다. 필터를 우측 실장부로 옮겨 축을 비운다.
                u = .87
            x = l+(r-l)*u-width/2
            # 플레이 면의 높은 턱을 따라 올리면 뒤쪽 부품 열 위에 근경이 떠 보인다.
            # 가까운 조립군은 중경보다 낮은 연속된 설치면을 사용한다.
            base = self._installation_floor(key)+18
            if self.region == 'training':
                base = self._installation_floor(key, x+width/2)+18
            else:
                # 근경 부품 아래에 원경 부품 열이 그대로 남지 않도록 같은 깊이의
                # 케이스 설치면을 잇는다. 모듈 폭을 고정해 볼트·레일 비례를 보존한다.
                deck_width = 640
                for deck_x in range(floor(l/deck_width)*deck_width-deck_width,
                                    ceil(r/deck_width)*deck_width+deck_width, deck_width):
                    deck = parallax_bounds((deck_x,b-720,deck_x+deck_width,base+12),
                                           transform.center, origin, layer)
                    if intersects(deck, transform.bounds):
                        yield 'equipment-plinth', deck, (176,190,208)
            yield from self._assembly_parts(bay.adjacent, x, base, width,
                                            origin, layer, transform, (176,190,208), b-720,
                                            include_seat=self.region == 'training')

    def _draw_distant_parts(self, key, transform, opacity):
        l,b,r,t = self.rooms[key]
        origin = (0 if self.region == 'training' else (l+r)/2, (b+t)/2)
        kinds = {'power': ('transformer','bulk-cap','emi-filter'),
                 'storage': ('capacitor-tall','capacitor-short','capacitor-tall'),
                 'cooling': ('sink','exhaust','sink'),
                 'training': ('standby-transformer','optocoupler','start-resistor')}[self.region]
        # 원경 하단이 화면 밖으로 잘려도 작은 반복이 빈 공간 아래에 남는다.
        def draw():
            for i in range(max(4, ceil((r-l)/205))):
                width = component_width(kinds[i%3], 'far')
                x = l+55+i*205
                y = b+155+(i%3)*34
                for name, bounds, color in self._assembly_parts(
                        kinds[i%3], x, y, width, origin, 'far', transform, (167,191,217), b-720):
                    self._draw_component(name, bounds, transform, opacity, color)
        # 거리는 공기색으로 표현한다. 먼 부품의 몸체에 뒤 부품을 비치게 하지 않는다.
        atmospheric_pass(self.atmosphere, draw, .76)

    def _assembly_parts(self, name, left, base, width, origin, layer, transform, color, floor,
                        include_seat=True):
        seat = self.image('equipment-plinth')
        seat_width = width*1.10
        seat_height = seat_width*seat.h/seat.w
        bounds = (left-width*.05, min(floor, base-seat_height),
                  left+width*1.05, base+seat_height*.07)
        bounds = parallax_bounds(bounds, transform.center, origin, layer)
        if include_seat and intersects(bounds, transform.bounds):
            yield 'equipment-plinth', bounds, color
        for component, offset, scale in assembly(name):
            image = self.image(component)
            w = width*scale
            x = left+width*offset
            bounds = (x, base, x+w, base+w*image.h/image.w)
            bounds = parallax_bounds(bounds, transform.center, origin, layer)
            if intersects(bounds, transform.bounds):
                yield component, bounds, color

    def _draw_backing(self, key, transform, opacity):
        """지형의 뒤에 붙은 후판이 가까운 배경으로 이어진다. 충돌면 앞에는 나오지 않는다."""
        l,b,r,t = self.rooms[key]
        origin = (0 if self.region == 'training' else (l+r)/2, (b+t)/2)
        image = self.image('rear-panel')
        bay = self.compositions[key]
        # 각 발판에 같은 장식을 붙이지 않고 한 실장군을 받치는 후판으로 묶는다.
        width = min(610, (r-l)*.46)
        x = l+(r-l)*(.78 if bay.center >= .48 else .22)-width/2
        top = b+max(40, bay.lift*.45)+min(60,(t-b)*.07)+width*image.h/image.w
        # 열린 하부 통로와 수직 시차에서도 밑끝을 드러내지 않고 케이스 아래로 잇는다.
        bounds = parallax_bounds((x,b-720,x+width,top), transform.center, origin, 'backing')
        if intersects(bounds, transform.bounds):
            self._draw_extended_panel(image, bounds, transform, opacity, (215,230,246), .42, .07)

    @staticmethod
    def _draw_extended_panel(image, bounds, transform, opacity, color, head_ratio, foot_ratio):
        """윗단·볼트·발은 비례를 보존하고 무늬가 없는 수직 몸체만 바닥까지 잇는다."""
        a,d,c,e = bounds
        top_px, foot_px = round(image.h*head_ratio), round(image.h*foot_ratio)
        scale = min((c-a)/image.w, (e-d)/image.h)
        head, foot = top_px*scale, foot_px*scale
        for dest, source in (
            ((a,e-head,c,e), (0,0,image.w,top_px)),
            ((a,d+foot,c,e-head), (0,top_px,image.w,image.h-top_px-foot_px)),
            ((a,d,c,d+foot), (0,image.h-foot_px,image.w,foot_px)),
        ):
            if dest[3] > dest[1]:
                tinted(image, transform, dest, opacity, color, source=source)

    def _draw_front(self, key, transform, opacity):
        l, b, r, t = self.rooms[key]
        # 낮은 점검 통로에는 같은 굵기의 실물 배선이 들어갈 여유가 없다.
        # 장식 때문에 배선을 작게 만들거나 이동 공간을 가리지 않는다.
        if self.region == 'power' and t-b < 650:
            return
        if self.region == 'training':
            if key != 'left':
                return
            l = min(room[0] for room in self.rooms.values())
            r = max(room[2] for room in self.rooms.values())
        origin = (0 if self.region == 'training' else (l+r)/2, (b+t)/2)
        image = self.image('corner-cables')
        width = 900  # 두 가닥의 외경 약 140: 워든의 전체 높이 83보다 굵다.
        height = width*image.h/image.w
        # 케이블 양끝을 케이스 바깥에 묻고 윗모서리만 감싼다.
        # 방 가운데와 낮은 출입구에는 전경을 배치하지 않는다.
        margin = (r-l)*.025
        top = t+height*.20
        if self.region == 'power':
            # 세로로 긴 방의 상단에서도 전경 시차가 원화 윗끝을 천장 아래로 끌지 않는다.
            top += max(0, t-b-(transform.bounds[3]-transform.bounds[1]))*.06
        for x, flip in ((l-width*.12-margin,False), (r-width*.88+margin,True)):
            if ('right' if flip else 'left') in CLEAR_CORNERS.get((self.region,key), ()):
                continue
            if ('right' if flip else 'left') in RECESSED_CORNERS.get((self.region,key), ()):
                x += (1 if flip else -1)*(width*.16+(r-l)*.035)
            bounds = (x,top-height,x+width,top)
            bounds = parallax_bounds(bounds, transform.center, origin, 'front')
            if intersects(bounds, transform.bounds):
                tinted(image, transform, bounds, opacity, (202,212,224), flip_x=flip)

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
                tinted(image, transform, (l+col*w, b+row*h, l+(col+1)*w, b+(row+1)*h),
                       opacity, (139,157,178))
