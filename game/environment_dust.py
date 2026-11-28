"""노출된 이동면과 부품의 턱·배선 틈에 붙는 먼지. 좌표는 각 부품에 고정한다."""

from functools import lru_cache
import json
from pathlib import Path

from game_framework import draw_image

from .environment_edges import _row, _union, _without
from .environment_platforms import _draw_face


# 위치는 방 너비·높이에 대한 선호 지점이다. 가장 가까운 실제 상면으로 옮긴다.
# 흡기에는 말려 붙은 섬유가 있고, 출력 접점의 평탄한 이동로에는 낮은 자국만 남는다.
PATTERNS = {
    'power': ((.12,.30,210,3), (.36,.24,238,1), (.64,.59,188,4), (.88,.18,230,1), (.51,.76,170,2)),
    'storage': ((.16,.31,235,3), (.48,.27,225,1), (.81,.48,190,4), (.66,.70,175,2)),
    'cooling': ((.10,.20,265,2), (.36,.44,216,4), (.66,.21,272,3), (.86,.57,223,1), (.53,.76,190,2)),
    'training': ((.14,.46,223,3), (.49,.37,217,1), (.83,.36,196,4), (.68,.64,185,2)),
}

# (왼쪽, 먼지가 닿는 높이, 폭, 모양). 높이는 이미지 위에서 아래로 잰 비율이다.
# 각 부품의 실제 어깨·바닥 턱·홈에만 둔다. 빈 실루엣 위에 임의로 흩뿌리지 않는다.
COMPONENT_DUST = {
    'ac-inlet': ((.01,.10,.07,1), (.10,.89,.29,2), (.73,.85,.18,3)),
    'fan-baffle': ((.02,.08,.09,3), (.12,.84,.27,2), (.48,.33,.35,4)),
    'emi-filter': ((.05,.10,.23,4), (.36,.18,.17,1), (.13,.83,.41,2)),
    'transformer': ((.24,.06,.36,4), (.66,.86,.27,3), (.07,.88,.23,2)),
    'isolation-slot': ((.39,.12,.22,1), (.06,.73,.25,4), (.70,.73,.23,3)),
    'aux-bobbin': ((.12,.06,.18,4), (.13,.82,.34,2), (.60,.85,.29,3)),
    'bulk-cap': ((.34,.12,.18,4), (.58,.45,.13,4), (.73,.62,.20,1), (.03,.89,.28,2)),
    'pfc-choke': ((.46,.09,.17,3), (.05,.74,.19,4), (.32,.88,.28,2), (.80,.74,.12,4)),
    'solder-side': ((.06,.09,.25,4), (.40,.81,.29,2), (.73,.10,.22,1)),
    'busbar-bend': ((.17,.09,.26,4), (.33,.34,.22,4), (.08,.84,.33,2)),
    'earth-lug': ((.25,.30,.13,3), (.44,.60,.22,2), (.64,.80,.27,4)),
    'rectifier-fins': ((.26,.07,.10,3), (.52,.22,.08,4), (.13,.86,.31,2), (.64,.85,.21,1)),
    'harness-guide': ((.22,.14,.22,2), (.62,.17,.22,3), (.13,.80,.24,1)),
    'secondary-foil': ((.17,.08,.34,3), (.64,.83,.21,1), (.09,.83,.26,2)),
    'feedback-board': ((.51,.10,.24,4), (.12,.87,.24,2), (.64,.81,.20,1)),
    'atx-socket': ((.37,.19,.23,4), (.65,.12,.23,3), (.12,.80,.30,2)),
    'rectifier': ((.13,.08,.35,1), (.10,.85,.35,2), (.64,.85,.27,3)),
    'output-choke': ((.44,.06,.18,3), (.30,.84,.32,2), (.07,.81,.16,4)),
    'filter-bank': ((.16,.10,.22,4), (.42,.25,.20,1), (.67,.38,.16,4), (.27,.86,.31,2)),
    'distribution-bar': ((.33,.10,.23,1), (.13,.81,.28,2), (.68,.37,.17,3)),
    'distribution-board': ((.21,.29,.27,4), (.66,.28,.20,3), (.09,.86,.34,2)),
    'harness-sockets': ((.17,.34,.23,1), (.63,.36,.23,3), (.39,.86,.22,2)),
    'sink': ((.14,.07,.05,3), (.32,.07,.05,1), (.51,.07,.05,3), (.19,.82,.35,2), (.72,.79,.19,1)),
    'fan-frame': ((.17,.06,.43,1), (.12,.95,.22,2), (.64,.95,.22,3)),
    'air-guide': ((.07,.92,.29,2), (.67,.81,.18,4)),
    'exhaust': ((.18,.30,.12,3), (.45,.60,.13,2), (.77,.86,.16,1)),
    'start-resistor': ((.20,.10,.08,3), (.46,.28,.36,4), (.22,.88,.30,2)),
    'standby-transformer': ((.15,.08,.22,1), (.63,.10,.22,4), (.30,.84,.32,2)),
    'standby-leads': ((.39,.20,.17,4), (.12,.49,.17,1), (.70,.41,.15,2)),
    'optocoupler': ((.32,.07,.28,1), (.11,.83,.26,2), (.65,.83,.22,3)),
}

LINT = ('lint-mat', 'lint-web', 'lint-clumps', 'lint-residue')


@lru_cache(maxsize=1)
def _component_surfaces():
    path = Path(__file__).resolve().parents[1]/'assets/levels/layered/component-dust.json'
    return json.loads(path.read_text(encoding='utf-8'))


def draw_component_dust(region, name, bounds, textures, transform, opacity, color):
    left, bottom, right, top = bounds
    width, height = right-left, top-bottom
    groups = {}
    for shape,l,b,r,t,u0,u1 in _component_surfaces().get(region+'/'+name, {}).get('quads', ()):
        groups.setdefault(shape,[]).append((left+l*width,top-b*height,left+r*width,top-t*height,u0,u1,1.))
    for shape,quads in groups.items():
        _draw_face(textures(LINT[shape-1]), transform, quads, opacity, color)


@lru_cache(maxsize=80)
def deposits(region, key, room, solids, ceilings, footprint):
    left, bottom, right, top = room
    floors = {}
    for a,b,c,y in solids:
        if (a,b,c,y) in ceilings or y < bottom or y > top-65 or c < left or a > right:
            continue
        floors.setdefault(y, []).append((max(left,a), min(right,c)))
    exposed = []
    for y, spans in floors.items():
        clear = _without(_union(spans), _row(solids, y + 4))
        if footprint:
            # 케이스 바깥의 수평 뚜껑과 방 너머의 가짜 착지선을 제외한다.
            interiors = _row(footprint, y + 4)
            clear = [(max(a,l), min(c,r)) for a,c in clear for l,r in interiors if a < r and l < c]
        exposed.extend((a,y,c) for a,c in clear if c-a >= 110)
    variation = sum((i+1)*ord(c) for i,c in enumerate(key))
    chosen = []
    pattern = PATTERNS[region]
    if (region,key) == ('power','sump'):
        # 가로 모선의 양쪽 절곡부에 얇게 남고 중앙의 접촉부는 비어 있다.
        pattern = ((.27,.42,138,3), (.49,.55,109,1), (.78,.33,96,4), (.13,.16,111,1))
    for i,(u,v,width,shape) in enumerate(pattern):
        shift = ((variation >> (i*2)) % 9-4)*.012
        x = left+(u+shift)*(right-left)
        target_y = bottom+v*(top-bottom)
        options = []
        for a,y,c in exposed:
            w = min(width, c-a-18)
            start = min(max(x-w/2, a+9), c-w-9)
            if any(abs(y-b) < 60 and start < r+60 and l < start+w+60 for l,b,r,*_ in chosen):
                continue
            options.append((abs(start+w/2-x)+1.45*abs(y-target_y),start,y,start+w))
        if options:
            _,a,y,c = min(options)
            chosen.append((a,y,c,shape,(variation+i)%2==0))
    return tuple(chosen)


def draw_dust(layout, textures, transform, opacity):
    l,b,r,t = transform.bounds
    for left,base,right,shape,flip in layout:
        if right < l or left > r or base > t or base+32 < b:
            continue
        image = textures('dust-film')
        height = min(12, max(5, (right-left)*image.h/image.w))
        draw_image(image, transform, (left,base-2,right,base-2+height), opacity*.82, flip_x=flip)
