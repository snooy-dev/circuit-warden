"""방별 전투 역할 후보를 실제 발판·출입구 여유와 대조해 정적 배치를 만든다."""

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from game.enemy import ENEMY_TYPES
from game.region_rooms import REGIONS
from game_framework.collision import overlaps


OUTPUT = ROOT / 'assets/levels/encounters.json'
SAFE_DISTANCE = 220

# 종류, 방 안 선호 가로 위치, 선호 발 높이. 0은 방 바닥, 1은 방 천장이다.
# 좌우 쌍은 서로 다른 길을 맡고 큰 방은 상·하단 교전을 따로 둔다.
PLANS = {
    'intake': [],
    'rift': [('cooling_fan', .42, .70), ('diode_hopper', .66, .25), ('coil_sentry', .32, .12)],
    'gauge': [('metal_dust', .38, .10), ('coil_sentry', .71, .18), ('diode_hopper', .55, .46)],
    'core': [('coil_sentry', .30, .22), ('diode_hopper', .66, .18),
             ('cooling_fan', .48, .65), ('leaking_capacitor', .74, .79)],
    'archive': [('diode_hopper', .45, .27)],
    'spindle': [('leaking_capacitor', .76, .18)],
    'catch': [('metal_dust', .31, .45), ('diode_hopper', .73, .16)],
    'ring': [('leaking_capacitor', .62, .29), ('coil_sentry', .30, .12), ('diode_hopper', .77, .64)],
    'braid': [('metal_dust', .25, .56), ('diode_hopper', .53, .22), ('coil_sentry', .79, .22)],
    'sump': [('cooling_fan', .40, .42), ('coil_sentry', .71, .24)],
    'earth': [('diode_hopper', .66, .20), ('leaking_capacitor', .43, .62)],
    'kiln': [('leaking_capacitor', .24, .12), ('coil_sentry', .73, .26), ('cooling_fan', .46, .61)],
    'balcony': [('cooling_fan', .45, .28), ('diode_hopper', .72, .14), ('coil_sentry', .26, .68)],
    'needle': [('diode_hopper', .33, .30), ('cooling_fan', .63, .54)],
    'pocket': [('metal_dust', .28, .18), ('leaking_capacitor', .72, .15)],
    'crown': [('diode_hopper', .34, .21), ('coil_sentry', .59, .47)],
    'porcelain': [],
    'breaker': [('metal_dust', .32, .10)],
    'load-test-chamber': [],
    'output-terminal': [],
    'S01': [('metal_dust', .33, .15), ('diode_hopper', .66, .20)],
    'S02': [('coil_sentry', .29, .27), ('leaking_capacitor', .49, .23), ('diode_hopper', .69, .40)],
    'S03': [('leaking_capacitor', .76, .27), ('diode_hopper', .48, .12)],
    'S04': [('metal_dust', .59, .34, 106)],  # 왼쪽 턱에서 싸우거나 핀 홈 너머로 빠져나간다.
    'S05': [('leaking_capacitor', .84, .40)],
    'S06': [('leaking_capacitor', .39, .22), ('metal_dust', .72, .11, 160), ('coil_sentry', .72, .56)],
    'S07': [('diode_hopper', .52, .21)],
    'S08': [('coil_sentry', .48, .55), ('leaking_capacitor', .78, .46)],
    'C01': [('diode_hopper', .73, .14), ('coil_sentry', .72, .58)],
    'C02': [('leaking_capacitor', .36, .25), ('cooling_fan', .60, .58), ('diode_hopper', .76, .14, 140)],
    'C03': [('coil_sentry', .25, .72), ('leaking_capacitor', .49, .58), ('cooling_fan', .73, .44)],
    'C04': [],  # 넓어진 갭의 이륙·착지 판단을 분리한다.
    'C05': [('diode_hopper', .36, .12), ('leaking_capacitor', .74, .33)],
    'C06': [('cooling_fan', .31, .49), ('leaking_capacitor', .77, .55), ('diode_hopper', .73, .11)],
    'C07': [('diode_hopper', .51, .23)],
    'C08': [('leaking_capacitor', .48, .47), ('cooling_fan', .73, .53)],
    'training': [('diode_hopper', .14, .36), ('diode_hopper', .64, .43)],
}

# 실제 경로·화면 검토에서 확정한 위치. 방/종류별 후보 생성 뒤 적용하며,
# 아래 물리·출입구·탄 경로 검사를 그대로 통과해야 한다.
# 값은 (x, 발 높이, 순찰 왼쪽, 순찰 오른쪽)이다.
AUTHORED_POSITIONS = {
    ('core', 0): (400, -740, 400, 400),
    ('core', 2): (951.6, 204.0, 856.6, 1046.6),
    ('ring', 2): (-1670, -370, -1750, -1590),
    ('balcony', 2): (2907.0, 496.0, 2907.0, 2907.0),
    ('needle', 1): (5981, 270, 5931, 6031),
    ('sump', 0): (2260, -1080, 2165, 2355),
    ('S02', 1): (778, 105, 778, 778),
    ('S02', 2): (1280, 85, 1210, 1350),
    ('S04', 0): (921, 250, 868, 974),
    ('S06', 1): (1240, 90, 1160, 1320),
    ('S06', 2): (1340, 450, 1340, 1340),
    ('S08', 1): (516.0, 265, 516.0, 516.0),
    ('C01', 1): (1050, 420, 1050, 1050),
    ('C02', 1): (972, 440, 877, 1067),
    ('C06', 0): (495.9, 400, 400.9, 590.9),
    ('C07', 0): (1323, 167, 1302, 1344),
    ('training', 3): (628.0, -52, 548.0, 708.0),
}


def merged(intervals):
    result = []
    for left, right in sorted(intervals):
        if right <= left:
            continue
        if result and left <= result[-1][1]:
            result[-1] = result[-1][0], max(result[-1][1], right)
        else:
            result.append((left, right))
    return result


def intersect(first, second):
    return merged((max(l, a), min(r, b)) for l, r in first for a, b in second)


def subtract(intervals, cuts):
    for a, b in cuts:
        intervals = [(x, y) for l, r in intervals for x, y in ((l, min(r, a)), (max(l, b), r)) if y > x]
    return intervals


def footprint_spans(room, y, height):
    levels = {y + .001, y + height - .001}
    for _, b, _, t in room['footprints']:
        for edge in (b, t):
            if y < edge < y + height:
                levels.update((edge - .001, edge + .001))
    spans = [(-math.inf, math.inf)]
    for level in levels:
        spans = intersect(spans, [(l, r) for l, b, r, t in room['footprints'] if b < level < t])
    return spans


def geometry(*, physical=True):
    data = json.loads((ROOT / 'assets/levels/power-supply/map.json').read_text(encoding='utf-8'))
    hw, hh = data['world']['width'] / 2, data['world']['height'] / 2

    def point(x, y):
        return x - hw, hh - y

    def rect(x, y, w, h):
        return x - hw, hh - y - h, x - hw + w, hh - y

    terrain = [rect(*r) for r in data['collision']['rects']]
    # 닫힌 장치를 포함한 후보로 검사해 잠금 상태에도 몸통·발사가 겹치지 않는다.
    terrain += [rect(*d['rect']) for d in data['collision']['power_devices']]
    terrain.append(rect(*data['collision']['busbar']))
    rooms = {}
    stations = [point(d['x'], d['y']) for d in data['interactions']]
    for r in data['camera']['rooms']:
        key = r['id']
        ports = [point(p[3], p[4]) for p in data['passages'] if key in p[:2]]
        rooms[key] = dict(bounds=rect(*r['rect']), footprints=[rect(*p) for p in r['footprint']],
                          terrain=terrain, safe=ports + stations)
    for region in REGIONS.values():
        for key, r in region.items():
            ports = list(r.exits.values())
            if key == 'S01':
                ports.append((93, r.terrain[0][3]))
            rooms[key] = dict(bounds=(0, 0, *r.size), footprints=[(0, 0, *r.size)],
                              terrain=list(r.terrain), safe=ports)
    training = json.loads((ROOT / 'assets/levels/calibration/layout.json').read_text(encoding='utf-8'))
    rooms['training'] = dict(bounds=(-1920, -360, 1920, 360), footprints=[(-1920, -360, 1920, 360)],
                             terrain=[(-1920, -360, 1920, -180), (-1920, -180, -1888, 360),
                                      (1888, -180, 1920, 360), training['low_wall'],
                                      *training['platforms'], *training['case_solids']],
                             safe=[(1816, 48)])
    boss = next(e for e in data['enemies'] if e['kind'] == 'power_assembly')
    preserved = {'load-test-chamber': [dict(kind=boss['kind'], position=point(*boss['position']),
                                           x_limits=[x - hw for x in boss['x_limits']])],
                 'training': [dict(kind='metal_dust', position=(220, -180), x_limits=(110, 330)),
                              dict(kind='metal_dust', position=training['dust_lane'][0],
                                   x_limits=tuple(training['dust_lane'][1]))]}
    return (physical_geometry(rooms) if physical else rooms), preserved


def physical_geometry(rooms, encounters=None):
    """렌더링 자원만 대체하고 런타임 맵의 실제 carve·장치 충돌을 읽는다."""
    from game.power_supply_map import PowerSupplyMap
    from game.region_scene import RegionMap
    from game.training_map import TrainingMap

    if encounters is None:
        encounters = json.loads(OUTPUT.read_text(encoding='utf-8'))
    result = {key: dict(room) for key, room in rooms.items()}
    images = MagicMock()
    with patch('game.power_supply_map.LayeredEnvironment'), \
            patch('game.power_supply_map.room_encounters', side_effect=lambda key: encounters.get(key, ())):
        power = PowerSupplyMap(images)
        terrain = [c.bounds for c in power.terrain]
        terrain.extend(bounds for _, bounds in power.devices)
        terrain.append(power.busbar)
        for key in power.rooms:
            result[key]['terrain'] = terrain
    with patch('game.region_scene.LayeredEnvironment'), \
            patch('game.region_scene.pico.SDL_SetTextureScaleMode', return_value=0):
        region = RegionMap(images, False)
        for rooms_in_region in REGIONS.values():
            for key in rooms_in_region:
                region.load(key)
                result[key]['terrain'] = [c.bounds for c in region.colliders]
    result['training']['terrain'] = [c.bounds for c in TrainingMap.colliders]
    return result


def body(kind):
    return ENEMY_TYPES[kind].body.bounds


def corridor(room, kind, y):
    left, _, right, height = body(kind)
    clearance = height + (ENEMY_TYPES[kind].JUMP_HEIGHT + 8 if kind == 'diode_hopper' else 2)
    spans = footprint_spans(room, y, clearance)
    if kind != 'cooling_fan':
        spans = intersect(spans, merged((l, r) for l, _, r, top in room['terrain'] if abs(top - y) < 1e-6))
    spans = subtract(spans, [(l, r) for l, bottom, r, top in room['terrain']
                             if bottom < y + clearance and top > y + .001])
    spans = [(l - left + 4, r - right - 4) for l, r in spans if r - l > right - left + 8]
    if kind == 'leaking_capacitor':
        left, _, right, pulse_height = ENEMY_TYPES[kind].attack_body.bounds
        pulse_spans = subtract(footprint_spans(room, y, pulse_height),
                               [(l, r) for l, bottom, r, top in room['terrain']
                                if bottom < y + pulse_height and top > y + .001])
        spans = intersect(spans, [(l - left + 4, r - right - 4) for l, r in pulse_spans])
    cuts = []
    for x, sy in room['safe']:
        dy = max(y - sy, sy - (y + height), 0)
        if dy < SAFE_DISTANCE:
            reach = math.sqrt(SAFE_DISTANCE ** 2 - dy ** 2)
            cuts.append((x - reach - right, x + reach - left))
    return subtract(spans, cuts)


def lane_distance(first, second):
    a, b = body(first['kind']), body(second['kind'])
    ax, ay = first['position']
    bx, by = second['position']
    return math.hypot(max(first['x_limits'][0] + a[0] - second['x_limits'][1] - b[2],
                          second['x_limits'][0] + b[0] - first['x_limits'][1] - a[2], 0),
                      max(ay - by - b[3], by - ay - a[3], 0))


def shot_clear(room, x, y):
    """양방향 모두 실제 탄 경로 200 이상을 확보한다."""
    clear = []
    l, _, r, _ = room['bounds']
    for side in (-1, 1):
        endpoint = max(l + 10, x - 220) if side < 0 else min(r - 10, x + 220)
        beam = (min(x, endpoint) - 10, y + 28, max(x, endpoint) + 10, y + 44)
        clear.append(abs(endpoint - x) >= 220 - .001 and not any(overlaps(beam, rect) for rect in room['terrain']))
    return all(clear)


def choose(room, slot, placed):
    kind, fx, fy, *lane_width = slot
    l, b, r, t = room['bounds']
    wanted = l + (r - l) * fx, b + (t - b) * fy
    levels = {top for _, _, _, top in room['terrain'] if b < top < t}
    if kind == 'cooling_fan':
        levels = {round(wanted[1]), *(y + offset for y in levels for offset in (80, 128))}
    width = lane_width[0] if lane_width else {'metal_dust': 180, 'diode_hopper': 160, 'cooling_fan': 190}.get(kind, 0)
    candidates = []
    for y in levels:
        for low, high in corridor(room, kind, y):
            if high - low < width:
                continue
            # 선호점과 발판 양끝/중앙만 대조한다. 균일 격자로 개체를 뿌리지 않는다.
            for x in {max(low + width / 2, min(high - width / 2, wanted[0])),
                      low + width / 2, high - width / 2, (low + high) / 2}:
                entry = dict(kind=kind, position=(round(x, 3), round(y, 3)),
                             x_limits=(round(x - width / 2, 3), round(x + width / 2, 3)))
                if kind == 'coil_sentry' and not shot_clear(room, *entry['position']):
                    continue
                if any(lane_distance(entry, other) < 150 for other in placed):
                    continue
                score = abs(x - wanted[0]) + 1.6 * abs(y - wanted[1])
                candidates.append((score, x, y, entry))
    if not candidates:
        raise ValueError(f'안전한 후보 없음: {slot}')
    return min(candidates, key=lambda c: c[:3])[3]


def validate(rooms, encounters):
    errors = []
    for key, entries in encounters.items():
        room = rooms[key]
        for index, entry in enumerate(entries):
            kind = entry['kind']
            x, y = entry['position']
            lo, hi = entry['x_limits']
            left, _, right, height = body(kind)
            label = f'{key}[{index}] {kind}'
            if not lo <= x <= hi:
                errors.append(label + ': 위치가 순찰 범위 밖')
            swept = (lo + left, y, hi + right, y + height)
            if any(overlaps(swept, rect) for rect in room['terrain']):
                errors.append(label + ': 몸통/순찰 지형 겹침')
            if kind == 'leaking_capacitor':
                pulse = ENEMY_TYPES[kind].attack_body.bounds_at((x, y))
                if any(overlaps(pulse, rect) for rect in room['terrain']):
                    errors.append(label + ': 방전 범위 지형 겹침')
            if kind == 'power_assembly':
                continue
            if not any(a - .001 <= lo <= hi <= z + .001 for a, z in corridor(room, kind, y)):
                errors.append(label + ': 접지/도약/출입구 안전 범위 위반')
            if kind == 'coil_sentry' and not shot_clear(room, x, y):
                errors.append(label + ': 첫 탄 경로 부족')
    if errors:
        raise ValueError('\n'.join(errors))


def fit_physical(room, entry, others):
    """깎인 어깨에 걸린 배치만 같은 발판 안으로 옮기며 순찰 폭은 보존한다."""
    if entry['kind'] == 'power_assembly':
        return entry
    x, y = entry['position']
    lo, hi = entry['x_limits']
    spans = corridor(room, entry['kind'], y)
    if any(a - .001 <= lo <= hi <= b + .001 for a, b in spans):
        return entry
    half = (hi - lo) / 2
    choices = []
    for left, right in spans:
        if right - left < hi - lo:
            continue
        shifted = round(max(left + half, min(right - half, x)), 3)
        candidate = dict(entry, position=(shifted, y), x_limits=(shifted - half, shifted + half))
        if all(lane_distance(candidate, other) >= 150 for other in others):
            choices.append((abs(shifted - x), shifted, candidate))
    if not choices:
        raise ValueError(f'둥근 지형 위 같은 발판에 배치 불가: {entry}')
    return min(choices, key=lambda choice: choice[:2])[2]


def build():
    rooms, preserved = geometry(physical=False)
    encounters = {}
    for key, slots in PLANS.items():
        placed = list(preserved.get(key, ()))
        for slot in slots:
            try:
                placed.append(choose(rooms[key], slot, placed))
            except ValueError as error:
                raise ValueError(f'{key}: {error}') from error
        encounters[key] = placed
    physical = physical_geometry(rooms, encounters)
    for key, entries in encounters.items():
        for index, entry in enumerate(entries):
            entries[index] = fit_physical(physical[key], entry, entries[:index] + entries[index + 1:])
    for (key, index), (x, y, left, right) in AUTHORED_POSITIONS.items():
        encounters[key][index].update(position=(x, y), x_limits=(left, right))
    validate(physical_geometry(rooms, encounters), encounters)
    return encounters


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help='기존 JSON과 재생성 결과·기하 검사를 비교한다.')
    mode.add_argument('--validate-existing', action='store_true', help='저장된 배치를 현재 런타임 지형에서 검사한다.')
    args = parser.parse_args()
    if args.validate_existing:
        result = json.loads(OUTPUT.read_text(encoding='utf-8'))
        rooms, _ = geometry(physical=False)
        validate(physical_geometry(rooms, result), result)
    else:
        result = build()
        if args.check and json.loads(OUTPUT.read_text(encoding='utf-8')) != json.loads(json.dumps(result)):
            raise SystemExit('배치 JSON이 현재 지형과 생성 기준에 맞지 않습니다.')
        if not args.check:
            OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for group, keys in [('power', [key for key in result if key not in {'training', *REGIONS['storage'], *REGIONS['cooling']}]),
                        ('storage', REGIONS['storage']), ('cooling', REGIONS['cooling']), ('training', ['training'])]:
        counts = Counter(e['kind'] for key in keys for e in result[key])
        print(group, sum(counts.values()), dict(counts))
    print('몸통·순찰·접지·도약 여유·안전거리·탄 발사 공간 검사 통과')


if __name__ == '__main__':
    main()
