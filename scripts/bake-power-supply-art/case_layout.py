"""ATX 섀시 단면. 모든 좌표는 월드의 좌상단 기준이며 문 위치도 같은 좌표를 쓴다."""
from collections import defaultdict

# 단면도 원점 기준의 고정 장비 좌표. 절단선을 지나는 데크만 길어진다.
# 워든 발판 사이의 점프 간격과 실장 부품의 규격은 그대로 둔다.
AISLE_EXTENSIONS = ((1039, 600), (2394, 600), (2986, 730), (3692, 640), (3972, 250),
                    (4022, 860), (5370, 440), (6580, 640), (6830, 1000))


def source_x(x):
    return x + sum(width for cut, width in AISLE_EXTENSIONS if x > cut)


def source_y(y, room=None):
    return y + 448 - (240 if room == 'porcelain' else 0)


SIZE = source_x(8040), source_y(3240)
# 동일한 이름의 직사각형들은 하나의 연속된 공극을 이룬다. 바닥은 외곽선 안쪽 24px이다.
ROOMS = {
    'intake': ('FAN INTAKE', [
        (300, 680, 1020, 880), (144, 880, 1220, 1040), (1220, 976, 1480, 1040), (64, 1040, 1480, 1180),
        (64, 1180, 1740, 1376),
    ]),
    'rift': ('FAN BAFFLE', [
        (1740, 832, 2460, 1376), (1800, 1376, 2370, 1950), (1540, 1950, 2410, 2180),
        (1940, 2180, 2230, 2340),
    ]),
    'gauge': ('EMI FILTER', [
        (2460, 960, 3020, 1260), (3020, 876, 3480, 1260), (3480, 996, 3990, 1260),
    ]),
    'core': ('TRANSFORMER WINDOW', [
        (3990, 660, 4450, 2160), (4450, 660, 5300, 1040), (4450, 1260, 4950, 1530),
        (4450, 1830, 5150, 2160),
    ]),
    'archive': ('ISOLATION SLOT', [
        (820, 1480, 1140, 2010), (1140, 1810, 1540, 2180), (580, 2010, 1140, 2240),
    ]),
    'spindle': ('AUXILIARY WINDING', [
        (220, 2240, 1060, 2480), (340, 2480, 1060, 2680), (520, 2680, 1050, 2787),
        (616, 2787, 1050, 2893), (712, 2893, 1050, 3000),
    ]),
    'catch': ('INPUT CAPACITOR', [
        (1060, 2360, 1720, 2680), (1720, 2340, 2700, 2680), (2230, 2680, 2690, 2780),
        (2326, 2780, 2690, 2880), (2422, 2880, 2690, 2980), (2518, 2980, 2690, 3080),
        (1280, 2340, 1720, 2360),
    ]),
    'ring': ('PFC WINDING', [
        (2410, 1860, 2730, 2180), (2730, 1580, 3000, 2180), (3000, 1530, 3560, 1790),
        (3000, 2000, 3560, 2180), (3560, 1580, 3990, 2180), (3150, 2180, 3530, 2390),
    ]),
    'braid': ('SOLDER SIDE', [
        (2700, 2440, 3100, 2680), (3100, 2390, 3690, 2680), (3690, 2470, 4280, 2750),
        (3700, 2750, 4270, 2842), (3796, 2842, 4270, 2935), (3892, 2935, 4270, 3028),
        (3988, 3028, 4270, 3120),
    ]),
    'sump': ('DC BUSBAR', [
        (4280, 2390, 4860, 2750), (4860, 2300, 5400, 2820), (5400, 2520, 5740, 2820),
    ]),
    'earth': ('CHASSIS EARTH', [
        (5740, 2450, 6640, 2820), (6040, 2160, 6440, 2450), (6640, 2540, 6910, 2740),
        (5910, 2820, 6170, 2900),
    ]),
    'kiln': ('SWITCHING HEATSINK', [
        (5150, 1840, 6650, 2160), (5340, 1410, 5580, 1840), (5940, 1110, 6300, 1840),
    ]),
    'balcony': ('SECONDARY FILTER', [
        (5300, 770, 6140, 1040), (6140, 690, 6820, 1110), (5620, 360, 5960, 770),
    ]),
    'needle': ('HARNESS GUIDE', [
        (6820, 806, 7140, 1110), (7020, 1110, 7380, 1260), (7240, 1260, 7600, 1420),
        (7460, 1420, 7780, 1580), (7600, 1580, 7900, 1720),
    ]),
    'pocket': ('CABLE RETAINER', [
        (6650, 1820, 7250, 2030), (7070, 1720, 7900, 1900), (7260, 1900, 7890, 2012),
        (7260, 2012, 7794, 2124), (7260, 2124, 7698, 2236), (7260, 2236, 7602, 2348),
        (7260, 2348, 7506, 2460),
    ]),
    'crown': ('SECONDARY WINDING', [
        (3740, -80, 4060, 656), (4060, 382, 5020, 660),
    ]),
    'porcelain': ('FEEDBACK BOARD', [
        (5380, -140, 5780, 450), (5520, 450, 6160, 600), (5780, 278, 6040, 450),
    ]),
    'breaker': ('OUTPUT FILTER', [
        (3060, 340, 3400, 656), (3400, 216, 3740, 656),
    ]),
    'load-test-chamber': ('RECTIFIER HEATSINK', [
        (1280, 320, 3060, 656), (1510, 128, 2780, 320),
    ]),
    'output-terminal': ('DC OUTPUT SOCKETS', [
        (420, 420, 840, 656), (840, 474, 1280, 656),
    ]),
}
# a, b, 경계 방향, 고정 좌표, 열린 구간, 종류. v는 좌→우, h는 위→아래다.
PORTS = [
    ('intake','rift','v',1740,1180,1376,'walk'), ('rift','gauge','v',2460,1010,1260,'walk'),
    ('gauge','core','v',3990,1010,1260,'walk'), ('archive','rift','v',1540,1950,2180,'walk'),
    ('rift','ring','v',2410,1950,2180,'walk'), ('ring','core','v',3990,1910,2160,'walk'),
    ('core','balcony','v',5300,820,1040,'walk'), ('core','kiln','v',5150,1880,2160,'walk'),
    ('balcony','needle','v',6820,860,1110,'walk'), ('kiln','pocket','v',6650,1840,2030,'hatch'),
    ('spindle','catch','v',1060,2430,2680,'walk'), ('catch','braid','v',2700,2480,2680,'walk'),
    ('braid','sump','v',4280,2490,2750,'walk'), ('sump','earth','v',5740,2550,2820,'walk'),
    ('output-terminal','load-test-chamber','v',1280,470,656,'boss-shutter'),
    ('load-test-chamber','breaker','v',3060,436,656,'shutter'),
    ('breaker','crown','v',3740,390,656,'walk'),
    ('archive','spindle','h',2240,740,1010,'climb'), ('rift','catch','h',2340,1950,2220,'drop'),
    ('ring','braid','h',2390,3200,3480,'drop'), ('crown','core','h',660,4130,4410,'climb'),
    ('kiln','earth','h',2160,6100,6380,'climb'), ('balcony','kiln','h',1110,6148,6296,'climb'),
    ('needle','pocket','h',1720,7620,7870,'drop'), ('porcelain','balcony','h',600,5650,5910,'induction-jump'),
]
# 발판의 왼쪽, 상면, 폭, 두께. 하부 정비칸은 상단 데크 옆 개구부로 오르내린다.
PLATFORMS = {
    'intake': [
        (700, 1232, 240, 26),
    ],
    'rift': [
        (1556, 2156, 388, 18), (2200, 2156, 202, 18), (1880, 2028, 190, 18), (2090, 1916, 280, 16),
        (1800, 1808, 252, 14), (2090, 1692, 280, 18), (1800, 1576, 254, 18), (2080, 1464, 290, 18),
        (1740, 1352, 330, 18), (2080, 1236, 380, 14),
    ],
    'gauge': [
        (2850, 1106, 210, 18), (3170, 1040, 310, 24), (3400, 996, 80, 72),
    ],
    'core': [
        (4000, 2136, 390, 18), (4210, 2014, 172, 16), (3990, 1904, 190, 16), (4250, 1788, 200, 30),
        (3990, 1672, 254, 30), (4250, 1556, 200, 28), (3990, 1440, 250, 20), (4260, 1324, 116, 18),
        (3990, 1236, 224, 29), (4220, 1120, 190, 29), (4434, 1016, 156, 18), (3990, 1004, 300, 18),
        (4300, 888, 136, 18), (3990, 772, 350, 28), (4010, 656, 158, 18),
    ],
    'archive': [
        (1270, 2040, 198, 12), (1038, 2030, 82, 18), (880, 2100, 94, 18),
    ],
    'spindle': [
        (790, 2540, 194, 18), (600, 2428, 188, 18), (850, 2344, 210, 18),
    ],
    'catch': [
        (1680, 2540, 315, 18), (1480, 2472, 150, 18),
    ],
    'ring': [
        (2760, 2040, 190, 18), (2890, 1924, 165, 18), (2730, 1808, 160, 26), (2880, 1700, 140, 18),
        (3770, 2010, 130, 16), (3560, 1924, 184, 26), (3740, 1808, 250, 24), (3600, 1692, 152, 18),
    ],
    'braid': [
        (3330, 2538, 230, 18),
    ],
    'sump': [
        (4630, 2604, 224, 18), (4900, 2530, 185, 18), (5140, 2648, 220, 18),
    ],
    'earth': [
        (6090, 2680, 178, 18), (6290, 2564, 158, 18), (6040, 2448, 234, 26), (6270, 2332, 154, 18),
        (6040, 2216, 240, 28),
    ],
    'kiln': [
        (6140, 2006, 360, 38), (5940, 1900, 182, 18), (6130, 1784, 170, 28), (5940, 1668, 170, 30),
        (6120, 1552, 180, 30), (5940, 1436, 172, 30), (6130, 1320, 170, 30), (5940, 1210, 284, 22),
        (6500, 2006, 150, 18),
    ],
    'balcony': [
        (5660, 900, 166, 18), (5810, 828, 150, 18), (5636, 674, 162, 18), (5790, 520, 154, 18),
    ],
    'pocket': [
        (7190, 1876, 208, 22),
    ],
    'crown': [
        (3870, 504, 156, 18), (4720, 516, 284, 12),
    ],
    'porcelain': [
        (5624, 462, 116, 14), (5380, 350, 226, 76),
    ],
    'breaker': [
        (3440, 506, 190, 18),
    ],
}
# 기판의 실장면 또는 아래 케이스에 묶이는 오브젝트. 직사각형은 장면 전체에서 고정된다.
PART_PLACEMENTS = {
 'intake':[('shroud',220,616,760,760),('baffle',1110,960,604,240)],
 'rift':[('baffle',1720,1190,360,162),('baffle',1880,1420,420,156),('baffle',1850,1828,420,210)],
 'gauge':[('emi-block',2750,904,600,332)], 'core':[('transformer-block',4450,1034,760,238),('transformer-block',4450,1518,660,322)],
 'archive':[('daughter',824,1844,300,142)], 'spindle':[('toroid',358,2328,302,328)],
 'catch':[('electrolytic',1260,2110,300,548)], 'ring':[('toroid',2750,1510,1030,660),('standoff',3180,1770,212,242)],
 'braid':[('standoff',3030,2462,128,194),('standoff',3700,2480,142,246)],
 'sump':[('bus',4400,2650,530,76),('bus',5040,2690,472,106)],
 'earth':[('standoff',6550,2472,190,324)], 'kiln':[('heatsink-block',5110,1460,230,400),('heatsink-block',5580,1250,360,602),
         ('heatsink-block',6300,1380,354,480)],
 'balcony':[('electrolytic',5450,730,188,286),('electrolytic',6320,746,180,340)],
 'needle':[],
 'pocket':[('modular',6610,1810,220,188)], 'porcelain':[('daughter',5410,238,510,246)],
 'breaker':[('electrolytic',3340,228,250,404)], 'crown':[('transformer-block',4270,356,620,280)],
 'load-test-chamber':[('heatsink-block',1420,112,780,456)], 'output-terminal':[('modular',436,426,352,206)],
}
STATIONS = [
 ('output','output',570,632),('relay','relay',6550,2796),('hatch-release','latch',6850,2006),
 ('pickup','inductor',700,2428),('buffer','buffer',5500,350),
 ('intake-tap','conduit',1400,1352,'roof-tap'),('roof-tap','conduit',3630,632,'intake-tap'),
 ('coil-tap','conduit',470,2656,'blind-tap'),('blind-tap','conduit',1310,2040,'coil-tap'),
 ('window-tap','conduit',4700,1506,'crown-tap'),('crown-tap','conduit',4830,516,'window-tap'),
]
ENEMIES = [('metal_dust',3340,1236,3220,3460),('metal_dust',1560,2656,1420,1680),
           ('metal_dust',2860,2656,2810,2960),('metal_dust',3200,632,3130,3330),
           ('cooling_fan',2190,1110,2030,2190),('cooling_fan',6560,886,6380,6560),
           ('leaking_capacitor',5340,2136,5340,5340),('leaking_capacitor',3640,2136,3640,3640),
           ('power_assembly',2120,632,1590,2680)]
CHARGE_PADS = {
    'intake': [(820,1190.5)], 'rift': [(2190,1176)], 'core': [(4185,1376)],
    'ring': [(3827,1744)], 'sump': [(4742,2554)], 'kiln': [(6035,1604)],
    'load-test-chamber': [(1800,480),(2520,450)],
}

# 같은 절단선을 공극, 통로, 발판, 거점에 함께 적용해 양쪽 방의 경계를 맞춘다.
ROOMS = {room: (name, [(source_x(l), source_y(t, room), source_x(r), source_y(b, room))
                       for l, t, r, b in pieces]) for room, (name, pieces) in ROOMS.items()}
PORTS = [(a, b, axis, source_x(pos), source_y(lo), source_y(hi), kind) if axis == 'v' else
         (a, b, axis, source_y(pos, a), source_x(lo), source_x(hi), kind)
         for a, b, axis, pos, lo, hi, kind in PORTS]
PLATFORMS = {room: [(source_x(x), source_y(y, room), source_x(x+w)-source_x(x), h)
                    for x, y, w, h in pieces] for room, pieces in PLATFORMS.items()}
# 월드 폭이 늘어난 데크에서도 상단 개구부는 실제 192px로 고정한다.
# 주 통로를 건너뛰거나, 상판에 머리가 닿지 않게 하부 계단으로 오를 수 있다.
for room, left, right, floor, opens_right in (
    ('spindle', 520, 1050, 2656, False), ('catch', 2230, 2690, 2656, False),
    ('braid', 3700, 4270, 2726, False), ('pocket', 7260, 7890, 1876, True),
    ('earth', 5910, 6170, 2796, False),
):
    left, right = source_x(left), source_x(right)
    if opens_right:
        right -= 192
    else:
        left += 192
    PLATFORMS[room].append((left, source_y(floor), right-left, 24))

LEDGES = {room: [(x, y, w) for x, y, w, _ in pieces] for room, pieces in PLATFORMS.items()}
PART_PLACEMENTS = {room: [(name, source_x(x), source_y(y, room), w, h) for name, x, y, w, h in pieces]
                   for room, pieces in PART_PLACEMENTS.items()}
STATIONS = [(key, kind, source_x(x), source_y(y, 'porcelain' if key == 'buffer' else None), *links)
            for key, kind, x, y, *links in STATIONS]
ENEMIES = [(kind, source_x(x), source_y(y), source_x(lo), source_x(hi)) for kind, x, y, lo, hi in ENEMIES]
CHARGE_PADS = {room: [(source_x(x), source_y(y, room)) for x, y in pads] for room, pads in CHARGE_PADS.items()}

# 외장 턱의 실제 두께와 단차. 나란한 방은 같은 착지 높이를 공유한다.
RIM_SHAPES = {
    (3530, 2156, 460, 24): (3530, 2136, 460, 44),
    (4060, 636, 70, 24): (4060, 632, 70, 28),
    (4410, 636, 610, 24): (4410, 632, 610, 28),
    (6820, 1086, 200, 24): (6820, 1086, 208, 36),
    (7020, 1110, 16, 150): (7004, 1110, 16, 150),
    (7020, 1236, 220, 24): (7020, 1234, 220, 38),
    (7240, 1260, 16, 160): (7224, 1260, 16, 160),
    (7240, 1396, 220, 24): (7240, 1382, 220, 52),
    (7460, 1420, 16, 160): (7444, 1420, 16, 160),
    (7460, 1556, 140, 24): (7460, 1530, 140, 64),
    (6140, 1040, 16, 70): None,
    (6140, 1086, 8, 24): None,
    (5940, 1110, 208, 16): (5940, 1110, 208, 6),
}


def source_rect(x, y, w, h):
    return source_x(x), source_y(y), source_x(x+w)-source_x(x), h


RIM_SHAPES = {source_rect(*rect): source_rect(*shape) if shape else None for rect, shape in RIM_SHAPES.items()}


def bounds(parts):
    return min(a for a,b,c,d in parts),min(b for a,b,c,d in parts),max(c for a,b,c,d in parts),max(d for a,b,c,d in parts)

def owner(x, y):
    for room, (_, parts) in ROOMS.items():
        if any(a <= x < c and b <= y < d for a,b,c,d in parts):
            return room
    return None

def geometry():
    # 공통 절단선에서 소유 방이 바뀌는 면만 노출된다. 같은 방 안 조각의 이음매는 사라진다.
    xs={0,SIZE[0]}; ys={0,SIZE[1]}
    for _,parts in ROOMS.values():
        for a,b,c,d in parts:
            xs.update((a,c)); ys.update((b,d))
    for _,_,axis,at,start,end,_ in PORTS:
        (ys if axis=='v' else xs).update((start,end))
    xs,ys=sorted(xs),sorted(ys)
    cells={(i,j):owner((a+c)/2,(b+d)/2) for i,(a,c) in enumerate(zip(xs,xs[1:]))
           for j,(b,d) in enumerate(zip(ys,ys[1:]))}
    edges=defaultdict(list)
    empty=[]
    for i,(a,c) in enumerate(zip(xs,xs[1:])):
        start=None
        for j,(b,d) in enumerate(zip(ys,ys[1:])):
            key=cells[i,j]
            if key is None:
                if start is None: start=b
                continue
            if start is not None: empty.append([a,start,c-a,b-start]); start=None
            for axis,at,lo,hi,neighbor,side in (
                ('v',a,b,d,cells.get((i-1,j)),'left'),('v',c,b,d,cells.get((i+1,j)),'right'),
                ('h',b,a,c,cells.get((i,j-1)),'top'),('h',d,a,c,cells.get((i,j+1)),'bottom')):
                if neighbor==key: continue
                if any(ax==axis and pos==at and fr<=lo<hi<=to and {key,neighbor}=={r,s}
                       for r,s,ax,pos,fr,to,_ in PORTS): continue
                edges[key,side,at].append((lo,hi))
        if start is not None: empty.append([a,start,c-a,SIZE[1]-start])
    terrain={key:[] for key in ROOMS}
    for (key,side,at),segments in edges.items():
        merged=[]
        for lo,hi in sorted(segments):
            if merged and merged[-1][1]==lo: merged[-1]=(merged[-1][0],hi)
            else: merged.append((lo,hi))
        for lo,hi in merged:
            rect={'left':[at,lo,16,hi-lo],'right':[at-16,lo,16,hi-lo],
                  'top':[lo,at,hi-lo,16],'bottom':[lo,at-24,hi-lo,24]}[side]
            shape = RIM_SHAPES.get(tuple(rect), rect)
            if shape:
                terrain[key].append(list(shape))
    for key, ledges in PLATFORMS.items():
        terrain[key].extend(list(rect) for rect in ledges)
    return terrain, empty
