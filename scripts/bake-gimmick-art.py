"""접점, 판스프링과 땜면의 픽셀 시트를 굽는다."""

from math import pi, sin
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw


OUTPUT = Path(__file__).resolve().parents[1] / 'assets/levels/environment/gimmicks'
CONTACT_WIDTH = 320
LUG_WIDTH = 20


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
    image = blank((CONTACT_WIDTH, 27))
    d = ImageDraw.Draw(image)
    rng = Random(58)
    for _ in range(CONTACT_WIDTH * 2):
        x, y = rng.randint(LUG_WIDTH // 2, CONTACT_WIDTH - LUG_WIDTH // 2), rng.choice((19, 19, 20, 20, 20, 21, 22))
        d.line((x, y, x+rng.randint(0, 4), y),
               fill=rng.choice(('#191a1c99', '#292425b0', '#443c38b0', '#302b29a0')))
    left = terminal().resize((LUG_WIDTH, 25), Image.Resampling.NEAREST)
    image.alpha_composite(left, (0, 2))
    image.alpha_composite(left.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (CONTACT_WIDTH - LUG_WIDTH, 2))
    return image


def arcs(frame, warning=False):
    rng = Random(963+frame)
    image = blank((CONTACT_WIDTH, 27))
    d = ImageDraw.Draw(image)
    tip = LUG_WIDTH - 2
    ends = [(tip, 6), (CONTACT_WIDTH - 1 - tip, 6)]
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
    for x in range(tip + 7, ends[1][0] - 4, 8):
        path.append((x+rng.randint(-2, 2), rng.randint(2, 13)))
    path.append(ends[1])
    # 접점이 달린 금속 브래킷으로도 누전되어 지면의 탄화 흔적을 타고 흐른다.
    for x, direction in ((0, 1), (CONTACT_WIDTH-1, -1)):
        lower = [(x, 20), (x+3*direction, 18), (x+6*direction, 19),
                 (x+9*direction, 15), (x+10*direction, 11), (x+13*direction, 10),
                 (x+12*direction, 7), (x+15*direction, 6), (x+tip*direction, 6)]
        d.line(lower, fill='#b4aedb')
    d.line(path, fill='#a1a0e735', width=5)
    for i in range(3 + frame % 3, len(path)-2, 6):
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


def save_sheet(name, frames):
    width, height = frames[0].size
    sheet = blank((width, height*len(frames)))
    for index, frame in enumerate(frames):
        sheet.alpha_composite(frame, (0, height*index))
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


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, image in [('terminals', contacts()), ('solder-pins', pins())]:
        image.save(OUTPUT / (name+'.png'), optimize=True)
    save_sheet('discharge', [arcs(i, True) for i in range(8)] + [arcs(i) for i in range(8)])
    save_sheet('spring', [spring(i) for i in range(9)])


if __name__ == '__main__':
    main()
