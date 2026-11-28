"""승인한 환경 원화의 부품 대응과, 같은 후판 위에 실장되는 작은 조립군."""

from pathlib import Path


ART_V2 = Path(__file__).resolve().parents[1] / 'assets/levels/art-v2'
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

# 높은 출입구·수직 점프 동선이 닿는 모서리에는 전경 케이블을 놓지 않는다.
CLEAR_CORNERS = {
    ('power','core'): {'left','right'}, ('power','ring'): {'left'},
    ('power','braid'): {'left'}, ('power','needle'): {'left'},
    ('storage','S03'): {'left'},
    ('cooling','C03'): {'left'}, ('cooling','C05'): {'right'},
    ('cooling','C06'): {'left'}, ('cooling','C08'): {'left'},
    ('training','left'): {'left'},
}


def asset_path(region, name):
    if name.startswith('far'):
        return ART_V2 / ('far-' + region + '.png')
    if name in COMPONENTS:
        return ART_V2 / (COMPONENTS[name] + '.png')
    if name in STOCK:
        return ART_V2 / (name + '.png')
    return None


def assembly(name):
    """폭 안에 완전한 부품들을 놓는다. 반환값은 이름·왼쪽 비율·폭 비율."""
    if name in ('bulk-cap', 'filter-bank'):
        return (('capacitor-tall', 0., .27), ('capacitor-tall', .36, .23),
                ('capacitor-short', .69, .29))
    if name in ('atx-socket', 'harness-sockets'):
        return ((name, 0., .45), (name, .55, .45))
    return ((name, 0., 1.),)
