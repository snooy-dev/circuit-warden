"""ATX 섀시 단면. 모든 좌표는 월드의 좌상단 기준이며 문 위치도 같은 좌표를 쓴다."""
from collections import defaultdict

SIZE = 8040, 3040
# 동일한 이름의 직사각형들은 하나의 연속된 공극을 이룬다. 바닥은 외곽선 안쪽 24px이다.
ROOMS = {
    'intake': ('FAN INTAKE', [(300,680,1020,880),(144,880,1220,1040),(64,1040,1480,1180),(64,1180,1740,1376)]),
    'rift': ('FAN BAFFLE', [(1740,832,2460,1376),(1800,1376,2370,1950),(1540,1950,2410,2180),(1940,2180,2230,2340)]),
    'gauge': ('EMI FILTER', [(2460,960,3020,1260),(3020,876,3480,1260),(3480,996,3990,1260)]),
    'core': ('TRANSFORMER WINDOW', [(3990,660,4450,2160),(4450,660,5300,1040),(4450,1260,4950,1530),(4450,1830,5150,2160)]),
    'archive': ('ISOLATION SLOT', [(820,1740,1140,2010),(1140,1810,1540,2180),(580,2010,1140,2240)]),
    'spindle': ('AUXILIARY WINDING', [(220,2240,1060,2480),(340,2480,1060,2680)]),
    'catch': ('INPUT CAPACITOR', [(1060,2360,1720,2680),(1720,2340,2700,2680),(1280,2180,1540,2360)]),
    'ring': ('PFC WINDING', [(2410,1860,2730,2180),(2730,1580,3000,2180),(3000,1530,3560,1790),(3000,2000,3560,2180),(3560,1580,3990,2180),(3150,2180,3530,2390)]),
    'braid': ('SOLDER SIDE', [(2700,2440,3100,2680),(3100,2390,3690,2680),(3690,2470,4280,2750)]),
    'sump': ('DC BUSBAR', [(4280,2390,4860,2750),(4860,2300,5400,2820),(5400,2520,5740,2820)]),
    'earth': ('CHASSIS EARTH', [(5740,2450,6640,2820),(6040,2160,6440,2450),(6640,2540,6910,2740)]),
    'kiln': ('SWITCHING HEATSINK', [(5150,1840,6650,2160),(5340,1410,5580,1840),(5940,1110,6300,1840)]),
    'balcony': ('SECONDARY FILTER', [(5300,770,6140,1040),(6140,690,6820,1110),(5620,600,5960,770)]),
    'needle': ('HARNESS GUIDE', [(6820,806,7140,1110),(7020,1110,7380,1260),(7240,1260,7600,1420),(7460,1420,7780,1580),(7600,1580,7900,1720)]),
    'pocket': ('CABLE RETAINER', [(6650,1820,7250,2030),(7070,1720,7900,1900)]),
    'crown': ('SECONDARY WINDING', [(3740,230,4060,656),(4060,382,5020,660)]),
    'porcelain': ('FEEDBACK BOARD', [(5380,138,5780,450),(5520,450,6160,600),(5780,278,6040,450)]),
    'breaker': ('OUTPUT FILTER', [(3060,340,3400,656),(3400,216,3740,656)]),
    'load-test-chamber': ('RECTIFIER HEATSINK', [(1280,320,3060,656),(1510,128,2780,320)]),
    'output-terminal': ('DC OUTPUT SOCKETS', [(420,420,840,656),(840,474,1280,656)]),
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
# x, 발판 상단, 폭. 팬 배플을 따라 점차 옆으로 꺾이고, 변압기는 중앙 기둥의 서로 다른 팔로 빠진다.
LEDGES = {
 'intake': [(700,1232,240)],
 'rift': [(1556,2156,388),(2200,2156,202),(1880,2040,190),(2090,1924,176),(1900,1808,152),
          (2090,1692,165),(1880,1576,174),(2080,1464,188),(1740,1352,330),(2080,1236,220),(2310,1236,150)],
 'gauge': [(2850,1122,210),(3170,1040,210)],
 'core': [(4000,2136,390),(4210,2020,172),(4050,1904,164),(4250,1788,170),(4080,1672,164),
          (4250,1556,194),(4110,1440,150),(4260,1324,116),(3990,1236,224),(4220,1120,190),
          (4410,1016,180),(4140,1004,182),(4300,888,136),(4160,772,180),(4010,656,158)],
 'archive': [(1270,2040,198),(1008,2030,112),(880,2112,202)],
 'spindle': [(790,2540,194),(600,2428,188),(806,2316,154)],
 'catch': [(1680,2540,315),(1480,2424,200)],
 'ring': [(2760,2040,190),(2890,1924,165),(2750,1808,140),(2880,1700,140),
          (3710,2040,190),(3580,1924,164),(3740,1808,174),(3600,1692,152)],
 'braid': [(3330,2538,230)], 'sump': [(4630,2618,224),(4900,2530,185),(5140,2648,220)],
 'earth': [(6090,2680,178),(6290,2564,158),(6100,2448,174),(6270,2332,154),(6100,2216,180)],
 'kiln': [(6140,2016,220),(5940,1900,182),(6130,1784,154),(5960,1668,150),(6120,1552,152),
          (5960,1436,152),(6130,1320,150),(5970,1210,228),(6500,2006,150)],
 'balcony': [(5660,900,166),(5810,828,150)], 'porcelain': [(5590,462,150),(5430,350,176)],
 'crown': [(3870,516,156),(4720,516,160)], 'breaker': [(3440,516,190)],
 'pocket': [(7190,1880,208)],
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
           ('leaking_capacitor',5340,2136,5340,5340),('leaking_capacitor',3640,2156,3640,3640),
           ('power_assembly',2120,632,1590,2680)]
CHARGE_PADS = {
    'intake': [(820,1190.5)], 'rift': [(1750,2092),(2178,1860),(1967,1512),(2190,1176)],
    'gauge': [(2955,1058)], 'core': [(4335,1724),(4185,1376),(4650,920),(4710,1430)],
    'archive': [(1369,1976)], 'spindle': [(887,2476)], 'catch': [(1837,2476)],
    'ring': [(2855,1976),(3827,1744)], 'braid': [(3445,2474)], 'sump': [(4742,2554)],
    'earth': [(6179,2616),(6347,2268)], 'kiln': [(6250,1952),(6035,1604)],
    'balcony': [(5743,836)], 'needle': [(7160,1190)], 'pocket': [(7294,1816)],
    'porcelain': [(5665,398)], 'crown': [(3948,452)], 'breaker': [(3535,452)],
    'load-test-chamber': [(1800,480),(2520,450)], 'output-terminal': [(780,550)],
}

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
            terrain[key].append(rect)
    for key,ledges in LEDGES.items():
        terrain[key].extend([x,y,w,26 if key == 'intake' else 18] for x,y,w in ledges)
    return terrain, empty
