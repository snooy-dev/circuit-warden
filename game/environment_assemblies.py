"""승인한 환경 원화의 부품 대응과, 같은 후판 위에 실장되는 작은 조립군."""

from pathlib import Path


ENVIRONMENT_ART = Path(__file__).resolve().parents[1] / 'assets/levels/environment'
COMPONENT_ART = ENVIRONMENT_ART / 'components'
STRUCTURE_ART = ENVIRONMENT_ART / 'structure'
BACKGROUND_ART = ENVIRONMENT_ART / 'backgrounds'
COMPONENTS = {
    'ac-inlet': 'inlet', 'fan-baffle': 'fan-shroud', 'emi-filter': 'emi',
    'transformer': 'transformer', 'isolation-slot': 'barrier', 'aux-bobbin': 'bobbin',
    'bulk-cap': 'capacitor-tall', 'pfc-choke': 'choke', 'solder-side': 'solder-board',
    'busbar-bend': 'busbar', 'earth-lug': 'earth-lug', 'rectifier-fins': 'heatsink',
    'harness-guide': 'harness', 'secondary-foil': 'shield', 'feedback-board': 'feedback',
    'atx-socket': 'socket', 'rectifier': 'rectifier', 'output-choke': 'choke',
    'filter-bank': 'capacitor-tall', 'distribution-bar': 'busbar',
    'distribution-board': 'board', 'harness-sockets': 'socket', 'sink': 'heatsink',
    'fan-frame': 'fan-shroud', 'air-guide': 'duct', 'exhaust': 'grille',
    'start-resistor': 'resistor', 'standby-transformer': 'transformer',
    'standby-leads': 'harness', 'optocoupler': 'chip',
}
STOCK = {'capacitor-tall', 'capacitor-short', 'board-seat', 'rear-panel',
         'corner-cables', 'fin', 'dust-film'}

# 워든 높이 83에 대한 환경 부품의 근경 투영 폭. 방 크기에 따라 부품을 줄이지 않는다.
# 중경은 같은 부품의 .72, 작은 원경 반복은 .18 배율로 고정한다.
NEAR_WIDTH = {
    'inlet': 440, 'fan-shroud': 980, 'emi': 430, 'transformer': 400,
    'barrier': 340, 'bobbin': 320, 'capacitor-tall': 220, 'capacitor-short': 160,
    'choke': 440, 'solder-board': 420, 'busbar': 420, 'earth-lug': 340,
    'heatsink': 500, 'harness': 1500, 'shield': 480, 'feedback': 420,
    'socket': 400, 'rectifier': 380, 'board': 420, 'duct': 520, 'grille': 500,
    'resistor': 240, 'chip': 240,
}


def component_width(name, layer):
    width = 840 if name in ('bulk-cap', 'filter-bank') else NEAR_WIDTH[COMPONENTS.get(name, name)]
    if name == 'standby-transformer':
        width = 280  # 주 변환기와 구별되는 소형 대기전원 변압기
    return width * {'far': .18, 'mid': .72, 'near': 1.}[layer]

# 높은 출입구·수직 점프 동선이 닿는 모서리에는 전경 케이블을 놓지 않는다.
CLEAR_CORNERS = {
    ('power','rift'): {'right'},
    ('power','archive'): {'right'}, ('power','breaker'): {'left','right'},
    ('power','output-terminal'): {'right'}, ('power','pocket'): {'right'},
    ('power','spindle'): {'right'},
    ('power','kiln'): {'right'},
    ('power','core'): {'left','right'}, ('power','ring'): {'left'},
    ('power','braid'): {'left'}, ('power','needle'): {'left'},
    ('storage','S03'): {'left'}, ('storage','S06'): {'right'},
    ('cooling','C01'): {'right'},
    ('cooling','C03'): {'left'}, ('cooling','C05'): {'right'},
    ('cooling','C06'): {'left'}, ('cooling','C08'): {'left','right'},
    ('training','left'): {'left','right'},
}

# 높은 접근로의 배선은 없애지 않고 외벽 쪽으로 물려 상단 실루엣만 남긴다.
RECESSED_CORNERS = {
    ('power','rift'): {'left'},
    ('power','spindle'): {'right'}, ('power','ring'): {'right'},
    ('power','kiln'): {'right'}, ('power','balcony'): {'left'},
    ('power','sump'): {'left'},
    ('storage','S01'): {'left'}, ('storage','S02'): {'left','right'},
    ('storage','S04'): {'left'}, ('storage','S06'): {'left'},
    ('storage','S07'): {'left'}, ('storage','S08'): {'left'},
    ('cooling','C01'): {'left'}, ('cooling','C05'): {'left'},
    ('cooling','C06'): {'right'}, ('cooling','C07'): {'left'},
    ('cooling','C02'): {'left','right'}, ('cooling','C04'): {'left'},
}


def asset_path(region, name):
    if name == 'optocoupler':
        return COMPONENT_ART / 'optocoupler-mounted.png'
    if name in ('transformer', 'standby-transformer'):
        return COMPONENT_ART / 'transformer-mounted.png'
    if name in ('rear-panel', 'equipment-plinth', 'shutter', 'board-seat'):
        return STRUCTURE_ART / (name + '.png')
    if name == 'corner-cables':
        return COMPONENT_ART / 'corner-cables.png'
    if region == 'power' and name in ('rotor', 'fan-shroud'):
        return COMPONENT_ART / ('intake-rotor.png' if name == 'rotor' else 'intake-frame.png')
    if name.startswith('far'):
        return BACKGROUND_ART / ('far-' + region + '.png')
    if name == 'wall':
        return STRUCTURE_ART / 'wall.png'
    if name in ('section-roof', 'section-foot'):
        return STRUCTURE_ART / 'face.png'
    if name == 'terrain' or name.startswith('walk-') or name in (
            'secondary-bus', 'board-edge', 'socket-sill', 'turned-lip'):
        return STRUCTURE_ART / 'ledge.png'
    if name in COMPONENTS:
        if COMPONENTS[name] == 'harness':
            return COMPONENT_ART / 'harness.png'
        return COMPONENT_ART / (COMPONENTS[name] + '.png')
    if name in STOCK:
        return COMPONENT_ART / (name + '.png')
    return None


def assembly(name):
    """폭 안에 완전한 부품들을 놓는다. 반환값은 이름·왼쪽 비율·폭 비율."""
    if name in ('bulk-cap', 'filter-bank'):
        return (('capacitor-tall', 0., .27), ('capacitor-tall', .36, .23),
                ('capacitor-tall', .69, .20))
    if name in ('atx-socket', 'harness-sockets'):
        return ((name, 0., .45), (name, .55, .45))
    return ((name, 0., 1.),)
