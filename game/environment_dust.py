"""방의 실제 노출된 상면에 얇은 퇴적물의 바닥선을 붙인다."""

from functools import lru_cache

from game_framework import draw_image

from .environment_edges import _row, _union, _without


# 위치는 방 너비·높이에 대한 선호 지점이다. 가장 가까운 실제 상면으로 옮긴다.
# 흡기에는 말려 붙은 섬유가 있고, 출력 접점의 평탄한 이동로에는 낮은 자국만 남는다.
PATTERNS = {
    'power': ((.17,.30,115,3), (.45,.24,139,1), (.74,.59,112,4), (.88,.18,100,1)),
    'storage': ((.20,.31,140,3), (.58,.27,125,1), (.84,.48,92,4)),
    'cooling': ((.12,.20,165,2), (.40,.44,136,4), (.69,.21,172,3), (.86,.57,123,1)),
    'training': ((.19,.46,143,3), (.56,.37,127,1), (.83,.36,96,4)),
}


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
        image = textures('settled-dust-'+str(shape))
        height = min(29, max(7, (right-left)*image.h/image.w))
        draw_image(image, transform, (left,base-1,right,base-1+height), opacity*.88, flip_x=flip)
