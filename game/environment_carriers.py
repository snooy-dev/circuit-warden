"""독립된 부품 끝이 체결되는 판재. 왼쪽·아래 좌표는 방의 왼쪽 아래 기준이다."""

from dataclasses import dataclass

from game_framework import draw_image


@dataclass(frozen=True)
class Carrier:
    left: int
    bottom: int
    width: int
    angle: int = 0
    flip: bool = False


# 이 방의 턱은 실제 기계 원화 위에 물린다. 카메라가 움직여도 체결점이 유지된다.
MOUNTED_BAYS = {
    ('power', 'intake'), ('power', 'gauge'), ('power', 'core'), ('power', 'braid'),
    ('power', 'balcony'), ('power', 'porcelain'), ('power', 'breaker'),
    ('power', 'spindle'), ('power', 'kiln'), ('power', 'earth'),
    ('cooling', 'C03'), ('cooling', 'C06'),
}


# 긴 측판의 잘린 면은 방의 외벽 또는 다른 실장 부품 안쪽에 들어간다.
CARRIERS = {
    ('power', 'rift'): (Carrier(95, 20, 750),),
    ('power', 'core'): (Carrier(-115, -56, 675), Carrier(-145, 1134, 745)),
    ('power', 'spindle'): (Carrier(25, 95, 805),),
    ('power', 'kiln'): (Carrier(660, 40, 780),),
    ('power', 'ring'): (Carrier(260, 170, 610, 90), Carrier(1120, 85, 735, -90, True)),
    ('power', 'earth'): (Carrier(105, -14, 740, 0, True),),
}


def draw_carriers(region, key, room, image_named, transform, opacity):
    left, bottom = room[:2]
    vl, vb, vr, vt = transform.bounds
    for carrier in CARRIERS.get((region, key), ()):
        image = image_named('part-carrier')
        width = carrier.width
        height = width*image.h/image.w
        l, b = left+carrier.left, bottom+carrier.bottom
        w, h = (height, width) if carrier.angle else (width, height)
        r, t = l+w, b+h
        if vl < r and l < vr and vb < t and b < vt:
            cx, cy = (l+r)/2, (b+t)/2
            draw_image(image, transform, (cx-width/2,cy-height/2,cx+width/2,cy+height/2),
                       opacity, flip_x=carrier.flip, angle=carrier.angle)
