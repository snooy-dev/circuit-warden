"""PSU 절곡판 사이의 양방향 통로. 치수와 진입 방향은 월드 좌표 기준이다."""

from dataclasses import dataclass, field
from ctypes import c_int

import pico2d.pico2d as pico
from engine.rendering.drawing import _sdl

from game_framework import GameObject, RenderItem, draw_image, draw_rect
from game_framework.drawing import draw_horizontal_gradient
from .character import BODY_HEIGHT, MOVE_KEYS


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

    def entered(self, player):
        # 점프로 경계를 넘어 끝벽에 닿았어도 통로 안에 착지하면 걸어 나갈 수 있다.
        return (player.hp > 0 and player.grounded and abs(player.y - self.feet) <= 10
                and player.move_direction == self.side
                and 14 <= self.depth(player.x) <= self.depth(self.edge))

    def nearby(self, player):
        return player.grounded and abs(player.y - self.feet) <= 10 and abs(player.x - self.x) <= 74

    def land(self, player):
        player.arrive_at_charge((self.x-self.side*42, self.feet+BODY_HEIGHT/2))
        player.facing = -self.side


@dataclass
class ServiceRun:
    power: dict = field(default_factory=dict)
    visited: set = field(default_factory=set)
    enemy_hp: tuple = ()
    opened: set = field(default_factory=set)
    completed: bool = False
    hp: int = 0
    induction: bool = False
    buffer: bool = False
    held: set = field(default_factory=set)

    def leave(self, player):
        self.hp, self.induction = player.hp, player.induction_jump
        self.held = player.pressed & MOVE_KEYS

    def restore_player(self, player):
        player.hp = self.hp
        player.induction_jump = self.induction
        player.pressed.update(self.held)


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
    # 출력 단자와 흡기 셸 모두 실제 연속 바닥 위에서 왼쪽으로 들어간다.
    x, y = layout.output
    outlet, intake = layout.rooms['output-terminal'], layout.rooms[layout.start_room]
    return (Mouth('S01', x, y-41.5, -1, outlet[0],outlet[3]),
            Mouth('standby', intake[0]+100, layout.player_start[1], -1,intake[0],intake[3]))


def power_seams(layout):
    seams = []
    for first, second, _, map_x, map_y, axis in layout.passages:
        x, y = layout._point(map_x, map_y)
        # 셸 충돌체의 실제 바닥과 천장 사이에 놓는다. 수직 샤프트의 점프 축은 비운다.
        faces = [rect.bounds for rect in layout.terrain if rect.bounds[0] <= x <= rect.bounds[2]]
        floor = max((t for _, _, _, t in faces if y-165 <= t <= y), default=y-95)
        roof = min((b for _, b, _, _ in faces if y < b <= y+200), default=y+95)
        seams.append((first, second, x, y, axis, floor, roof))
    return seams


def standby_mouth():
    from .training_map import PLATFORMS, RIGHT, TOP
    surface = max(PLATFORMS, key=lambda rect: rect[2])
    return Mouth('power-intake', surface[2]-72, surface[3], 1, RIGHT, TOP)


class PassageArt(GameObject):
    def __init__(self, mouths, images, *, material, seams=()):
        super().__init__()
        self.mouths = mouths
        self.texture = images.load('levels/layered/passage-mouth.png')._borrow()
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
            nose, end = m.x-88*m.side, m.edge+5*m.side
            if max(nose,end) < transform.bounds[0] or min(nose,end) > transform.bounds[2]:
                continue
            near = min(m.feet+250, m.ceiling-8)
            far = min(m.feet+138, near-8)
            columns = []
            for u, drop in ((0.,0.), (.15,.10), (.64,.80), (1.,1.)):
                x = nose+(end-nose)*u
                lip = near+(far-near)*drop
                columns.append((x,lip))
            color = pico.SDL_Color(230,235,240,round(opacity*255))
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
        for first, second, x, y, axis, floor, roof in self.seams:
            if room not in (first, second):
                continue
            along, across = (actor.x-x, actor.center[1]-y)
            if axis == 'h':
                along, across = across, along
            elif vl < x+105 and x-105 < vr and vb < roof and floor < vt:
                # 양쪽 방이 같은 내부 목을 그린다. 세로 선반·기둥으로 통행 폭을 닫지 않는다.
                for left, right, start, end in ((x-102,x,0,.48), (x,x+102,.48,0)):
                    draw_horizontal_gradient(transform, (left,floor,right,roof), (8,11,15),
                                             left_opacity=opacity*start, right_opacity=opacity*end)
                cap = max(4, self.texture.h//7)
                draw_image(self.texture, transform, (x-106,roof-5,x+106,roof+8), opacity,
                           source=(0,0,self.texture.w,cap))
            if abs(along) < 115 and abs(across) < 145:
                dark = max(dark, (1-abs(along)/115)*(1-abs(across)/145))
        for m in self.mouths():
            end = m.edge+5*m.side
            l, r = sorted((m.x-88*m.side, end))
            b, t = m.feet, m.feet+136
            if l >= vr or vl >= r or t <= vb or vt <= b:
                continue
            shade = opacity*.52
            draw_horizontal_gradient(transform, (l,b+2,r,t), (8,11,15),
                                     left_opacity=0 if m.side > 0 else shade,
                                     right_opacity=shade if m.side > 0 else 0)
            if abs(actor.y-b) < 48:
                dark = max(dark, max(0., 1-abs(m.depth(actor.x)-14)/87)*(1-abs(actor.y-b)/48))
            # 뒷벽 가장자리의 짧은 플랜지만 노출된다. 워든은 그 앞을 지난다.
            width = self.texture.w//5
            border = sorted((end, end-m.side*width*138/self.texture.h))
            draw_image(self.texture, transform, (border[0],b,border[1],t+3), opacity*.75,
                       source=(self.texture.w-width,0,width,self.texture.h), flip_x=m.side < 0)
        self.shadow = dark

    def draw_shadow(self, transform, opacity):
        dark = self.shadow
        if dark:
            draw_rect(transform, transform.bounds, (6,9,14), opacity*dark*.64)

    def render_items(self):
        return (RenderItem(self.draw_shell, draw_order=-4), RenderItem(self.draw, draw_order=-4),
                RenderItem(self.draw_shadow, draw_order=2))
