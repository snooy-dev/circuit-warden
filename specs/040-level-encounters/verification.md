# Verification: 통로·발판·지역 전투

날짜: 2026-11-29. 현재 최종 지형 검증 진행 중이며 아래에 실제 확인한 결과만 기록한다.

## 요구사항과 구현

- FR-001: 열린 출구는 청백색, 잠긴 출구는 낮은 앰버색으로 개구부와 바닥을 밝힌다. 수평·수직 주 변환부 통로와 후반/대기전원 장면 출입구에 적용했다.
- FR-002: 기존 점프·충돌 크기를 유지하고 낮은 선반 밑공간을 고체턱으로 정리하거나 선반 위치·길이·오름길을 수정했다. 방 연결·보상·잠금 조건은 유지한다. 최종 오름길 결과는 아래에 갱신한다.
- FR-003: [주요 지역 16곳·방 표본 12실](../../docs/research/encounter-density.md)을 비교했다. 지역 명단의 무해 생물·위험물, 배치 기준점과 실제 동시 교전, 출입구 범위와 실제 보행 거리의 차이를 구분했다.
- FR-004: 새 원화 두 장을 제작하고 4포즈·16색·이진 알파·최근접 2배 규격으로 통합했다. 다이오드는 도약·중력·지형 충돌, 코일은 충전·수평탄·지형 차폐를 사용한다. 원화/게임 시트의 외형과 실제 게임 크기를 직접 관찰했다. 최종 시트에 잘림·팔레트 초과 경고가 없다.
- FR-005: 일반 적 77마리(주 변환부37·출력부18·냉각부18·대기전원부4)와 기존 보스1마리. 시작실·출력 단자실·선택 보상실은 비워 뒀다. 스폰은 [전투 배치](../../assets/levels/encounters.json)가 소유한다.
- FR-006: 방별 적 체력 저장과 장면 왕복 복구·R 초기화를 연결했다. 죽은 적은 방 왕복으로 재생성되지 않으며 살아 있는 적은 원점에서 새 예고를 시작한다.

## 자동 검사

게임 Python은 워크트리 `.venv/Scripts/python.exe`다. 변경 동작만 골랐으며 전체 회귀는 실행하지 않았다.

| 실제 명령 (`python`은 위 게임 경로) | 결과 |
|---|---|
| `python -m unittest tests.unit.test_field_enemy_behaviors -v` | 12개 통과. 예고·도약·절벽/벽/천장·탄 차폐·시간 분할·검 피해·상단 반동·높은 턱 귀환 |
| `python -m unittest tests.integration.test_region_encounters.RegionEncounterTests -v` | 3개 통과. 실제 자산의 공격·방/장면 왕복·처치/부상 보존·R 초기화 |
| `python -m unittest tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_spawns_clear_terrain_and_controls_and_reset tests.integration.test_region_scene.RegionSceneTests.test_walk_secondary_and_standby_round_trips tests.integration.test_region_scene.RegionSceneTests.test_all_shutters_stop_walking_and_only_the_service_side_releases tests.integration.test_region_scene.RegionSceneTests.test_charge_cannot_cross_a_closed_service_shutter -v` | 4개 통과. 스폰/순찰/방전 지형 겹침·접지·초기화·장면 왕복·잠금/전하 차폐 |
| `python -m unittest tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_one_swing_hits_each_eligible_enemy_once tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_dust_charge_and_recoil_cannot_leave_its_lane tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_dust_returns_to_its_spawn_when_player_is_above_detection tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_dust_waits_for_actual_windup_range_at_lane_edge -v` | 4개 통과. 늘어난 배치에서도 검격1회·순찰/피격 경계·귀환·예고거리 유지 |
| `python scripts/build-field-encounters.py --check` | 정적 배치와 지형의 동기화·접지·도약 여유·출입구/조작점 220 여유·포탑 양쪽220 공간 통과 |

추가 직접 시뮬레이션: 일반 적 77개×좌우 대상2방향×600갱신(1/120초), 총154시나리오·92,400표본에서 지형 침투 0. 각 시나리오의 교전3초·탐지 밖 귀환2초를 확인했다. 높은 턱 착지 후 공중 귀환 결함은 신규 회귀로 재현한 뒤 중력·충돌 처리로 수정했다.

초기 테스트 모듈이 가져온 다른 TestCase까지 수집되어 기존 대시 FX 검사 1개가 추가 실행·실패했다. 테스트 클래스 import를 모듈 import로 바꿔 요청 범위의 3개만 선택했다. 실패한 `tests.integration.test_character_scene.CharacterSceneTests.test_movement_effects_start_at_release_and_stay_at_contact`는 변경 전 `D:/GitHub/circuit-warden`의 main에서도 단독 재현됐다(공중/지상 대시 clip identity 기대 차이). 이번 레벨 작업의 실패로 숨기거나 통과로 표시하지 않으며 별도 기존 문제로 남긴다.

## 실제 SDL 창·입력·직접 화면 관찰

- `python -m tests.smoke.encounter_smoke --output tmp/level-encounters/native-enemies --width 1280`: SDL windows의 표시된 창, 기존3종·신규2종과 후반/대기전원 적용 8시나리오·1,440갱신. 예고·공격·회복과 좌우 표시·탄환·도약을 관찰했다.
- `python scripts/survey-levels.py tmp/level-encounters/rooms-1280 --native`: 39실·구간의 213개 실제 SDL 화면을 생성했다. 39개 대표 화면을 직접 관찰해 지형·배우·적·빛을 비교했다. 나머지 모든 개별 시점의 직접 관찰을 주장하지 않는다.
- `python -m tests.smoke.camera_smoke --output-dir tmp/level-encounters/native-passages --case power-horizontal --case region-horizontal`: 1280×720·1024×720에서 실제 A/D 이벤트로 FAN INTAKE↔FAN BAFFLE, S01↔S02 왕복. 4시나리오·290프레임, 양방향 전환과 접지·착지면·배우 시야 유지. 내부 방 전환은 즉시 컷을 유지한다.

## 문서와 남은 확인

기준 문서: game-design·architecture·basic-enemy·art-direction·level-room-layouts·progress. level-audit·level-environments의 구판 화면은 최신 결과와 구별해 링크했다. README·엔진·캐릭터 이동 수치·게임 의존성은 변경하지 않았다.

자동 검사·스크립트 입력·화면 관찰은 사람의 플레이 평가를 대신하지 않는다. 전 구간의 연속 클리어, 체력 소모와 최종 난이도, 신규 적의 미술 선호는 사용자 직접 플레이로 확인해야 한다.
