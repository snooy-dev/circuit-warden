"""방별 후판 단면과 앞 케이스의 체결 위치. 길이는 월드 단위다."""

from dataclasses import dataclass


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
    ('power', 'intake'): Bay('mid-1', 'ac-inlet', 1570, -.02, ('front', .13, .85, 231)),
    ('power', 'rift'): Bay('ac-inlet', 'mid-1', 1640, .64, ('front-1', .90, .84, 146), lift=345),
    ('power', 'gauge'): Bay('emi-filter', 'bulk-cap', 1500, .56, ('front', .10, 1.06, 154), lift=-160),
    ('power', 'core'): Bay('transformer', 'pfc-choke', 1330, .19, ('front', .04, .69, 255), lift=240),
    ('power', 'archive'): Bay('emi-filter', 'ac-inlet', 1340, .33, ('front', .09, .94, 146), lift=-125),
    ('power', 'spindle'): Bay('transformer', 'mid', 1190, .40, ('front-1', .96, 1.02, 122), lift=-105),
    ('power', 'catch'): Bay('bulk-cap', 'emi-filter', 1230, .48, ('front', .02, .94, 166), lift=-210),
    ('power', 'ring'): Bay('pfc-choke', 'bulk-cap', 1340, .36, ('front-1', .94, .95, 178), lift=-158),
    ('power', 'braid'): Bay('mid-2', 'mid-3', 1160, .29, ('front', .09, 1.03, 110)),
    ('power', 'sump'): Bay('mid-2', 'mid-1', 1520, .55, ('front-1', .96, .94, 157)),
    ('power', 'earth'): Bay('earth-lug', 'ac-inlet', 1430, .42, ('front', .06, .95, 156)),
    ('power', 'kiln'): Bay('rectifier-fins', 'pfc-choke', 1190, .52, ('front-1', .74, .89, 146), lift=100),
    ('power', 'balcony'): Bay('bulk-cap', 'atx-socket', 1250, .36, ('front', .10, 1.02, 148), -155, 'far-output'),
    ('power', 'needle'): Bay('atx-socket', 'earth-lug', 1750, .75, ('front-1', .28, .86, 147), 50, 'far-output'),
    ('power', 'pocket'): Bay('atx-socket', 'bulk-cap', 1300, .45, ('front-1', .88, 1.05, 120), -150, 'far-output'),
    ('power', 'crown'): Bay('pfc-choke', 'transformer', 1340, .52, ('front', .04, .97, 148), -250, 'far-output'),
    ('power', 'porcelain'): Bay('bulk-cap', 'mid-3', 1140, .65, ('front-1', .94, .96, 119), -160, 'far-output'),
    ('power', 'breaker'): Bay('ac-inlet', 'mid-3', 1240, .50, ('front', .07, 1.01, 118), -135, 'far-output'),
    ('power', 'load-test-chamber'): Bay('rectifier-fins', 'atx-socket', 1250, .48, ('front', .03, .96, 132), 55, 'far-output'),
    ('power', 'output-terminal'): Bay('atx-socket', 'mid-3', 1040, .45, ('front-1', .93, 1.04, 94), -155, 'far-output'),

    # 계기 / 기판 / 접점 / 크래들. 세 단면이 하나의 정비대에 물린다.
    ('training', 'left'): Bay('mid-1', 'mid-2', 1280, .50, ('front', .13, .95, 175), lift=122),
    ('training', 'center'): Bay('mid', 'mid-1', 1280, .50, ('front-1', .83, .83, 159), lift=122),
    ('training', 'right'): Bay('mid-3', 'mid-2', 1280, .50, ('front-1', .89, .92, 174), lift=122),

    # 헤드와 축 / 모터와 플래터 / 접점 / 케이블 주차대
    ('storage', 'S01'): Bay('mid-2', 'mid-3', 1370, .66, ('front', .07, .96, 155)),
    ('storage', 'S02'): Bay('mid', 'mid-1', 1830, .54, ('front-1', .93, .97, 182), lift=162),
    ('storage', 'S03'): Bay('mid-1', 'mid', 1510, .42, ('front', .12, .94, 136)),
    ('storage', 'S04'): Bay('mid-2', 'mid-3', 1220, .39, ('front-1', .96, .94, 139)),
    ('storage', 'S05'): Bay('mid-1', 'mid', 1410, .67, ('front', .04, .91, 159)),
    ('storage', 'S06'): Bay('mid-3', 'mid', 1800, .68, ('front-1', .92, .99, 144), lift=-118),
    ('storage', 'S07'): Bay('mid', 'mid-3', 1720, .38, ('front', .02, .91, 125)),
    ('storage', 'S08'): Bay('mid-3', 'mid-2', 1190, .51, ('front-1', .96, .90, 163)),

    # 핀·열확산판 / 흡기 링 / 댐퍼 / 덕트 분기
    ('cooling', 'C01'): Bay('mid', 'mid-3', 1910, .59, ('front', .07, .96, 169)),
    ('cooling', 'C02'): Bay('mid-1', 'mid', 1580, .50, ('front-1', .88, .99, 191)),
    ('cooling', 'C03'): Bay('mid', 'mid-3', 2390, .42, ('front', .05, .84, 166)),
    ('cooling', 'C04'): Bay('mid-2', 'mid', 1370, .54, ('front-1', .96, .96, 152)),
    ('cooling', 'C05'): Bay('mid-3', 'mid-2', 1490, .52, ('front', .07, .93, 174)),
    ('cooling', 'C06'): Bay('mid-2', 'mid-1', 1510, .62, ('front-1', .94, .98, 146)),
    ('cooling', 'C07'): Bay('mid-1', 'mid-3', 1610, .46, ('front', .03, .90, 135)),
    ('cooling', 'C08'): Bay('mid-3', 'mid', 1860, .54, ('front-1', .94, .92, 166)),
}
