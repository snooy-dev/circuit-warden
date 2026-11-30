"""접점, 판스프링, 기판 고정구, 땜면과 정면 송풍구의 픽셀 시트를 굽는다."""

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


def board_trim(warning):
    """판금 바탕 위에 붙는 PCB 앞면의 패드·층간 단면·접촉자만 그린다."""
    image = blank((83, 20))
    d = ImageDraw.Draw(image)
    # 상판은 단면 끝까지 같은 두께를 유지한다. 앞면 금속 접점들은 수평으로 절단돼 있다.
    d.polygon([(1, 13), (81, 13), (81, 16), (77, 17), (4, 17)], fill='#292c30')
    d.line((3, 14, 80, 14), fill='#5a5651')
    d.line((7, 16, 75, 16), fill='#3c3938')
    for x in (10, 13, 16, 20, 23):
        d.line((x, 15, x, 17), fill='#918069')
    # 주석 버스와 두 개의 납땜 패드. 탄화는 고정 나사를 당긴 자리만 남긴다.
    d.line([(18, 9), (22, 9), (26, 7), (34, 7)], fill='#747672')
    d.line([(33, 7), (37, 7), (41, 10), (52, 10)], fill='#535754')
    for x,y in ((17,9),(35,7),(53,10)):
        d.ellipse((x-2,y-1,x+2,y+1),fill='#45494b')
        d.line((x-1,y-1,x,y-1),fill='#96968c')
    d.polygon([(65, 5), (70, 4), (75, 5), (80, 4), (81, 9), (77, 11),
               (69, 10)], fill='#22272b')
    d.ellipse((72, 4, 78, 8),fill='#716b5f')
    d.ellipse((73, 5, 77, 8),fill='#202429')
    fissure = [(75,7),(73,9),(75,10),(74,12),(77,14)]
    d.line(fissure, fill='#a18c70' if warning else '#554d45')
    if warning:
        for x, y in ((75, 17), (71,18), (78,19)):
            d.point((x, y), fill='#9e9280')
    return image


def board_jaw():
    image = blank((28, 19))
    d = ImageDraw.Draw(image)
    # 왼쪽 케이스 단면에서 나온 고정 소켓. 두 턱 사이의 슬롯에 판 끝이 물린다.
    d.polygon([(0, 5), (5, 2), (15, 2), (18, 4), (26, 4), (27, 6), (17, 7),
               (15, 9), (15, 12), (25, 12), (25, 14), (15, 15), (10, 18),
               (2, 16)], fill='#353d44')
    d.line([(1, 5),(6, 3),(15, 3),(18, 5),(25, 5)],fill='#70787b')
    d.line([(2, 14),(9, 16),(13, 14),(22, 13)],fill='#222a30',width=2)
    d.line([(14, 10),(15, 8),(24, 7)], fill='#151d24', width=2)
    screw(d, 8, 9)
    stipple(image, 55, .12)
    return image


def board_catch():
    image = blank((37, 43))
    d = ImageDraw.Draw(image)
    # 우측 높은 빔 아랫면에서 내려오는 프레스 브래킷과 빠져나온 고정 나사.
    d.polygon([(21, 0),(36, 0),(36, 4),(32, 6),(31, 26),(28, 30),
               (9, 37),(5, 38),(1, 36),(2, 34),(7, 34),(25, 27),(27, 24),
               (27, 6),(22, 5)], fill='#333b44')
    d.line([(23, 4),(28, 5),(28, 24),(26, 28),(8, 35),(2, 35)],fill='#6e7679')
    d.line([(30, 7),(30, 25),(27, 29),(12, 35)],fill='#232b34')
    d.polygon([(0, 34),(1, 31),(3, 31),(4, 35),(7, 35),(7, 37),(1, 37)],
              fill='#585b58')
    d.line((1,32,3,32),fill='#978c74')
    screw(d, 31, 4)
    stipple(image, 75, .14)
    return image


def fan_guard():
    image = blank((404,404))
    d = ImageDraw.Draw(image)
    c = 202
    # 철사 가드와 바깥쪽 고정 리브는 움직이지 않으며 날개와 같은 축을 쓴다.
    for radius, width in ((198,3),(154,3),(132,2),(111,2),(89,2),(67,2)):
        d.ellipse((c-radius,c-radius,c+radius,c+radius),outline='#222b32',width=width+2)
        d.arc((c-radius,c-radius,c+radius,c+radius),145,350,fill='#57616a',width=1)
    for n in range(8):
        theta = (n+.5)*pi/4
        ends = [(round(c+r*cos(theta)),round(c+r*sin(theta))) for r in (154,200)]
        d.line(ends,fill='#39434b',width=4)
    # 모터 아래쪽의 팬 토출 덕트. 뒤쪽 좁은 목과 앞으로 벌어진 양 옆 접힘이 깊이를 보인다.
    # 월드 x1000..1110, y167..475와 같은 열린 면을 남기고, 고정 가드는 바깥쪽에서 찬바람을 막는다.
    d.polygon([(132,184),(168,176),(177,182),(177,335),(167,344),(114,334),
               (105,313),(110,288),(121,255),(129,212)], fill='#323d47')
    d.polygon([(234,181),(244,177),(273,184),(282,207),(287,246),(302,295),
               (299,325),(287,339),(240,345),(232,335)], fill='#303a44')
    d.polygon([(165,189),(177,182),(177,335),(165,342)], fill='#49535a')
    d.polygon([(232,181),(243,188),(244,341),(232,335)], fill='#232c34')
    d.line([(131,187),(166,178),(177,182),(177,333)],fill='#747c7c')
    d.line([(233,334),(233,183),(243,179),(267,185)],fill='#6a747a')
    for sign, origin in ((-1,161),(1,249)):
        for row in range(12):
            extent = min(28,9 + row*2)
            y = 195+row*12
            d.line([(origin,y),(origin+sign*extent,y+3)],fill='#202a32',width=3)
            d.line([(origin+sign*2,y+2),(origin+sign*(extent-1),y+4)],fill='#45515a')
    for x,y in ((159,186),(135,228),(250,188),(271,229),(157,328),(255,329)):
        screw(d,x,y)
    stipple(image,413,.055)
    return image


def jet_frame(frame, warning):
    """토출구에서 관찰자 쪽으로 튀어나오며 커지고 멀어지는 먼지 섬유."""
    image = blank((146, 181))
    d = ImageDraw.Draw(image)
    rng = Random(305)
    if not warning:
        for n in range(5):
            t = (frame/24 + n*.23) % 1
            roll = n*2.3 + t*.83
            radius = 8 + 63*t*t
            points = []
            for k in range(12):
                a = roll+k*.052
                points.append((round(70+radius*cos(a)),round(85+radius*sin(a)*1.22)))
            opacity = round(50*min(1,6*t,5*(1-t)))
            d.line(points,fill=(159,165,166,opacity),width=max(1,round(3*t)))
            d.line(points[2:7],fill=(186,184,171,opacity+8),width=1)
    for j in range(28 if not warning else 13):
        angle = rng.uniform(0,2*pi)
        seed_speed = rng.choice((1,2))
        t = (rng.random()+frame*seed_speed/24) % 1
        root_x = cos(angle)*rng.uniform(4,15)
        root_y = sin(angle)*rng.uniform(7,22)
        # 방사선 대신 공기 속에서 제각기 돌며 다가오는 짧은 섬유·먼지 덩이.
        expansion = 1 + (2.3 if warning else 4.3)*t*t
        px = 70+root_x*expansion + sin(7*t+angle)*1.8
        py = 85+root_y*expansion + 5*t*t
        fade = min(1, 8*t, 7*(1-t))*(.56 if warning else 1)
        length = (1+3.8*t*t) * rng.uniform(.8,1.6)
        turn = angle+rng.uniform(-.75,.75)+t
        dx, dy = cos(turn)*length, sin(turn)*length
        color = (188,180,161,round(fade*(140+t*75)))
        shade = (122,128,130,round(fade*128))
        d.line([(round(px-dx),round(py-dy)),(round(px),round(py+1)),
                (round(px+dx*.5),round(py+dy*.5))], fill=shade, width=2 if t>.65 else 1)
        d.line([(round(px),round(py)),(round(px+dx*.5),round(py+dy*.5))], fill=color)
        if j%5 == 0 and t>.38:
            d.line((round(px-dx*1.8),round(py-dy*1.8),round(px-dx),round(py-dy)),
                   fill=(174,175,163,round(fade*80)))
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
    for name, image in [('terminals', contacts()), ('solder-pins', pins()), ('board-socket', board_jaw()),
                        ('board-catch', board_catch()), ('fan-guard', fan_guard())]:
        image.save(OUTPUT / (name+'.png'), optimize=True)
    save_sheet('discharge', [arcs(i, True) for i in range(8)] + [arcs(i) for i in range(8)])
    save_sheet('fan-jet', [jet_frame(i, warn) for warn in (True,False) for i in range(24)], columns=8)
    save_sheet('spring', [spring(i) for i in range(9)])
    save_sheet('fan-sensor', [fan_sensor(i) for i in range(4)])
    save_sheet('carbon-board', [board_trim(warning) for warning in (False,True)])


if __name__ == '__main__':
    main()
