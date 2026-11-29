# Verification: 통로·발판·지역 전투

검증 범위: 통로·발판·지역 전투와 최신 main 통합. 아래에 실제 확인한 결과와 미확인 범위를 구분한다.

## 요구사항과 구현

- FR-001: 열린 출구는 청백색, 잠긴 출구는 낮은 앰버색으로 개구부와 바닥을 밝힌다. 수평·수직 주 변환부 통로와 후반/대기전원 장면 출입구에 적용했다.
- FR-002: 기존 점프·충돌 크기를 유지하고 낮은 선반 밑공간을 고체턱으로 정리하거나 선반 위치·길이·오름길을 수정했다. 방 연결·보상·잠금 조건은 유지한다. 워든 높이83·점프 약166을 기준으로 내부 통행 높이160 미만의 틈을 정리하고, 오름길은 실제 입력·착지로 확인했다.
- FR-003: [주요 지역 16곳·방 표본 12실](../../docs/research/encounter-density.md)을 비교했다. 지역 명단의 무해 생물·위험물, 배치 기준점과 실제 동시 교전, 출입구 범위와 실제 보행 거리의 차이를 구분했다.
- FR-004: 새 원화 두 장을 제작하고 4포즈·16색·이진 알파·최근접 2배 규격으로 통합했다. 다이오드는 도약·중력·지형 충돌, 코일은 충전·수평탄·지형 차폐를 사용한다. 원화/게임 시트의 외형과 실제 게임 크기를 직접 관찰했다. 최종 시트에 잘림·팔레트 초과 경고가 없다.
- FR-005: 일반 적 77마리(주 변환부37·출력부18·냉각부18·대기전원부4)와 기존 보스1마리. 시작실·출력 단자실·선택 보상실은 비워 뒀다. 스폰은 [전투 배치](../../assets/levels/encounters.json)가 소유한다.
- FR-006: 방별 적 체력 저장과 장면 왕복 복구·메뉴 재시작 초기화를 연결했다. 죽은 적은 방 왕복으로 재생성되지 않으며 살아 있는 적은 원점에서 새 예고를 시작한다.

## 자동 검사

게임 Python은 워크트리 `.venv/Scripts/python.exe`다. 변경 동작만 골랐으며 전체 회귀는 실행하지 않았다.

| 실제 명령 (`python`은 위 게임 경로) | 결과 |
|---|---|
| `python -m unittest tests.unit.test_field_enemy_behaviors -v` | 12개 통과. 예고·도약·절벽/벽/천장·탄 차폐·시간 분할·검 피해·상단 반동·높은 턱 귀환 |
| `python -m unittest tests.integration.test_region_encounters.RegionEncounterTests -v` | 4개 통과. 실제 자산의 공격·방/장면 왕복·처치/부상 보존·지역/대기전원 메뉴 재시작 초기화 |
| `python -m unittest tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_spawns_clear_terrain_and_controls_and_reset tests.integration.test_region_scene.RegionSceneTests.test_walk_secondary_and_standby_round_trips tests.integration.test_region_scene.RegionSceneTests.test_all_shutters_stop_walking_and_only_the_service_side_releases tests.integration.test_region_scene.RegionSceneTests.test_charge_cannot_cross_a_closed_service_shutter -v` | 4개 통과. 스폰/순찰/방전 지형 겹침·접지·초기화·장면 왕복·잠금/전하 차폐 |
| `python -m unittest tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_one_swing_hits_each_eligible_enemy_once tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_dust_charge_and_recoil_cannot_leave_its_lane tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_dust_returns_to_its_spawn_when_player_is_above_detection tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_dust_waits_for_actual_windup_range_at_lane_edge -v` | 4개 통과. 늘어난 배치에서도 검격1회·순찰/피격 경계·귀환·예고거리 유지 |
| `python scripts/build-field-encounters.py --check` | 정적 배치와 지형의 동기화·접지·도약 여유·출입구/조작점 220 여유·포탑 양쪽220 공간 통과 |

추가 직접 시뮬레이션: 일반 적 77개×좌우 대상2방향×600갱신(1/120초), 총154시나리오·92,400표본에서 지형 침투 0. 각 시나리오의 교전3초·탐지 밖 귀환2초를 확인했다. 높은 턱 착지 후 공중 귀환 결함은 신규 회귀로 재현한 뒤 중력·충돌 처리로 수정했다.

초기 테스트 모듈이 가져온 다른 TestCase까지 수집되어 기존 대시 FX 검사 1개가 추가 실행·실패했다. 테스트 클래스 import를 모듈 import로 바꿔 요청 범위의 3개만 선택했다. 실패한 `tests.integration.test_character_scene.CharacterSceneTests.test_movement_effects_start_at_release_and_stay_at_contact`는 변경 전 `D:/GitHub/circuit-warden`의 main에서도 단독 재현됐다(공중/지상 대시 clip identity 기대 차이). 이번 레벨 작업의 실패로 숨기거나 통과로 표시하지 않으며 별도 기존 문제로 남긴다.

## 실제 SDL 창·입력·직접 화면 관찰

- `python -m tests.smoke.encounter_smoke --output tmp/level-encounters/native-enemies --width 1280`: SDL windows의 표시된 창, 기존3종·신규2종과 후반/대기전원 적용 8시나리오·1,440갱신. 예고·공격·회복과 좌우 표시·탄환·도약을 관찰했다.
- `python scripts/survey-levels.py tmp/level-encounters/rooms-1280 --native`: 39실·구간의 213개 실제 SDL 화면을 생성했다. 39개 대표 화면을 직접 관찰해 지형·배우·적·빛을 비교했다. 나머지 모든 개별 시점의 직접 관찰을 주장하지 않는다.
- `python -m tests.smoke.camera_smoke --output-dir tmp/level-encounters/native-passages --case power-horizontal --case region-horizontal`: 1280×720·1024×720에서 실제 A/D 이벤트로 FAN INTAKE↔FAN BAFFLE, S01↔S02 왕복. 4시나리오·290프레임, 양방향 전환과 접지·착지면·배우 시야 유지. 내부 방 전환은 즉시 컷을 유지한다.


## 최신 main 통합 후 확인

`origin/main`의 `33f30a1`에 포함된 전하 R 생성·Esc 메뉴, 흡기구 고정 카메라, 둥근 지형 경계와 병합했다. 지역 충돌은 둥근 실제 지형을 사용하면서 적 차폐를 유지한다. 대기전원 체력 캐시 초기화는 기존 R 처리에서 메뉴 재시작으로 옮겼다.

- `python -m unittest tests.integration.test_region_encounters.RegionEncounterTests tests.integration.test_camera_zones.CameraZoneTests.test_falling_through_power_shaft_uses_gravity_and_stays_in_view tests.integration.test_camera_zones.CameraZoneTests.test_intake_exit_approach_does_not_extend_the_camera_boundary -v`: 6개 통과. 메뉴 재시작 후 지역·대기전원 적 체력 복구와 두 카메라 수정의 공존을 확인했다.
- `python -m unittest tests.integration.test_pause_menu.PauseMenuTests.test_region_restart_after_death_and_mouse_return_to_title tests.integration.test_pause_menu.PauseMenuTests.test_pause_freezes_combat_and_discards_held_and_queued_input tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_spawns_clear_terrain_and_controls_and_reset -v`: 3개 통과(지역 검사3개와 함께 실행). 새 배치의 일시정지·재시작·스폰 안전성 확인.
- `python -m tests.smoke.encounter_smoke --output tmp/level-encounters/native-merged --case power:diode_hopper --case power:coil_sentry --case storage:coil_sentry --case cooling:diode_hopper`: 표시된 SDL 창의 4시나리오·720갱신. 새 지형에서 신규 적의 네 단계·발사·도약을 확인하고 [대표 화면](../../docs/figures/level-encounters/merged-enemies.jpg)을 직접 관찰했다.
- 최종 발판 보정 뒤 방열핀 방(rift) 중간 카메라의 하단이 상부 포탑 착지면을 자르는 문제를 발견했다. 해당 카메라 높이를780→940으로 늘리고1280·1024 두 창에서 발밑·착지면·적 표시를 다시 관찰했다. 기존 수직 낙하 검사도 통과했다.

- `python -m tests.smoke.camera_smoke --output-dir tmp/level-encounters/passages-merged --case power-horizontal --case region-horizontal`: 병합 후1280·1024 두 창에서 4왕복 시나리오·453프레임 통과. [통로 화면](../../docs/figures/level-encounters/merged-passages.jpg) · [접지·카메라 결과](../../docs/figures/level-encounters/merged-passage-summary.json).

- `python -X utf8 scripts/build-field-encounters.py --check`: 렌더링 자원만 대체하고 실제 PowerSupplyMap·RegionMap·TrainingMap의 둥근 충돌 지형을 읽도록 검사 경로를 보완했다. 줄어든 지지면과 인접 간격에 맞춰 S03 두 개·S08 한 개·C06 두 개·대기전원 한 개의 위치를 조정한 최종78개 배치가 통과했다.
- `python -X utf8 tmp/level-encounters/check-motion.py`: 임시 직접 시뮬레이션을 최종 실제 지형으로 재실행해 일반 적77개·154시나리오·92,400표본에서 침투·잘못된 바닥·방 이탈 실패0을 확인했다. 표본은 전투3초·귀환2초로 구성된다.
- 신규 행동 단위12개를 병합 후 다시 실행해 통과했다. 대기전원 초기화 검사의 경로를 integration으로 잘못 지정한 호출은 수집 오류1개였으며, 올바른 `python -m unittest tests.unit.test_basic_enemy.EnemyChargeTests.test_player_protection_expires_and_dead_player_can_reset tests.integration.test_region_encounters.RegionEncounterTests.test_new_enemies_load_and_attack_in_actual_region_geometry -v`는2개 통과했다.

### 변경 발판의 SDL 입력 검사

`python -u -B -`에서 다음 코드를 두 옵션 각각 실행했다. SDL 이벤트·Character 물리·카메라 갱신은 실행하고 렌더만 생략했으므로 직접 화면 관찰과 구분한다.

```python
import sys
from unittest.mock import patch
from tests.smoke.power_supply_smoke import PowerSupplySmoke, main
sys.argv = ['power_supply_smoke', '--layout-only']  # 두 번째 실행: --intake-only
with patch.object(PowerSupplySmoke, 'draw', lambda self: None):
    main()
```

`--layout-only`의 변경 발판13구간·고체턱 이동2구간과 `--intake-only`의 양방향 착지·왕복·전하 배치가 통과했다. 전체 progression·보스 전투 smoke는 이번 검사에 포함하지 않았다.

병합된 둥근 경계에 대해서도 다음 검사를 확인했다.

- `python -B -m unittest tests.unit.test_character.CharacterTests.test_round_shoulders_allow_grounded_inward_approach_and_outward_departure tests.unit.test_character.CharacterTests.test_ordinary_low_step_is_not_promoted_to_rounded_shoulder tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_room_outlines_doors_and_charge_clearance`: 3개 통과.
- 실제 `RegionMap.load`의 `physical_terrain`·`contours`를 사용한 Character 시뮬레이션으로 변경 후반9실(S02/S05/S06/S08/C01/C03/C05/C06/C08)의 모든 출구 상호 도달을 확인했다.
- 기존 지형 smoke의 S08 시작 높이3곳을374→395로 갱신했다. S08 세 시나리오의 창 없는 SDL(dummy) 소프트웨어 렌더440프레임·75PNG에서 침투·착지·시야 판정이 통과했다. 이75장의 개별 직접 관찰은 하지 않았다.

[통로·발판 종합 화면](../../docs/figures/level-encounters/overview.jpg)과 [39실 대표 화면](../../docs/figures/level-encounters/power-0.jpg)은 둥근 경계 병합 전 기록이다. 병합 이후 새 적·지형 조합은 위 최신 대표 화면으로 구분한다.

S08 선택 실행은 `python -u -B -`에서 `ContourPlay`를 상속하고 `draw`를 세 `replay` 호출로 제한했다. 환경은 `SDL_VIDEODRIVER=dummy`, `SDL_AUDIODRIVER=dummy`, `SDL_RENDER_DRIVER=software`다. `Engine(1280,720).run(...)`으로 아래 각 시나리오를 실행했다. 모든 시작은 `RegionScene('storage'), (835,395), room='S08'`이며 D keydown/up을 사용한다.

| 시나리오 | D 누름/뗌 프레임 | 총 프레임 | 예상 착지 높이 | 실제 마지막 좌표 |
|---|---|---|---|---|
| storage-edge-and-step-stop | 0/55,95/140 |155|199|(1086,199)|
| storage-continuous-rounded-shoulder |0/100|115|329|(1235,329)|
| storage-continuous-beyond-shoulder |0/145|170|199|(1415,199)|

## 문서와 남은 확인

추가한 로컬 문서 링크에서 누락 경로0을 확인했고 `git diff --check`를 통과했다. 기존 과거 아트 링크는 이 워크트리에 없는 로컬 보관본을 포함하므로 이번 링크 검사에서 새 링크와 구분했다.

기준 문서: game-design·architecture·basic-enemy·art-direction·level-room-layouts·progress. level-audit·level-environments의 구판 화면은 최신 결과와 구별해 링크했다. README·엔진·캐릭터 이동 수치·게임 의존성은 변경하지 않았다.

자동 검사·스크립트 입력·화면 관찰은 사람의 플레이 평가를 대신하지 않는다. 전 구간의 연속 클리어, 체력 소모와 최종 난이도, 신규 적의 미술 선호는 사용자 직접 플레이로 확인해야 한다.
