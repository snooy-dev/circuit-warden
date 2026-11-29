"""검토한 방별 전투 배치. 위치·순찰 범위는 각 장면의 월드 좌표다."""
import json
from pathlib import Path

ENCOUNTERS = json.loads((Path(__file__).resolve().parents[1] /
                        'assets/levels/encounters.json').read_text(encoding='utf-8'))


def room_encounters(room):
    return ENCOUNTERS.get(room, ())
