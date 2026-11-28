"""방별 후판 단면과 앞 케이스의 체결 위치. 길이는 월드 단위다."""

from dataclasses import dataclass

from .environment_platforms import WalkSection


# 잘린 긴 조립대 대신 완전한 부품을 쓰며, 비례를 유지한 채 뒤쪽 공간에 맞춘다.
COMPONENT_WIDTH = {
    'ac-inlet': .84, 'transformer': .58, 'pfc-choke': .52, 'fan-baffle': .91,
    'distribution-bar': .78, 'distribution-board': .64, 'filter-bank': .87,
    'output-choke': .67, 'solder-side': .58, 'isolation-slot': .60,
    'bulk-cap': .73, 'standby-leads': .84, 'atx-socket': .60,
    'emi-filter': .60, 'aux-bobbin': .55,
    'optocoupler': .45, 'standby-transformer': .58,
}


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
    ('training', 'left'): (-.12, .48, 26), ('training', 'center'): (.69, 1.05, 100),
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
OUTPUT_BUS = WalkSection('secondary-bus', 34)
BOARD_EDGE = WalkSection('board-edge', 24)
SOCKET_SILL = WalkSection('socket-sill', 35)
FOLDED_LIP = WalkSection('turned-lip', 37)
SHROUD = WalkSection('walk-shroud', 38)
SPREADER = WalkSection('walk-spreader', 35)
DUCT = WalkSection('walk-duct', 39, (.15, .24))


WALK_FACES = {
    'power': {
        'intake': FAN_RETURN, 'rift': FAN_RETURN, 'gauge': BOARD,
        'core': FERRITE, 'archive': BOARD, 'spindle': BOBBIN,
        'catch': BOARD, 'ring': FERRITE, 'braid': BOARD, 'sump': BUS,
        'earth': BUS, 'kiln': POWER_FIN, 'balcony': BOARD, 'needle': SADDLE,
        'pocket': SADDLE, 'crown': FERRITE, 'porcelain': BOARD, 'breaker': BUS,
        'load-test-chamber': POWER_FIN, 'output-terminal': SOCKET,
    },
    'storage': {'S01': FOLDED_LIP, 'S02': BOARD_EDGE, 'S03': BOARD_EDGE, 'S04': OUTPUT_BUS,
                'S05': OUTPUT_BUS, 'S06': OUTPUT_BUS, 'S07': SOCKET_SILL, 'S08': SOCKET_SILL},
    'cooling': {'C01': DUCT, 'C02': SHROUD, 'C04': DUCT,
                'C05': SPREADER, 'C06': DUCT, 'C07': SHROUD, 'C08': SPREADER},
    'training': {'left': BOARD_EDGE, 'center': BOARD_EDGE, 'right': SOCKET_SILL},
}


def walk_section_for(region, key, bounds, room):
    left, _, right, top = bounds
    center = (left + right) / 2
    if region == 'training':
        # 훈련장의 물리 공간은 연속된다. 카메라가 넘어갈 때 경계의 기판 재질을 보존한다.
        key = 'left' if center < -640 else 'right' if center >= 640 else 'center'
        if key == 'right' and right-left < 180:
            return FOLDED_LIP
    if region == 'power':
        # 보빈 아래로 실제 권선이 드러나는 층만 절연지와 구리를 노출한다.
        if key == 'core' and .40 < (top-room[1])/(room[3]-room[1]) < .47 and center < room[0]+.62*(room[2]-room[0]):
            return BOBBIN
        if key == 'needle' and top < room[1] + (room[3]-room[1])*.39:
            return SOCKET
    if region == 'storage' and key == 'S02' and center > 1250:
        return OUTPUT_BUS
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
# 이웃 부품은 더 뒤쪽 깊이로 겹친다. lift는 주 부품의 바닥 기준 높이다.
# 전경은 (부품, 방 너비 비율, 높이 비율, 부품 높이) 순서다.
COMPOSITIONS = {
    # 흡기와 인렛이 만나는 후면 철판에서 시작해 필터 기판·주변압기·2차측 출력으로 이동한다.
    ('power', 'intake'): Bay('ac-inlet', 'emi-filter', 1260, .87, ('fan-return', .13, .85, 195), lift=88),
    ('power', 'rift'): Bay('fan-baffle', 'ac-inlet', 1140, .38, ('fan-return', .90, .88, 146), lift=465),
    ('power', 'gauge'): Bay('emi-filter', 'pfc-choke', 1050, .51, ('pressed-return', .10, 1.06, 154), lift=35),
    ('power', 'core'): Bay('transformer', 'pfc-choke', 1040, .40, ('pressed-return', .125, .675, 200), 520, 'far-primary'),
    ('power', 'archive'): Bay('isolation-slot', 'transformer', 870, .43, ('shroud-return', .09, .94, 146), 92, 'far-primary'),
    ('power', 'spindle'): Bay('aux-bobbin', 'transformer', 860, .50, ('double-hem', .96, 1.02, 122), 12, 'far-primary'),
    ('power', 'catch'): Bay('bulk-cap', 'emi-filter', 940, .49, ('pressed-return', .02, .94, 166), lift=-32),
    ('power', 'ring'): Bay('pfc-choke', 'bulk-cap', 1130, .38, ('shroud-return', .94, .95, 178), 72, 'far-primary'),
    ('power', 'braid'): Bay('solder-side', 'earth-lug', 1100, .49, ('double-hem', .09, 1.03, 110), lift=80),
    ('power', 'sump'): Bay('busbar-bend', 'solder-side', 1250, .47, ('double-hem', .96, .94, 157), 48, 'far-harness'),
    ('power', 'earth'): Bay('earth-lug', 'solder-side', 960, .57, ('pressed-return', .06, .95, 156), lift=105),
    ('power', 'kiln'): Bay('rectifier-fins', 'pfc-choke', 1070, .43, ('fan-return', .74, .89, 146), 118, 'far-primary'),
    ('power', 'balcony'): Bay('bulk-cap', 'feedback-board', 900, .36, ('pressed-return', .10, 1.02, 148), -48, 'far-output'),
    ('power', 'needle'): Bay('harness-guide', 'atx-socket', 1210, .57, ('shroud-return', .20, .86, 147), 198, 'far-harness'),
    ('power', 'pocket'): Bay('harness-guide', 'atx-socket', 870, .36, ('shroud-return', .93, 1.37, 120), 53, 'far-harness'),
    ('power', 'crown'): Bay('secondary-foil', 'busbar-bend', 890, .58, ('pressed-return', .04, .97, 148), -38, 'far-primary'),
    ('power', 'porcelain'): Bay('feedback-board', 'harness-guide', 720, .54, ('double-hem', .94, .96, 119), -12, 'far-output'),
    ('power', 'breaker'): Bay('bulk-cap', 'busbar-bend', 710, .40, ('double-hem', .07, 1.01, 118), -28, 'far-output'),
    ('power', 'load-test-chamber'): Bay('rectifier-fins', 'busbar-bend', 1050, .36, ('fan-return', .03, .96, 132), -60, 'far-output'),
    ('power', 'output-terminal'): Bay('atx-socket', 'harness-guide', 800, .58, ('shroud-return', .93, 1.04, 94), -45, 'far-harness'),

    # 대기전원 회로의 기동 저항, 소형 변압기와 피드백, 대기전원 출력선.
    ('training', 'left'): Bay('start-resistor', 'optocoupler', 850, .36, ('folded-rail', .13, .95, 105), lift=430),
    ('training', 'center'): Bay('standby-transformer', 'optocoupler', 730, .40, ('insulation-flange', .83, .83, 159), lift=140),
    ('training', 'right'): Bay('standby-leads', 'optocoupler', 870, .51, ('insulation-flange', .89, .92, 174), lift=142),

    # 2차 정류 소자가 초크·콘덴서·모선을 거쳐 하니스로 이어진다.
    ('storage', 'S01'): Bay('rectifier', 'output-choke', 910, .56, ('insulation-flange', .07, .96, 155), lift=138),
    ('storage', 'S02'): Bay('output-choke', 'filter-bank', 955, .53, ('bound-leads', .93, .97, 182), lift=176),
    ('storage', 'S03'): Bay('filter-bank', 'output-choke', 880, .45, ('insulation-flange', .12, .94, 136), lift=87),
    ('storage', 'S04'): Bay('distribution-bar', 'filter-bank', 950, .41, ('bound-leads', .96, .94, 139), lift=174, far='far-output'),
    ('storage', 'S05'): Bay('filter-bank', 'distribution-bar', 725, .61, ('insulation-flange', .04, .91, 159), lift=160),
    ('storage', 'S06'): Bay('distribution-bar', 'rectifier', 1050, .56, ('bound-leads', .92, .99, 144), 184, 'far-output'),
    ('storage', 'S07'): Bay('distribution-board', 'distribution-bar', 850, .37, ('insulation-flange', .02, .91, 125), 115, 'far-output'),
    ('storage', 'S08'): Bay('harness-sockets', 'distribution-board', 920, .55, ('bound-leads', .96, .90, 163), 167, 'far-output'),

    # PSU 내부의 방열핀, 팬 프레임, 고정 유도판, 후면 타공판.
    ('cooling', 'C01'): Bay('sink', 'fan-frame', 895, .50, ('fan-grille', .07, .96, 169), lift=112),
    ('cooling', 'C02'): Bay('fan-frame', 'sink', 1210, .54, ('folded-rail', .88, .99, 191), lift=102),
    ('cooling', 'C03'): Bay('sink', 'exhaust', 1040, .24, ('fan-grille', .05, .84, 166), 86, 'far-duct'),
    ('cooling', 'C04'): Bay('air-guide', 'fan-frame', 1030, .48, ('folded-rail', .96, .96, 152), 140, 'far-duct'),
    ('cooling', 'C05'): Bay('sink', 'air-guide', 940, .56, ('fan-grille', .07, .93, 174), 115, 'far-duct'),
    ('cooling', 'C06'): Bay('air-guide', 'exhaust', 1130, .43, ('folded-rail', .94, .98, 146), 150, 'far-duct'),
    ('cooling', 'C07'): Bay('fan-frame', 'sink', 950, .44, ('fan-grille', .03, .90, 135), lift=118),
    ('cooling', 'C08'): Bay('exhaust', 'air-guide', 1070, .53, ('folded-rail', .94, .92, 166), 175, 'far-duct'),
}
