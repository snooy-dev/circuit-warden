"""PSU 접점, 냉각 덕트, 접지 스프링, 땜면과 팬 가드의 픽셀 시트를 굽는다."""

from math import cos, pi, sin
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw


OUTPUT = Path(__file__).resolve().parents[1] / 'assets/levels/environment/gimmicks'


def blank(size):
    return Image.new('RGBA', size)


def stipple(image, seed, density=.13):
    """연마된 금속과 절연 수지에 짧은 마찰 자국을 남긴다."""
    rng = Random(seed)
    for _ in range(round(image.width * image.height * density)):
        x, y = rng.randrange(image.width), rng.randrange(image.height)
        r, g, b, a = image.getpixel((x, y))
        if a == 255:
            v = rng.choice((-9, -6, -3, 4, 6, 8))
            image.putpixel((x, y), tuple(max(0, min(255, c + v)) for c in (r, g, b)) + (a,))


def screw(d, x, y):
    d.ellipse((x-2, y-2, x+2, y+2), fill='#171b20')
    d.line((x-1, y-2, x+1, y-2), fill='#7a7c77')
    d.line((x-2, y-1, x-2, y), fill='#626967')
    d.line((x-1, y+1, x+1, y-1), fill='#0d1419')
    d.point((x+1, y), fill='#505759')


def terminal():
    # 일체형 점퍼는 건너지 않는다. 체결된 양쪽 구리 러그 사이가 실제 방전 간극이다.
    image = blank((36, 25))
    d = ImageDraw.Draw(image)
    # 절연 피복이 그늘 쪽으로 내려가며 기판에 물리는 짧은 급전선.
    d.line([(1, 24), (1, 20), (4, 16), (12, 16)], fill='#101317', width=5)
    d.line([(1, 21), (3, 17), (7, 15), (11, 15)], fill='#665650', width=2)
    d.line([(2, 20), (4, 17), (6, 17)], fill='#a38c70')
    # 지형 정면에 걸친 ㄱ자 브래킷. 뒷발보다 앞발이 낮다.
    d.polygon([(4, 18), (8, 15), (26, 15), (28, 17), (25, 21), (23, 23),
               (6, 23), (4, 21)], fill='#24282b')
    d.line([(5, 19), (6, 20), (24, 20), (27, 17)], fill='#585650')
    d.line([(7, 22), (16, 22)], fill='#393a38')
    screw(d, 10, 21)
    # 두 겹으로 성형한 어두운 페놀 받침과 그 위의 칼날형 단자.
    d.polygon([(7, 15), (10, 12), (12, 12), (12, 8), (21, 6), (24, 8),
               (23, 14), (26, 15), (22, 18), (9, 18)], fill='#302c2b')
    d.polygon([(7, 15), (10, 12), (22, 12), (26, 15), (22, 16), (9, 16)], fill='#655047')
    d.line((10, 14, 19, 14), fill='#8a6a55')
    d.polygon([(12, 9), (15, 7), (23, 7), (23, 11), (20, 13), (12, 12)], fill='#45362d')
    d.line([(12, 9), (15, 8), (20, 8)], fill='#89705a')
    d.polygon([(15, 9), (15, 4), (18, 2), (26, 3), (29, 4), (34, 3),
               (33, 6), (24, 7), (21, 6), (20, 10)], fill='#764d37')
    d.polygon([(15, 4), (18, 2), (26, 3), (29, 4), (33, 3), (31, 5),
               (26, 5), (23, 4), (18, 5)], fill='#b18159')
    d.line([(16, 7), (17, 4), (21, 3)], fill='#cf9e71')
    d.line((31, 4, 33, 4), fill='#e1b98a')
    stipple(image, 111)
    return image


def contacts():
    image = blank((120, 27))
    d = ImageDraw.Draw(image)
    rng = Random(58)
    for _ in range(190):
        x, y = rng.randint(17, 103), rng.choice((19, 19, 20, 20, 20, 21, 22))
        d.line((x, y, x+rng.randint(0, 4), y),
               fill=rng.choice(('#191a1c99', '#292425b0', '#443c38b0', '#302b29a0')))
    left = terminal().resize((25, 25), Image.Resampling.NEAREST)
    image.alpha_composite(left, (0, 2))
    image.alpha_composite(left.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (95, 2))
    return image


def arcs(frame, warning=False):
    rng = Random(963+frame)
    image = blank((120, 27))
    d = ImageDraw.Draw(image)
    ends = [(23, 6), (96, 6)]
    # 매 프레임 같은 전극에서 시작한다. 움직이는 것은 그 사이의 이온화 경로다.
    if warning:
        for (x, y), sign in zip(ends, (1, -1)):
            reach = (6, 7, 9, 13, 8, 5, 10, 6)[(frame+sign) % 8]
            path = [(x-sign*5, y), (x, y), (x+sign*3, y-2),
                    (x+sign*5, y), (x+sign*reach, 1+(frame+sign)%3)]
            d.line(path, fill='#ffa45950', width=5)
            d.line(path, fill='#f6b16e', width=2)
            d.line(path[1:4], fill='#ffefd0')
            d.point((x+sign*(reach+2), y-3), fill='#eec495')
        return image

    path = [ends[0]]
    for x in range(28, 95, 5):
        path.append((x+rng.randint(-1, 1), rng.randint(2, 13)))
    path.append(ends[1])
    # 접점이 달린 금속 브래킷으로도 누전되어 지면의 탄화 흔적을 타고 흐른다.
    for x, direction in ((0, 1), (119, -1)):
        lower = [(x, 20), (x+3*direction, 18), (x+6*direction, 19),
                 (x+9*direction, 15), (x+10*direction, 11), (x+13*direction, 10),
                 (x+12*direction, 7), (x+15*direction, 6), (x+23*direction, 6)]
        d.line(lower, fill='#b4aedb')
    d.line(path, fill='#a1a0e735', width=5)
    for i in (2, 5, 7):
        x, y = path[i]
        dy = rng.choice((-1, 1))
        branch = [(x, y), (x-2, max(0, min(17, y+dy*4))),
                  (x-4, max(0, min(18, y+dy*5))), (x-3, max(0, min(18, y+dy*7)))]
        d.line(branch, fill='#c4c6f4bf')
    d.line(path, fill='#a6adf2d2', width=3)
    d.line(path, fill='#f5f2ff')
    for x, y in ends:
        d.line((x-2, y, x+2, y), fill='#fff2ce')
    return image


def save_sheet(name, frames, columns=1):
    width, height = frames[0].size
    sheet = blank((width*columns, height*(len(frames)//columns)))
    for index, frame in enumerate(frames):
        sheet.alpha_composite(frame, (width*(index%columns), height*(index//columns)))
    sheet.save(OUTPUT / (name+'.png'), optimize=True)


def air_guide():
    image = blank((52, 87))
    d = ImageDraw.Draw(image)
    # 세 장의 얇은 절곡 날개가 냉각핀 사이에서 올라와 오른쪽으로 굽는다.
    d.polygon([(1, 78), (9, 74), (39, 74), (44, 78), (39, 84), (4, 84)],
              fill='#242c34')
    d.line([(2, 78), (12, 76), (36, 76), (41, 78)], fill='#666c6b')
    screw(d, 9, 80)
    screw(d, 36, 80)
    for x, top, reach in ((4, 13, 51), (12, 26, 49), (21, 38, 47)):
        bend = [(x, 76), (x+1, top+21), (x+4, top+15), (x+10, top+8),
                (x+18, top+4), (reach-4, top), (reach, top)]
        inner = [(px+2, py+3) for px, py in reversed(bend)]
        d.polygon(bend+inner, fill='#43515b')
        d.line(bend, fill='#758189')
        d.line([(x+2, 74), (x+3, top+21), (x+6, top+16)], fill='#2d3740')
        d.line([(reach-7, top+2), (reach-2, top+1)], fill='#9b9c90')
    # 측판은 아래쪽만 막는다. 뒤쪽의 어두운 핀이 판 사이로 보인다.
    d.polygon([(3, 75), (3, 62), (7, 59), (15, 60), (27, 67), (34, 72),
               (35, 77)], fill='#323c45')
    d.line([(4, 62), (8, 60), (14, 61), (25, 67)], fill='#59626a')
    for x in (9, 15, 21):
        d.line((x, 68, x+2, 67), fill='#1a242d', width=2)
    d.line([(33, 34), (37, 31), (41, 32), (44, 30)], fill='#817c6e')
    stipple(image, 15, .08)
    return image


def airflow(frame, warning):
    image = blank((85, 95))
    d = ImageDraw.Draw(image)
    phase = 2*pi*frame/24
    rng = Random(771)

    def stream(x, lane):
        t = x/84
        # 상단 발판의 착지면을 지나며 상부 빈 공간으로 퍼지는 흩날림.
        return (28+23*lane + 21*(1-t)**3 - (17-13*lane)*t
                + (2+3*t)*sin(t*7+phase-lane*1.7))

    # 먼지 막은 연속된 사각 면 대신 분리된 굽은 갈래들로 보인다.
    for k, lane in enumerate((0, .30, .70, 1.)):
        start = round(1+(frame*2+k*11) % (10 if warning else 27))
        length = 13 if warning else (36, 49, 34, 51)[k]
        upper, lower = [], []
        for i in range(length):
            x = start + i
            y = stream(x, lane)
            w = (2 if warning else 4)*sin(pi*i/length)**.8
            upper.append((x, round(y-w)))
            lower.append((x, round(y+w*.55)))
        d.polygon(upper + lower[::-1], fill=(173, 178, 179, 31 if warning else 53))
        d.line(upper[3:-4], fill=(196, 192, 177, 61 if warning else 103))
    for i in range(21 if not warning else 9):
        t = (rng.random()+frame/24) % 1
        lane = rng.uniform(-.25, 1.26)
        x = round(t*(28 if warning else 86))
        y = round(stream(x, lane)+rng.uniform(-2, 2))
        length = rng.randrange(2, 10)
        alpha = round(204*min(1, 8*t, 9*(1-t)))
        d.line([(x-length, y+1), (x-3, y), (x, y-1)],
               fill=(196, 181, 153, alpha))
        if i % 4 == 0:
            d.point((x, y-2), fill=(217, 202, 171, alpha))
    # 오른쪽 높은 핀의 몸체 안에는 흐름이 들어가지 않는다.
    d.rectangle((41, 53, 84, 94), fill=(0,0,0,0))
    return image


def spring(frame):
    image = blank((38, 23))
    d = ImageDraw.Draw(image)
    d.polygon([(1, 18), (5, 15), (28, 15), (36, 18), (32, 21), (3, 21)], fill='#292f33')
    d.line([(2, 18), (7, 16), (29, 16)], fill='#626967')
    d.ellipse((8, 14, 29, 19), fill='#151e24')
    screw(d, 5, 18)
    screw(d, 32, 18)
    # 슬롯의 두 절개선과 중앙의 닳은 볼록면. 눌릴 때 양 끝은 계속 판에 닿는다.
    arch = [(6, 17)]
    for x in range(7, 31):
        theta = (x-6)/25*pi
        arch.append((x, round(17-(13-10*frame/8)*sin(theta)**.75)))
    d.polygon(arch+[(x+2,y+3) for x,y in reversed(arch)], fill='#656c6c')
    d.line(arch, fill='#a2a7a0')
    d.line(arch[8:16], fill='#c3c2b3')
    d.line([(x+2,y+3) for x,y in arch[6:22]], fill='#414b50')
    return image


def pins():
    image = blank((55, 25))
    d = ImageDraw.Draw(image)
    d.polygon([(0, 20), (6, 17), (48, 17), (54, 19), (51, 24), (2, 24)], fill='#323c3c')
    d.line([(1, 20), (17, 20), (20, 18), (32, 18)], fill='#736e5e')
    d.line([(3, 22), (23, 22), (29, 21), (41, 21)], fill='#63584e')
    # 원뿔형 땜납 필렛에서 서로 다른 길이와 각도로 잘린 실제 사각 리드가 나온다.
    for foot, tip, height in ((9, 6, 8), (19, 21, 2), (34, 32, 4), (44, 48, 7)):
        d.ellipse((foot-5, 16, foot+5, 21), fill='#272b2d')
        d.polygon([(foot-5,19), (foot-2,17), (foot,14), (foot+2,17), (foot+5,18),
                   (foot+3,20), (foot-3,20)], fill='#72797a')
        d.line([(foot-4,18),(foot-2,17),(foot,15)], fill='#aaada2')
        d.polygon([(foot-1,17),(tip-1,height+1),(tip+1,height),(foot+2,17)], fill='#50595b')
        d.line((foot-1,16,tip-1,height+1), fill='#969d9b')
        d.line((tip-1,height+1,tip+1,height), fill='#c7bead')
    stipple(image, 56, .05)
    return image


def damaged_board(warning):
    image = blank((85, 22))
    d = ImageDraw.Draw(image)
    # 무거운 모듈러 보드의 전단면과 가늘게 박리된 유리섬유 층.
    rim = [(0, 2), (8, 1), (52, 1), (55, 2), (62, 1), (79, 1),
           (84, 3), (80, 5), (82, 6), (76, 8), (74, 8), (66, 11),
           (39, 10), (21, 11), (3, 10)]
    d.polygon(rim, fill='#353b3b')
    d.polygon([(1, 3), (53, 3), (58, 4), (76, 2), (82, 3), (77, 6),
               (72, 6), (66, 8), (40, 8), (20, 9), (2, 8)], fill='#414a47')
    d.line([(1, 3), (23, 2), (42, 2)], fill='#84877b')
    d.line([(3, 9), (26, 10), (39, 9), (65, 10), (71, 8)], fill='#716653')
    for x in (15, 31, 62):
        d.line([(x, 5), (x+5, 5), (x+7, 3), (x+11, 3)], fill='#85877a')
        d.point((x, 6), fill='#b1ab92')
    d.polygon([(42, 2), (53, 2), (56, 4), (61, 4), (56, 7), (51, 9),
               (42, 7), (38, 7), (42, 4)], fill='#24282b')
    d.line([(50, 0), (49, 3), (52, 4), (47, 6), (48, 8), (45, 11)], fill='#161c20')
    d.line([(52, 2), (53, 4), (49, 6)], fill='#8e7560')
    d.line([(78, 7), (74, 10), (72, 10), (68, 13)], fill='#93806b')
    # 부품 면의 짧은 납땜 다리와, 왼쪽 소켓 속 접촉자 행.
    for x in (5, 9, 13, 22, 26):
        d.line((x, 11, x, 13), fill='#6a6860')
    d.polygon([(2, 11), (7, 11), (9, 14), (8, 19), (4, 20), (2, 17)], fill='#333a40')
    screw(d, 5, 16)
    stipple(image, 80, .12)
    if warning:
        d.line([(51, 0), (49, 3), (52, 4), (47, 7), (47, 8), (44, 12)], fill='#9b8065')
        d.line([(45, 11), (43, 14), (39, 15)], fill='#726653')
        for x,y in ((43,17),(48,20),(37,13),(69,16)):
            d.point((x,y), fill='#91806d')
    return image


def board_socket():
    image = blank((30, 52))
    d = ImageDraw.Draw(image)
    d.polygon([(1, 46), (7, 43), (16, 43), (19, 46), (16, 50), (3, 50)], fill='#303940')
    d.line([(2,46),(6,44),(16,44)], fill='#69706e')
    screw(d, 8, 47)
    d.polygon([(7,44),(8,13),(13,8),(23,6),(27,9),(25,15),(17,15),(13,21),
               (12,43)], fill='#39424a')
    d.line([(8,42),(9,14),(14,10),(20,9)], fill='#58626a')
    d.polygon([(10,6),(13,3),(26,3),(29,5),(29,9),(25,11),(13,11),(10,9)],
              fill='#333a3b')
    d.line([(12,5),(15,4),(24,4)], fill='#827c69')
    return image


def fan_guard():
    # 2월드 단위당 한 픽셀. 중앙 (-38..38, 아래 165..268)만 가드가 뜯겨 있다.
    image = blank((404, 404))
    d = ImageDraw.Draw(image)
    c = 202
    for radius, width in ((198, 3), (154, 4), (132, 2), (111, 2), (89, 2), (67, 2)):
        d.ellipse((c-radius, c-radius, c+radius, c+radius), outline='#222a32', width=width+2)
        d.arc((c-radius, c-radius, c+radius, c+radius), 145, 350, fill='#536069', width=1)
    for n in range(8):
        theta = (n+.5)*pi/4
        p = [(round(c + r*cos(theta)), round(c+r*sin(theta))) for r in (154, 200)]
        d.line(p, fill='#333c46', width=5)
    for sign in (-1,1):
        d.line([(c+sign*101, c+163), (c+sign*43,c+72), (c+sign*26,c+49)],
               fill='#39454d', width=4)
    # 나사로 고정한 하단 절곡 가드. 파손 경계 밖에서는 날끝이 판 뒤로 들어간다.
    d.polygon([(59, c+129), (65, c+83), (93, c+78), (149, c+80), (181, c+82),
               (184, c+86), (182, c+92), (185, c+97), (182, c+105), (184, c+114),
               (181, c+134), (77, c+141)], fill='#313b45')
    d.polygon([(222, c+83), (234, c+81), (307, c+79), (334, c+85), (345, c+127),
               (326, c+140), (222, c+135), (220, c+121), (223, c+113),
               (220, c+100), (223, c+94)], fill='#313b45')
    for start, stop in ((72,172),(234,326)):
        for y in range(c+87,c+132,8):
            for x in range(start + (y%16)//2,stop-8,12):
                d.line((x,y,x+6,y-1), fill='#1c252e', width=3)
                d.line((x+1,y+2,x+5,y+1), fill='#4a555d')
    d.rectangle((c-18,c+83,c+18,c+135), fill=(0,0,0,0))
    for points in ([(181, c+82),(184,c+86),(182,c+92),(185,c+97)],
                   [(222,c+83),(223,c+94),(220,c+100),(223,c+113)],
                   [(182,c+107),(184,c+114),(181,c+133)]):
        d.line(points, fill='#9d9082')
    for x in (76,160,242,325):
        screw(d, x, c+85)
    stipple(image, 413, .025)
    return image


def fan_sensor(phase):
    image = blank((17, 12))
    d = ImageDraw.Draw(image)
    d.polygon([(0,8),(2,4),(6,2),(12,2),(16,4),(16,8),(13,10),(2,10)],fill='#262d31')
    d.line([(2,5),(5,3),(12,3)],fill='#747770')
    color = ('#5b5950', '#e6b971', '#d58a52', '#7a705c')[phase]
    d.polygon([(5,5),(7,4),(12,4),(12,6),(10,7),(5,7)],fill=color)
    if phase in (1,2):
        d.line((7,4,10,4), fill='#fce0a8')
    return image


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with Image.open(OUTPUT.parent / 'components/intake-rotor.png') as rotor:
        alpha = rotor.getchannel('A').resize((95, 95), Image.Resampling.BOX)
        (OUTPUT / 'fan-blades.mask').write_bytes(bytes(value >= 120 for value in alpha.tobytes()))
    for name, image in [('terminals', contacts()), ('fan-duct', air_guide()), ('solder-pins', pins()),
                        ('board-socket', board_socket()), ('fan-guard', fan_guard())]:
        image.save(OUTPUT / (name+'.png'), optimize=True)
    save_sheet('discharge', [arcs(i, True) for i in range(8)] + [arcs(i) for i in range(8)])
    save_sheet('fibres', [airflow(i, warn) for warn in (True, False) for i in range(24)], columns=4)
    save_sheet('spring', [spring(i) for i in range(9)])
    save_sheet('fan-sensor', [fan_sensor(i) for i in range(4)])
    save_sheet('carbon-board', [damaged_board(warning) for warning in (False,True)])


if __name__ == '__main__':
    main()
