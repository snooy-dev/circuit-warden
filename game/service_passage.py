"""PSU 절곡판 사이의 양방향 통로. 치수와 진입 방향은 월드 좌표 기준이다."""

from dataclasses import dataclass, field
from ctypes import byref, c_int

import pico2d.pico2d as pico
from engine.rendering.drawing import _sdl

from game_framework import GameObject, RenderItem, draw_image, draw_rect
from .charge import MAX_CAST_CHARGES
from .character import BODY_HEIGHT, MOVE_KEYS
from .room_camera import EXIT_REVEAL, ExitView


def draw_passage_shade(transform, bounds, opacity, side=0, color=(8, 11, 15)):
    """통로의 내부만 어둡게 하고 개구부의 위·아래에 직사각형 경계를 남기지 않는다."""
    l, b, r, t = bounds
    columns = ((0, 0), (.5, 1), (1, 0)) if not side else ((0, side < 0), (1, side > 0))
    rows = ((0, 0), (.22, 1), (.78, 1), (1, 0))
    vertices = (pico.SDL_Vertex*(len(columns)*len(rows)))()
    indices = []
    for row, (v, ay) in enumerate(rows):
        for col, (u, ax) in enumerate(columns):
            x, y = transform.point(l+(r-l)*u, b+(t-b)*v)
            i = row*len(columns)+col
            vertices[i] = pico.SDL_Vertex(pico.SDL_FPoint(x,y),
                pico.SDL_Color(*color,round(255*opacity*ax*ay)), pico.SDL_FPoint(0,0))
            if row < len(rows)-1 and col < len(columns)-1:
                j = i+len(columns)
                indices.extend((i,i+1,j+1,i,j+1,j))
    blend = c_int()
    _sdl(pico.SDL_GetRenderDrawBlendMode(pico.renderer, byref(blend)))
    try:
        _sdl(pico.SDL_SetRenderDrawBlendMode(pico.renderer, pico.SDL_BLENDMODE_BLEND))
        _sdl(pico.SDL_RenderGeometry(pico.renderer, None, vertices, len(vertices),
                                   (c_int*len(indices))(*indices), len(indices)))
    finally:
        _sdl(pico.SDL_SetRenderDrawBlendMode(pico.renderer, blend.value))


@dataclass(frozen=True)
class Mouth:
    destination: str
    x: float
    feet: float
    side: int
    edge: float
    ceiling: float

    def depth(self, x):
        return (x - self.x) * self.side

    def distance_to_edge(self, player):
        leading_edge = player.hurt_box[2] if self.side > 0 else player.hurt_box[0]
        return (self.edge - leading_edge) * self.side

    def view(self, player):
        inset = player.body.bounds[2] if self.side > 0 else -player.body.bounds[0]
        reveal = min(EXIT_REVEAL, max(0, self.depth(self.edge) - inset))
        return ExitView(self.destination, 0, self.x + self.side * reveal, self.side,
                        self.feet, self.ceiling)

    def entered(self, player):
        return (player.hp > 0 and player.grounded and abs(player.y - self.feet) <= 10
                and player.move_direction == self.side
                and (player.x - self.view(player).edge) * self.side >= 0)

    def nearby(self, player):
        return (player.grounded and abs(player.y - self.feet) <= 10
                and -74 <= self.depth(player.x) <= self.depth(self.edge))

    def land(self, player):
        player.arrive_at_charge((self.view(player).edge - self.side, self.feet + BODY_HEIGHT/2))
        player.facing = -self.side


@dataclass
class ServiceRun:
    power: dict = field(default_factory=dict)
    visited: set = field(default_factory=set)
    enemy_hp: tuple = ()
    region_enemy_hp: dict = field(default_factory=dict)
    standby_enemy_hp: tuple = ()
    opened: set = field(default_factory=set)
    completed: bool = False
    hp: int = 0
    induction: bool = False
    buffer: bool = False
    held: set = field(default_factory=set)
    screen_feet_y: float | None = None
    cast_cooldown: float = 0.0
    cast_charges: int = MAX_CAST_CHARGES

    def leave(self, level):
        player = level.player
        self.hp, self.induction = player.hp, player.induction_jump
        self.held = player.pressed & MOVE_KEYS
        self.cast_charges, self.cast_cooldown = level.cast_charges, level._cast_cooldown

    def restore(self, level):
        player = level.player
        player.hp = self.hp
        player.induction_jump = self.induction
        player.pressed.update(self.held)
        level.cast_charges, level._cast_cooldown = self.cast_charges, self.cast_cooldown


def region_mouths(key, room):
    ports = dict(room.exits)
    if key == 'S01':
        ports['power-output'] = (93, room.terrain[0][3])
    mouths = []
    for dest, (x,y) in ports.items():
        left = x < room.size[0]/2
        top = min((other_y-6 for other_x, other_y in ports.values()
                   if (other_x < room.size[0]/2) == left and other_y > y), default=room.size[1])
        mouths.append(Mouth(dest,x,y,-1 if left else 1,0 if left else room.size[0],top))
    return mouths


def power_mouths(layout):
    def left_mouth(destination, room, x, feet):
        left, _, _, top = layout.rooms[room]
        # 바닥을 끝막는 판재 안쪽 면에 워든이 닿는다.
        edge = next(r for l,b,r,t in layout.rims[room] if l == left and b <= feet < t)
        return Mouth(destination, x, feet, -1, edge, top)

    x, y = layout.output
    intake = layout.start_room
    return (left_mouth('S01', 'output-terminal', x, y-BODY_HEIGHT/2),
            left_mouth('standby', intake, layout.rooms[intake][0]+100, layout.player_start[1]))


def power_seams(layout):
    return tuple((first, second, layout.passage_bounds[first, second])
                 for first, second, _, _, _, axis in layout.passages if axis == 'v')


def standby_mouth():
    from .training_map import PLATFORMS, TOP
    surface = max(PLATFORMS, key=lambda rect: rect[2])
    return Mouth('power-intake', surface[2]-72, surface[3], 1, surface[2], TOP)


class PassageArt(GameObject):
    def __init__(self, mouths, images, *, material, seams=()):
        super().__init__()
        self.mouths = mouths
        self.texture = images.load('levels/environment/structure/passage-mouth.png')._borrow()
        self.stock = images.load('levels/layered/power/case-stock.png')._borrow()
        self.material = material
        self.seams = seams
        self.arrival = self.shadow = 0.

    def update(self, dt):
        self.arrival = max(0., self.arrival-dt/.26)

    def draw_shell(self, transform, opacity):
        for m in self.mouths():
            # 후면 측벽은 개방측에서 높고 셸 안쪽에서 낮다. 접힌 모서리 위는
            # 해당 문에 할당된 천장까지 한 면으로 차폐하고, 윗층 출구는 비워 둔다.
            nose, end = m.x-88*m.side, m.edge
            if max(nose,end) < transform.bounds[0] or min(nose,end) > transform.bounds[2]:
                continue
            near = min(m.feet+250, m.ceiling-8)
            far = min(m.feet+138, near-8)
            columns = []
            for u, drop in ((0.,0.), (.15,.10), (.64,.80), (1.,1.)):
                x = nose+(end-nose)*u
                lip = near+(far-near)*drop
                columns.append((x,lip))
            color = pico.SDL_Color(128,141,149,round(opacity*255))
            indices = (c_int*18)(0,1,3,0,3,2,2,3,5,2,5,4,4,5,7,4,7,6)
            vertices = (pico.SDL_Vertex*8)()
            for i,(x,lip) in enumerate(columns):
                u = (x-nose)/(end-nose)
                for j,y in enumerate((lip,m.ceiling)):
                    px, py = transform.point(x,y)
                    v = (m.ceiling-y)/max(1,m.ceiling-far)
                    vertices[2*i+j] = pico.SDL_Vertex(pico.SDL_FPoint(px,py),color,
                                                       pico.SDL_FPoint(.1+.78*u,.08+.82*v))
            _sdl(pico.SDL_RenderGeometry(pico.renderer,self.stock.texture,vertices,8,indices,18))
            # 경사진 안쪽 절곡부에만 얇은 실제 단면이 드러난다.
            color = pico.SDL_Color(210,218,217,round(opacity*255))
            for i,(x,lip) in enumerate(columns):
                for j,y in enumerate((lip,lip+min(13,m.ceiling-lip))):
                    px,py = transform.point(x,y)
                    u = (x-nose)/(end-nose)
                    vertices[2*i+j] = pico.SDL_Vertex(pico.SDL_FPoint(px,py),color,
                                                       pico.SDL_FPoint(.12+.65*u,.76-.38*j))
            _sdl(pico.SDL_RenderGeometry(pico.renderer,self.material().texture,vertices,8,indices,18))

    def draw(self, transform, opacity):
        vl, vb, vr, vt = transform.bounds
        actor = self.level.player
        dark = self.arrival
        room = self.level.layout._visible_room() if self.seams else None
        for first, second, (left, floor, right, roof) in self.seams:
            if room not in (first, second):
                continue
            if vr <= left or right <= vl or vt <= floor or roof <= vb:
                continue
            # 연속된 두 방은 같은 통로 안쪽에만 그림자를 드리운다. 발밑과 출구 끝은 계속 보인다.
            draw_passage_shade(transform, (left,floor,right,roof), opacity*.24)
        for m in self.mouths():
            end = m.edge
            l, r = sorted((m.x-88*m.side, end))
            b, t = m.feet, m.feet+136
            if l >= vr or vl >= r or t <= vb or vt <= b:
                continue
            draw_passage_shade(transform, (l,b+2,r,t), opacity*.36, m.side)
            if abs(actor.y-b) < 48:
                dark = max(dark, max(0., 1-abs(m.distance_to_edge(actor))/87)*(1-abs(actor.y-b)/48))
            # 뒷벽 가장자리의 짧은 플랜지만 노출된다. 워든은 그 앞을 지난다.
            width = self.texture.w//5
            border = sorted((end, end-m.side*width*138/self.texture.h))
            draw_image(self.texture, transform, (border[0],b,border[1],t+3), opacity*.75,
                       source=(self.texture.w-width,0,width,self.texture.h), flip_x=m.side < 0)
        self.shadow = dark

    def draw_shadow(self, transform, opacity):
        dark = self.shadow
        if dark:
            # 통로 자체의 그림자는 유지하되 화면 전체가 꺼져 착지면을 잃지 않게 한다.
            draw_rect(transform, transform.bounds, (6,9,14), opacity*dark*.28)

    def draw_light(self, transform, opacity):
        """개구부의 안쪽 빛과 바닥 반사로 실제 이동할 방향을 표시한다."""
        layout = getattr(self.level, 'layout', None)
        for m in self.mouths():
            locked = bool(layout and hasattr(layout, 'gate') and layout.locked(layout.gate(m.destination)))
            color = (194, 112, 61) if locked else (166, 212, 218)
            l, r = sorted((m.x-120*m.side, m.edge))
            top = min(m.feet+132, m.ceiling-8)
            draw_passage_shade(transform, (l,m.feet,r,top), opacity*(.16 if locked else .40), m.side, color)
            draw_passage_shade(transform, (l,m.feet,r,m.feet+16), opacity*.55, m.side, color)
        if not self.seams:
            return
        room = layout._visible_room()
        for first, second, kind, map_x, map_y, axis in layout.passages:
            if room not in (first, second):
                continue
            l,b,r,t = layout.passage_bounds[first, second]
            locked = (kind == 'shutter' and not layout.power_restored
                      or kind == 'boss-shutter' and not layout.boss_defeated
                      or kind == 'hatch' and not layout.hatch_released)
            color = (194,112,61) if locked else (166,212,218)
            strength = opacity*(.16 if locked else .38)
            def light(view, alpha, bounds=(l,b,r,t), axis=axis, color=color, strength=strength):
                left,bottom,right,top = bounds
                draw_passage_shade(view, bounds, strength*alpha, color=color)
                if axis == 'v':
                    draw_passage_shade(view, (left,bottom,right,bottom+16), .55*alpha, color=color)
            layout.scenery.draw_in_room(room, light, transform, 1.)

    def render_items(self):
        return (RenderItem(self.draw_shell, draw_order=-4), RenderItem(self.draw, draw_order=-4),
                RenderItem(self.draw_light, draw_order=-3),
                RenderItem(self.draw_shadow, draw_order=2))
