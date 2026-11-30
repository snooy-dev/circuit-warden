"""4번 채택 시안: 전하 3구와 소켓에 꽂힌 체력 코어. 화면 정수 픽셀로 출력한다."""

from game_framework import UITransform, draw_rect, draw_sprite


# 한 문자가 한 논리 픽셀이다. HUD 원화는 코드로 보존해 보간 없이 그린다.
CORE = (
    '...ooo....',
    '..ohhho...',
    '.ohhhhho..',
    'osfffffho.',
    'osffffffo.',
    'osffffffo.',
    'osffffffo.',
    'osffffffo.',
    'osffffffo.',
    'osffffffo.',
    'osffffffo.',
    'osffffffo.',
    'osffffffo.',
    'osffooffo.',
    'ooooctooo.',
    '....oo....',
)
LIVE = {'o': (15, 25, 39), 'h': (250, 248, 232), 'f': (235, 242, 231),
        's': (165, 209, 230), 'c': (88, 111, 155), 't': (139, 170, 200)}
EMPTY = {'o': (15, 25, 39), 'h': (68, 90, 115), 'f': (25, 42, 58),
         's': (51, 73, 96), 'c': (48, 65, 88), 't': (68, 90, 115)}
ORB_CENTERS = ((17, 10), (8, 25), (26, 25))


def _runs(rows):
    """같은 색의 인접 픽셀을 한 번에 그린다."""
    for y, row in enumerate(rows):
        x = 0
        while x < len(row):
            end = x + 1
            while end < len(row) and row[end] == row[x]:
                end += 1
            if row[x] != '.':
                yield row[x], (x, y, end, y + 1)
            x = end


CORE_RUNS = tuple(_runs(CORE))


def draw_gameplay_hud(level, viewport):
    """기존 장면 소유 전하 프레임을 빌려 쓰므로 추가 텍스처 수명이 없다."""
    vx, vy, width, height = viewport
    if min(width, height) <= 0:
        return
    scale = max(1, int(height // 360))
    margin = 12 * scale
    transform = UITransform((vx + margin, vy + margin, 118 * scale, 36 * scale), (118, 36))
    for index, center in enumerate(ORB_CENTERS):
        frame = level.charge_art.frame(0., float(index < level.cast_charges))
        draw_sprite(frame, transform, center, (28, 28))

    # 코어를 받치는 열린 소켓: 시안의 낮은 U형 받침만 유지한다.
    for bounds in ((38, 24, 40, 30), (40, 30, 114, 32), (114, 24, 116, 30)):
        draw_rect(transform, bounds, (15, 25, 39))
    for bounds in ((39, 24, 41, 29), (41, 29, 113, 31), (113, 24, 115, 29)):
        draw_rect(transform, bounds, (67, 89, 131))
    for index in range(level.player.MAX_HP):
        palette = LIVE if index < level.player.hp else EMPTY
        x, y = 43 + index * 14, 11
        for symbol, (left, top, right, bottom) in CORE_RUNS:
            draw_rect(transform, (x + left, y + top, x + right, y + bottom), palette[symbol])
