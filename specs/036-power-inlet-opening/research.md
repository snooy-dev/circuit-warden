# Research: 기판 상태등과 전원 인렛에서 시작하는 오프닝

- **장면 인계**. New Game의 `CharacterScene`이 `PowerOpening`을 만들어 같은 레벨에서 조작을 넘긴다. 오프닝에 별도 장면 전환을 더할 경우 Skip과 인계 흐름이 분리되므로 기존 연출 객체를 확장한다. [장면](../../game/scene.py) · [기존 연출](../../game/story_intro.py)
- **방전 좌표**. `PowerSupplyMap.power_entry`는 첫 방의 `player_spawn.entry_origin`을 읽고 현재 낙뢰 효과와 공유한다. 기존 좌표에 인렛의 단자를 맞춰 시작 위치와 연결을 유지한다. [배치](../../game/power_supply_map.py) · [전원 구역 지도](../../assets/levels/power-supply/map.json)
- **오디오**. 엔진의 Pico2D 실행 경로는 `audio_on=False`로 초기화한다. 이번 미리보기는 시각 연출로 제공한다. [엔진 실행](../../engine/loop.py)
