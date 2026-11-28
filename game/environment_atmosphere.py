"""먼 배경의 초점과 같은 케이스 안의 낮은 채도·부유 먼지."""

from ctypes import byref, c_ubyte
from math import floor, sin

import pico2d.pico2d as pico

from engine.rendering.drawing import _sdl
from game_framework import draw_image, draw_rect


def tinted(image, transform, bounds, opacity, color, **kwargs):
    previous = [c_ubyte() for _ in range(3)]
    _sdl(pico.SDL_GetTextureColorMod(image.texture, *[byref(c) for c in previous]))
    try:
        _sdl(pico.SDL_SetTextureColorMod(image.texture, *color))
        draw_image(image, transform, bounds, opacity, **kwargs)
    finally:
        _sdl(pico.SDL_SetTextureColorMod(image.texture, *[c.value for c in previous]))


def distant(image, transform, bounds, opacity):
    # 불투명 원경의 3×3 가중 평균. 지형·워든과 최종 2픽셀 격자는 흐리지 않는다.
    total = 0
    l, b, r, t = bounds
    for dx, dy, weight in ((0,0,4), (-4,0,2), (4,0,2), (0,-4,2), (0,4,2),
                           (-4,-4,1), (4,-4,1), (-4,4,1), (4,4,1)):
        total += weight
        tinted(image, transform, (l+dx,b+dy,r+dx,t+dy), opacity*weight/total, (188,192,195))
    draw_rect(transform, transform.bounds, (57,57,54), opacity*.12)


def airborne(region, key, room, transform, elapsed, opacity):
    """월드에 고정된 낮은 밀도의 섬유. 방마다 위상이 다르고 화면 경계에서 생성하지 않는다."""
    l, b, r, t = transform.bounds
    origin = ((room[0]+room[2])/2, (room[1]+room[3])/2)
    if region == 'training':
        # 세 구간이 연속된 월드이므로 경계를 걸어도 같은 섬유가 이어져야 한다.
        origin = (0, origin[1])
        key = ''
    cx, cy = transform.center
    shift_x, shift_y = (cx-origin[0])*.28, (cy-origin[1])*.28
    seed = sum((i+1)*ord(c) for i,c in enumerate(region+key))
    drift = elapsed*(9 if region == 'cooling' else 3)
    cell = 150
    for row in range(floor((b-shift_y)/cell)-1, floor((t-shift_y)/cell)+2):
        for col in range(floor((l-shift_x-drift)/cell)-1, floor((r-shift_x-drift)/cell)+2):
            n = (col*73856093 ^ row*19349663 ^ seed) & 0xffff
            if n % 4 == 0:
                continue
            x = col*cell + n%113 + drift + shift_x
            y = row*cell + (n//113)%131 + 6*sin(elapsed*.31+n) + shift_y
            if l < x < r and b < y < t:
                alpha = (.12 + .10*(.5+.5*sin(elapsed*.6+n))) * opacity
                draw_rect(transform, (x,y,x+(4 if n%5 == 0 else 2),y+2), (142,137,121), alpha)
