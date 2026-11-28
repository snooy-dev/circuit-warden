"""방별 후판 단면과 앞 케이스의 체결 위치. 길이는 월드 단위다."""

from dataclasses import dataclass

from .environment_platforms import WalkSection


# 열린 통로의 위에는 덮개 일부만 보인다. 시작·끝은 방 너비 비율, 길이는 천장 아래 돌출 깊이다.
COVERS = {
    ('storage', 'S01'): (-.12, .45, 82), ('storage', 'S02'): (.72, 1.16, 86),
    ('storage', 'S03'): (-.10, .66, 110), ('storage', 'S04'): (.69, 1.12, 76),
    ('storage', 'S05'): (-.12, .42, 98), ('storage', 'S06'): (.63, 1.14, 90),
    ('storage', 'S08'): (.68, 1.12, 85),
    ('cooling', 'C01'): (-.12, .43, 112), ('cooling', 'C02'): (.70, 1.15, 79),
    ('cooling', 'C03'): (-.09, .45, 96), ('cooling', 'C04'): (.66, 1.14, 96),
    ('cooling', 'C05'): (-.12, .60, 122), ('cooling', 'C06'): (.63, 1.14, 76),
    ('cooling', 'C08'): (.58, 1.16, 105),
    ('training', 'left'): (-.12, .48, 104), ('training', 'center'): (.69, 1.05, 100),
    ('training', 'right'): (.69, 1.16, 98),
}

# 후방 케이스에 매달린 배선과 덮개. 중심은 방 너비 비율이고, 상단은 방 천장에 묻는다.
HANGERS = {
    ('power', 'rift'): (.37, 1100, -18),
    ('power', 'core'): (.66, 1000, -12),
    ('power', 'sump'): (.78, 680, -12),
    ('power', 'needle'): (.63, 810, -16),
    ('storage', 'S01'): (.21, 740, -18),
    ('storage', 'S03'): (.66, 930, -18),
    ('storage', 'S06'): (.31, 850, -12),
    ('cooling', 'C02'): (.28, 890, -16),
    ('cooling', 'C04'): (.30, 960, -12),
    ('cooling', 'C06'): (.73, 820, -16),
    ('training', 'right'): (.71, 630, -12),
}

# 워든이 직접 밟는 부품. 높이는 월드 단위, 폭은 실제 착지 가능한 구간에서 얻는다.
# 조립된 몸체의 끝은 남기고 길이가 다른 부분만 가운데 단면에서 조절한다.
FAN_RETURN = WalkSection('walk-fan-return', 26)
BOBBIN = WalkSection('walk-bobbin', 56, (.30, .16))
BOARD = WalkSection('walk-board', 26)
BUS = WalkSection('walk-busbar', 34)
FERRITE = WalkSection('walk-ferrite', 41)
SADDLE = WalkSection('walk-saddle', 45, (.27, .19))
POWER_FIN = WalkSection('walk-fin', 49, (.19, .26))
SOCKET = WalkSection('walk-socket', 39)
CASTING = WalkSection('walk-casting', 39)
PARK = WalkSection('walk-head-ramp', 42, (.26, .14))
CONTACT = WalkSection('walk-connector', 32)
BEARING = WalkSection('walk-bearing', 48)
SHROUD = WalkSection('walk-shroud', 38)
FIN = WalkSection('walk-fin', 57, (.30, .16))
SPREADER = WalkSection('walk-spreader', 35)
DUCT = WalkSection('walk-duct', 39, (.15, .24))
CONTROL = WalkSection('walk-board', 27)
JAW = WalkSection('walk-cradle', 47)
PROBE = WalkSection('walk-probe', 36)
HEADER = WalkSection('walk-header', 36)

WALK_FACES = {
    'power': {
        'intake': FAN_RETURN, 'rift': FAN_RETURN, 'gauge': BOARD,
        'core': FERRITE, 'archive': BOARD, 'spindle': BOBBIN,
        'catch': BOARD, 'ring': FERRITE, 'braid': BOARD, 'sump': BUS,
        'earth': BUS, 'kiln': POWER_FIN, 'balcony': BOARD, 'needle': SADDLE,
        'pocket': SADDLE, 'crown': FERRITE, 'porcelain': BOARD, 'breaker': BUS,
        'load-test-chamber': POWER_FIN, 'output-terminal': SOCKET,
    },
    'storage': {'S01': CONTACT, 'S02': CASTING, 'S03': BEARING, 'S04': CONTACT,
                'S05': CASTING, 'S06': PARK, 'S07': BEARING, 'S08': CONTACT},
    'cooling': {'C01': DUCT, 'C02': SHROUD, 'C03': FIN, 'C04': DUCT,
                'C05': SPREADER, 'C06': DUCT, 'C07': SHROUD, 'C08': SPREADER},
    'training': {'left': PROBE, 'center': CONTROL, 'right': JAW},
}


def walk_section_for(region, key, bounds, room):
    left, _, right, top = bounds
    center = (left + right) / 2
    if region == 'training':
        # 훈련장의 물리 공간은 연속된다. 카메라가 넘어갈 때 경계의 기판 재질을 보존한다.
        key = 'left' if center < -640 else 'right' if center >= 640 else 'center'
        if key == 'right' and right-left < 180:
            return HEADER
    if region == 'power':
        # 보빈 아래로 실제 권선이 드러나는 층만 절연지와 구리를 노출한다.
        if key == 'core' and .40 < (top-room[1])/(room[3]-room[1]) < .47 and center < room[0]+.62*(room[2]-room[0]):
            return BOBBIN
        if key == 'needle' and top < room[1] + (room[3]-room[1])*.39:
            return SOCKET
    if region == 'storage' and key == 'S02' and center > 1250:
        return PARK
    if region == 'cooling' and key == 'C03' and top <= 265:
        return SPREADER
    return WALK_FACES[region][key]


@dataclass(frozen=True)
class Bay:
    section: str
    adjacent: str
    width: int
    center: float
    front: tuple
    lift: int = 0
    far: str = 'far'


# 후판은 방 바닥에서 시작한다. center는 주 단면 중심의 방 너비 비율이다.
# 옆 단면은 같은 밑틀에서 이어진다. lift는 뒤쪽 하우징이 놓이는 단차다.
# 전경은 (부품, 방 너비 비율, 높이 비율, 부품 높이) 순서다.
COMPOSITIONS = {
    # 흡기와 인렛이 만나는 후면 철판에서 시작해 필터 기판·주변압기·2차측 출력으로 이동한다.
    ('power', 'intake'): Bay('ac-inlet', 'emi-filter', 1260, .73, ('front', .13, .85, 195), lift=88),
    ('power', 'rift'): Bay('fan-baffle', 'ac-inlet', 1140, .38, ('front-1', .90, .88, 146), lift=465),
    ('power', 'gauge'): Bay('emi-filter', 'pfc-choke', 1050, .51, ('front', .10, 1.06, 154), lift=35),
    ('power', 'core'): Bay('transformer', 'pfc-choke', 1040, .40, ('front', .125, .675, 200), 520, 'far-primary'),
    ('power', 'archive'): Bay('isolation-slot', 'transformer', 870, .43, ('front', .09, .94, 146), 92, 'far-primary'),
    ('power', 'spindle'): Bay('aux-bobbin', 'transformer', 860, .50, ('front-1', .96, 1.02, 122), 12, 'far-primary'),
    ('power', 'catch'): Bay('bulk-cap', 'emi-filter', 940, .49, ('front', .02, .94, 166), lift=-32),
    ('power', 'ring'): Bay('pfc-choke', 'bulk-cap', 1130, .38, ('front-1', .94, .95, 178), 72, 'far-primary'),
    ('power', 'braid'): Bay('solder-side', 'earth-lug', 1100, .49, ('front', .09, 1.03, 110), lift=80),
    ('power', 'sump'): Bay('busbar-bend', 'solder-side', 1250, .47, ('front-1', .96, .94, 157), 48, 'far-harness'),
    ('power', 'earth'): Bay('earth-lug', 'solder-side', 960, .57, ('front', .06, .95, 156), lift=105),
    ('power', 'kiln'): Bay('rectifier-fins', 'pfc-choke', 1070, .43, ('front-1', .74, .89, 146), 118, 'far-primary'),
    ('power', 'balcony'): Bay('bulk-cap', 'feedback-board', 900, .36, ('front', .10, 1.02, 148), -48, 'far-output'),
    ('power', 'needle'): Bay('harness-guide', 'atx-socket', 1210, .57, ('front-1', .20, .86, 147), 198, 'far-harness'),
    ('power', 'pocket'): Bay('harness-guide', 'atx-socket', 870, .36, ('front-1', .93, 1.37, 120), 53, 'far-harness'),
    ('power', 'crown'): Bay('secondary-foil', 'busbar-bend', 890, .58, ('front', .04, .97, 148), -38, 'far-primary'),
    ('power', 'porcelain'): Bay('feedback-board', 'harness-guide', 720, .54, ('front-1', .94, .96, 119), -12, 'far-output'),
    ('power', 'breaker'): Bay('bulk-cap', 'busbar-bend', 710, .40, ('front', .07, 1.01, 118), -28, 'far-output'),
    ('power', 'load-test-chamber'): Bay('rectifier-fins', 'busbar-bend', 1050, .36, ('front', .03, .96, 132), -60, 'far-output'),
    ('power', 'output-terminal'): Bay('atx-socket', 'harness-guide', 800, .58, ('front-1', .93, 1.04, 94), -45, 'far-harness'),

    # 계기 / 기판 / 접점 / 크래들. 세 단면이 하나의 정비대에 물린다.
    ('training', 'left'): Bay('mid-2', 'mid-1', 1000, .46, ('front', .13, .95, 175), lift=122),
    ('training', 'center'): Bay('mid', 'mid-1', 880, .38, ('front-1', .83, .83, 159), lift=122),
    ('training', 'right'): Bay('mid-3', 'mid-2', 1000, .60, ('front-1', .89, .92, 174), lift=122),

    # 헤드와 축 / 모터와 플래터 / 접점 / 케이블 주차대
    ('storage', 'S01'): Bay('mid-2', 'mid-3', 1370, .66, ('front', .07, .96, 155), far='far-dock'),
    ('storage', 'S02'): Bay('mid', 'mid-1', 1260, .55, ('front-1', .93, .97, 182), lift=110),
    ('storage', 'S03'): Bay('mid-1', 'mid', 1510, .42, ('front', .12, .94, 136)),
    ('storage', 'S04'): Bay('mid-2', 'mid-3', 1220, .39, ('front-1', .96, .94, 139), far='far-dock'),
    ('storage', 'S05'): Bay('mid-1', 'mid', 1410, .67, ('front', .04, .91, 159)),
    ('storage', 'S06'): Bay('mid-3', 'mid', 1290, .62, ('front-1', .92, .99, 144), 36, 'far-dock'),
    ('storage', 'S07'): Bay('mid', 'mid-3', 1720, .38, ('front', .02, .91, 125)),
    ('storage', 'S08'): Bay('mid-3', 'mid-2', 1190, .51, ('front-1', .96, .90, 163), far='far-dock'),

    # 핀·열확산판 / 흡기 링 / 댐퍼 / 덕트 분기
    ('cooling', 'C01'): Bay('mid', 'mid-3', 1120, .57, ('front', .07, .96, 169)),
    ('cooling', 'C02'): Bay('mid-1', 'mid', 1580, .50, ('front-1', .88, .99, 191)),
    ('cooling', 'C03'): Bay('mid', 'mid-3', 1320, .44, ('front', .05, .84, 166), 75, 'far-duct'),
    ('cooling', 'C04'): Bay('mid-2', 'mid', 1510, .38, ('front-1', .96, .96, 152), far='far-duct'),
    ('cooling', 'C05'): Bay('mid-3', 'mid-2', 1490, .52, ('front', .07, .93, 174), far='far-duct'),
    ('cooling', 'C06'): Bay('mid-2', 'mid-1', 1510, .42, ('front-1', .94, .98, 146), far='far-duct'),
    ('cooling', 'C07'): Bay('mid-1', 'mid-3', 1610, .46, ('front', .03, .90, 135)),
    ('cooling', 'C08'): Bay('mid-3', 'mid', 1860, .54, ('front-1', .94, .92, 166)),
}
