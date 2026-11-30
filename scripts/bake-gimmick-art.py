"""PSU 접점, 팬 덕트와 절연 덮개의 원본 픽셀·동작 시트를 굽는다."""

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


def duct():
    # 팬 케이스의 하단 턱에서 빠져나온 두 장의 가이드. 윗면과 가까운 쪽은 열려 있다.
    image = blank((110, 55))
    d = ImageDraw.Draw(image)
    # 저면 플랜지·나사. 바람을 받는 판 아래에 길게 물리고 뒤쪽은 팬의 턱에 겹친다.
    d.polygon([(0, 44), (6, 40), (72, 40), (84, 37), (97, 39), (99, 43),
               (86, 48), (21, 49), (0, 48)], fill='#232b33')
    d.line([(1, 44), (17, 43), (69, 43), (82, 40)], fill='#555e65')
    d.line([(5, 48), (27, 48), (31, 47)], fill='#414850')
    screw(d, 8, 45)
    screw(d, 65, 44)

    # 뒷날은 높은 팬 프레임에서 바닥으로 휘고 수평 방향으로 펴져 바람을 보낸다.
    # 판 자유단 아래로 배경이 드러나도록 앞날과의 사이를 투명하게 보존한다.
    back = [(6, 12), (11, 10), (21, 11), (24, 14), (28, 20), (33, 25),
            (39, 29), (48, 31), (60, 32), (76, 31), (94, 26), (100, 26),
            (95, 30), (75, 36), (59, 38), (46, 38), (35, 35), (26, 30),
            (20, 25), (15, 19), (11, 16), (6, 16)]
    d.polygon(back, fill='#424e59')
    d.line([(7, 12), (13, 11), (20, 12), (23, 15), (28, 21), (33, 26),
            (39, 30), (48, 32), (60, 33), (74, 32)], fill='#626c74')
    d.line([(26, 29), (35, 34), (46, 37), (59, 37), (74, 35),
            (94, 30), (99, 27)], fill='#2a343e', width=2)
    d.line([(69, 34), (78, 33), (95, 28)], fill='#535e68')
    # 프레임과 같은 텅에 박은 상부 리벳. 왼쪽은 평면 체결부라서 독립 몸체로 닫지 않는다.
    d.polygon([(1, 10), (4, 8), (14, 8), (19, 12), (17, 16), (2, 16)],
              fill='#3c4853')
    d.line([(2, 10), (5, 9), (12, 9)], fill='#69737a')
    screw(d, 8, 12)

    # 앞쪽 절곡 가이드는 넓은 곡면의 안쪽이 보인다. 바람은 각도차가 좁아지는 우단에서 빠진다.
    floor = [(12, 33), (17, 32), (26, 35), (37, 38), (50, 40), (64, 39),
             (77, 36), (97, 29), (104, 28), (100, 33), (87, 39), (73, 44),
             (60, 46), (43, 46), (29, 43), (19, 38), (12, 37)]
    d.polygon(floor, fill='#48545e')
    d.line([(17, 33), (26, 36), (37, 39), (50, 41), (64, 40), (77, 37),
            (97, 30)], fill='#58636b')
    d.line([(19, 37), (29, 42), (43, 45), (60, 45), (70, 44)],
           fill='#313c46', width=2)
    # 거터 끝에만 접어 올린 타공 가드. 경사진 실루엣 뒤로 채널 내부가 열린다.
    d.polygon([(70, 43), (78, 39), (90, 32), (99, 25), (103, 25),
               (102, 32), (96, 36), (80, 43), (73, 45)], fill='#505d67')
    d.line([(72, 42), (80, 38), (91, 31), (100, 25), (103, 25)],
           fill='#747d80')
    for x, y in ((79, 40), (84, 37), (89, 35), (94, 32), (99, 29)):
        d.line((x, y, x+2, y-1), fill='#202a33', width=2)
        d.point((x+1, y+1), fill='#737b7b')
    # 아래 베젤과 리벳 사이의 먼지 섬유.
    d.line([(14, 44), (17, 43), (19, 44), (22, 43)], fill='#68665d')
    d.line([(49, 42), (52, 41), (55, 41)], fill='#656860')
    stipple(image, 23, .09)
    return image


def wind(frame, warning=False):
    image = blank((150, 80))
    d = ImageDraw.Draw(image)
    rng = Random(343)
    for i in range(15):
        t = (rng.random() + frame/20) % 1
        lane, wave = rng.random(), rng.random()*2*pi
        x = int(t*(48 if warning else 149))
        # 토출 전에는 립 가까이에 붙은 섬유만 들썩인다.
        # 두 얇은 가이드가 만나는 낮은 토출구에서 시작해 처음에는 좁고 멀리서 퍼진다.
        low, high = (60-11*t, 69) if warning else (61-57*t, 68+10*t)
        y = round(low + lane*(high-low) + sin(wave+t*7)*(2 if warning else 4))
        alpha = round(175 * min(1, 9*t, 6*(1-t)) * (.70 if warning else 1))
        length = 3 + round(lane*(4 if warning else 9))
        tail = y + (1 if lane < .6 else -1)
        d.line([(x-length, tail), (x-3, y)], fill=(172, 160, 138, alpha//2))
        d.line([(x-3, y), (x, y)], fill=(190, 180, 160, alpha))
        if i % 4 == 0:
            d.point((x-1, y-1), fill=(206, 195, 174, alpha))
    return image


def leaf(frame):
    # 단면 뷰에서 보이는 판의 폭은 뒤쪽으로 짧게 투영한다. 넘어갈 때 윗면과 절단면이 함께 회전한다.
    image = blank((83, 80))
    d = ImageDraw.Draw(image)
    angle = pi/2 * (1-frame/16)
    ca, sa = cos(angle), sin(angle)

    def p(length, depth=0, thickness=0):
        # depth=1 은 뒤쪽 긴 변이다. 수평에서 2px, 수직에서 10px 정도의 면이 보인다.
        return (round(14 + ca*length + depth*(3 + 9*sa) - sa*thickness),
                round(67 - sa*length - depth*2 - ca*thickness))

    def poly(vertices, color):
        d.polygon([p(*vertex) for vertex in vertices], fill=color)

    def line(vertices, color):
        d.line([p(*vertex) for vertex in vertices], fill=color)

    # 아래 베벨·얇은 절연지 적층·두 구멍이 뚫린 전단부.
    end = 61
    profile = [(0, 0), (end-4, 0), (end-2, .2), (end, .25), (end, .65),
               (end-3, 1), (3, 1), (0, .8)]
    poly([(l, v, -3) for l, v in profile], '#252627')
    poly([(0, 0, -3), (end-4, 0, -3), (end-4, 0, 2), (0, 0, 2)], '#413c38')
    line([(3, 0, -1), (end-5, 0, -1)], '#716557')
    line([(6, 0, -2), (end-5, 0, -2)], '#353332')
    poly([(l, v, 2) for l, v in profile], '#484340')
    # 얇게 절곡된 뒤쪽 턱과 성형선. 수지의 넓은 면은 균일한 무광으로 남긴다.
    poly([(3, .82, 2), (end-3, .82, 2), (end-3, 1, 2), (3, 1, 2)], '#383739')
    line([(3, .82, 2), (end-3, .82, 2)], '#59534c')
    line([(46, 1, 2), (end-3, 1, 2), (end, .65, 2)], '#74695a')
    line([(3, 0, 2), (18, 0, 2)], '#6b6053')
    for l, z in ((5, .17), (6, .25), (26, .7), (27, .55), (54, .2), (55, .3)):
        line([(l, z, 2), (l+1, z+.1, 2)], '#756a5b')
    for l, z in ((51, .64), (8, .58)):
        poly([(l-2.4, z-.12, 2), (l+2.4, z-.12, 2), (l+3, z, 2),
              (l+2, z+.15, 2), (l-2.5, z+.15, 2)], '#27292c')
        line([(l-2.2, z-.13, 2), (l+1.4, z-.13, 2)], '#7d705e')
    # 판 몸체를 물고 있는 프레스 금속 걸쇠. 수직 상태에서 지상 검격 높이에 위치한다.
    poly([(24, -.15, 3), (26, -.23, 3), (34, -.23, 3), (35, .72, 3),
          (32, .91, 3), (25, .86, 3)], '#414344')
    tip = -.30 if frame == 0 else .28
    poly([(26, tip, 4), (28, tip, 4), (28, .58, 4), (32, .58, 4),
          (32, .85, 4), (26, .82, 4)], '#a38e6d')
    line([(28, tip, 4), (28, .46, 4), (31, .5, 4)], '#c6b697')
    poly([(31, 0, 4), (33, 0, 4), (33, .39, 4), (31, .39, 4)], '#916b50')
    return image


def mounting():
    image = blank((83, 23))
    d = ImageDraw.Draw(image)
    # 축을 돌려 지면과 같은 높이가 되는 덮개. 반대편은 판을 받아 주는 접힌 금속 턱.
    d.polygon([(1, 7), (4, 5), (14, 5), (17, 7), (17, 11), (14, 14),
               (13, 19), (9, 20), (6, 17), (6, 11), (1, 10)], fill='#3a3e40')
    d.line([(2, 7), (5, 6), (11, 6)], fill='#828078')
    d.line([(6, 11), (7, 16), (9, 17)], fill='#67665e')
    screw(d, 10, 16)
    d.ellipse((10, 3, 19, 11), fill='#23272a')
    d.ellipse((11, 3, 18, 10), fill='#77756d')
    d.ellipse((13, 5, 17, 9), fill='#383b3b')
    d.line((14, 5, 16, 5), fill='#a39b83')
    d.polygon([(72, 8), (76, 7), (82, 7), (82, 10), (77, 11), (77, 15),
               (74, 15), (74, 10), (72, 10)], fill='#40454a')
    d.line([(72, 8), (77, 7), (81, 7)], fill='#8b8a7b')
    stipple(image, 44)
    return image


def save_strip(name, frames):
    width, height = frames[0].size
    sheet = blank((width, height*len(frames)))
    for index, frame in enumerate(frames):
        sheet.alpha_composite(frame, (0, height*index))
    sheet.save(OUTPUT / (name+'.png'), optimize=True)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, image in [('terminals', contacts()), ('fan-duct', duct()), ('hinge', mounting())]:
        image.save(OUTPUT / (name+'.png'), optimize=True)
    save_strip('discharge', [arcs(i, True) for i in range(8)] + [arcs(i) for i in range(8)])
    save_strip('fibres', [wind(i, warn) for warn in (True, False) for i in range(20)])
    save_strip('cover', [leaf(i) for i in range(17)])


if __name__ == '__main__':
    main()
