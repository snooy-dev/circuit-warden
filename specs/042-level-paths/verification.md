# Verification: 경로와 낭떠러지

**Date**: 2026-11-30
**Status**: 경로·낙하 증분 검증 완료, 새 트랩은 수정 의견·재검토 대기

## 구현 범위

- FR-001/002/005: 전원부 core·ring·kiln·balcony·needle·pocket의 긴 상판·낮은 귀환 단차를 조정했다. 출력·냉각부 S05/S06/C01/C02/C06의 교전층과 계단을 정리했다. 연결·잠금·능력 규칙은 보존했다.
- FR-003/004: S04에80·120, C04에160·120 폭의 실제 갭을 만들었다. 마지막으로 몸 전체를 안전면에 놓은 쪽으로 피해1 후 복귀하고 입력·전하 예약·대시·카메라를 정리한다. 적 체력·진행 상태는 유지한다.
- FR-006: 지역 트랩6종 시안을 제시했으나 사용자가 수정 후 재검토를 요청했다. 구체 수정 의견과 채택이 남아 있으며 신규 트랩 자산·런타임은 추가하지 않았다.

## 선택한 자동 검사

게임 Python은 `.venv/Scripts/python.exe`다. 변경 동작과 직접 영향 범위만 선택했으며 전체 회귀는 실행하지 않았다.

### 낙하 상태

아래는 선택한 메서드와 실제 실행 결과다.

| 메서드 (`tests.integration.test_level_pits.LevelPitTests.` 뒤) | 결과·보장 범위 |
|---|---|
| `test_every_gap_falls_and_recovers_to_approach_side_without_reset` | 통과.4갭×양쪽의 피해·안전 복귀·적 체력·진행 유지 |
| `test_invulnerable_fall_cancels_actions_and_queued_charge_before_sweeps` | 통과.전투 무적 중 추락도 피해1, 공격·대시·예약 이동과 복귀 sweep 취소 |
| `test_lethal_fall_stays_dead_then_restart_and_room_change_forget_approach` | 통과.체력0 사망 유지·재시작·방 전환의 출발측 기억 초기화 |
| `test_charge_escape_rearms_fall_from_new_safe_side` | 통과.전하로 탈출한 뒤 새 안전면에서 다음 낙하 재판정 |
| `test_airborne_return_does_not_replace_last_safe_approach_side` | 통과.공중 반대편 접근·부분 걸침으로 안전측을 덮어쓰지 않음 |

안전측을 공중에서 바꾸던 결함을 수정한 뒤 관련4개를 다시 실행했다(1.296초). 무적·예약 이동 검사는 관련 동작이 바뀌지 않아 이전 통과 결과를 재사용했다.

```powershell
.\.venv\Scripts\python.exe -m unittest tests.integration.test_level_pits.LevelPitTests.test_airborne_return_does_not_replace_last_safe_approach_side tests.integration.test_level_pits.LevelPitTests.test_every_gap_falls_and_recovers_to_approach_side_without_reset tests.integration.test_level_pits.LevelPitTests.test_lethal_fall_stays_dead_then_restart_and_room_change_forget_approach tests.integration.test_level_pits.LevelPitTests.test_charge_escape_rearms_fall_from_new_safe_side
.\.venv\Scripts\python.exe -m unittest tests.integration.test_level_pits.LevelPitTests.test_invulnerable_fall_cancels_actions_and_queued_charge_before_sweeps tests.integration.test_level_pits.LevelPitTests.test_every_gap_falls_and_recovers_to_approach_side_without_reset tests.integration.test_level_pits.LevelPitTests.test_lethal_fall_stays_dead_then_restart_and_room_change_forget_approach
```

두 번째 명령은 안전측 조건 수정 전3개 검사로0.991초에 통과했고, 첫 번째 명령은 수정 후4개 검사다.

직접 영향을 받는 기존 검사3개도 통과했다(1.063초). 안전측 기록 조건 수정 뒤에는 이 검사 대신 위 신규 검사로 해당 위험을 확인했다.

```powershell
.\.venv\Scripts\python.exe -m unittest tests.integration.test_pause_menu.PauseMenuTests.test_region_restart_after_death_and_mouse_return_to_title tests.integration.test_pause_menu.PauseMenuTests.test_opening_pauses_resumes_and_can_be_restarted tests.integration.test_region_encounters.RegionEncounterTests.test_dead_and_wounded_enemies_survive_room_round_trip_and_reset
```

### 경로와 배치

변경한 후반7방에만 기존 출구 왕복 검사를 적용해 통과했다(0.390초). 아래는 실제 실행한 입력이다.

```powershell
@'
import unittest
from tests.unit import test_region_traversal as t
from game.region_rooms import REGIONS
changed = {'S04','S05','S06','C01','C02','C04','C06'}
t.REGIONS = {region: {key: room for key, room in rooms.items() if key in changed}
             for region, rooms in REGIONS.items()}
result = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromModule(t))
raise SystemExit(not result.wasSuccessful())
'@ | .\.venv\Scripts\python.exe -B -
```

전원부는 로컬 `art/level-design/power-route-check.py`로 실제 Character·충돌면의 기본 점프 그래프를 탐색했다. core의 층간·상층 진입, ring 양쪽, kiln·balcony 상승로, needle↔pocket 귀환을 확인했다. 능력 전용 피드백 기판과 PFC 하부 경로를 기본 점프 통과로 주장하지 않는다. 대표 입력은 추적하는 `tests/smoke/power_paths_smoke.py`에 보존한다.

초기 후반8방14적의 몸체·바닥 지지 검사는 통과했으나 출구 거리·첫 탄환 경로는 검사하지 않았다. 생성기의 배치 유효성 검사에서 추가 결함을 찾아 후반 적5마리의 출구 안전거리를 확보하고 core 코일을 넓은 하부 전투면으로 옮겼다. 확정 위치는 생성 원본에도 반영했다. 다음 명령이 통과해 JSON 재생성 일치·몸통·순찰·접지·도약·안전거리·첫 탄 경로를 확인했다. 일반 적71마리·보스1마리다.

```powershell
.\.venv\Scripts\python.exe -B scripts/build-field-encounters.py --check
.\.venv\Scripts\python.exe scripts/bake-power-supply-art/build_fracture.py --geometry-only
```

두 번째 명령 전후 `map.json` SHA-256이 동일했다. 미술 자산은 다시 생성하지 않았다. 전원부의 기존 표적 검사3개도 통과했다.

```powershell
.\.venv\Scripts\python.exe -m unittest tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_spawns_clear_terrain_and_controls_and_reset tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_room_outlines_doors_and_charge_clearance tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_passage_ownership_waits_for_the_visible_exit_edge
```

마지막 core 적 이동 후에는 직접 영향을 받는 첫 메서드만 다시 실행해 통과했다. 나머지 두 결과는 재사용했다.

## 실제 표시 창·입력

```powershell
.\.venv\Scripts\python.exe -B tests/smoke/level_paths_smoke.py --output art/level-design/native-pits/1280 --width 1280 --rooms
.\.venv\Scripts\python.exe -B tests/smoke/level_paths_smoke.py --output art/level-design/native-pits/1024 --width 1024 --rooms
```

Windows SDL의 표시된 창과 `SDL_PushEvent` 키 입력을 사용했다.1280×720·1024×720에서4갭×양방향×점프/낙하=32개 통과,1,392프레임을 기록했다. 점프 중 지형 비중첩·체력 유지, 출발 때 다음 착지면 표시, 착지 뒤 몸 전체 지지까지의 보행을 확인했다. 낙하는 실제 보행으로 갭에 들어가 입력을 해제한 뒤 피해1·정확한 출발측 복귀를 확인했다.160폭 갭도 양방향47~50프레임에 완전 지지면에 도달했다.

S05/S06/C01/C02/C06의 두 창 크기 화면10장을 포함해106PNG를 로컬 `art/level-design/native-pits/`에 보존했다. S06/C06 전하의 배치·순간이동·활성은2크기×4목적지=8회 통과했다. S06 전하는 상판 변경 후 코일 몸체와 도착점이 겹쳐580으로 올린 뒤 재확인했다.

자동 입력 결과와 별도로 대표 실제 화면을 열어 낭떠러지 경계·착지면과 S06/C01의 열린 전투층을 관찰했다. 모든 캡처의 미술 검수나 사용자의 직접 조작 평가는 아니다.

적 안전거리 조정 후에는 피트32개를 반복하지 않고 다음 명령으로 교전5방×2크기10화면·전하 목적지를 재확인했다. 모두 통과했다.

```powershell
.\.venv\Scripts\python.exe -B tests/smoke/level_paths_smoke.py --output art/level-design/native-pits/final-rooms-1280 --width 1280 --rooms-only
.\.venv\Scripts\python.exe -B tests/smoke/level_paths_smoke.py --output art/level-design/native-pits/final-rooms-1024 --width 1024 --rooms-only
```

전원부는1280×720·960×720에서 대표16개씩 총32개 이동을 통과했다. 각 크기에서 실제 Windows SDL 입력·이동772프레임의 지형 비중첩·출발과 착지 시 몸 전체의 카메라 표시를 확인했다. 독립 사례 위치 이동 뒤 이전 카메라 보간이 남던 검사 설정을 바로잡아 재실행했다. 적은 core 코일을 제외하고 제거한 이동 검사이며 연속 전투 완주 검사가 아니다. 새 코일은 별도 실제 화면으로 확인했다.

```powershell
.\.venv\Scripts\python.exe tests/smoke/power_paths_smoke.py --width 1280 --height 720
.\.venv\Scripts\python.exe tests/smoke/power_paths_smoke.py --width 960 --height 720
```

대표 근거: [상층 계단](../../docs/figures/level-paths/core-stairs.png) · [출력 교전층](../../docs/figures/level-paths/output-combat.png) · [냉각 교전층](../../docs/figures/level-paths/cooling-combat.png) · [넓은 갭](../../docs/figures/level-paths/wide-gap.png) · [선택 검사 결과](../../docs/figures/level-paths/results.json). 전체 캡처·프레임 표본은 로컬 art/에 보존한다.

## 정합성·문서 영향

`docs/research/level-path-design.md`에 제작진 인터뷰·공식 이미지 관찰과 본 게임의 해석을 구분했다. `game-design`은 길의 역할, `level-room-layouts`는 배치·낙하 규칙, `architecture`는 복귀 수명, `basic-enemy`는 현재 개체 수, `art-direction`·`progress`는 미채택 트랩 상태를 반영한다. 루트 README와 원작 자산은 변경하지 않는다.

`git diff --check`와 신규·변경 Markdown의 추가 로컬 링크25개 검사가 통과했다. 필수 요구6개·성공 기준4개·수용 시나리오6개·계획 결정5개·헌법5원칙을 대조해 이 경로 증분의 추가 구현 누락은 없었다. 트랩 재검토 대기는 별도로 유지한다. `art/`의 시안·원본 기록·전체 캡처는 추적하지 않고 대표 검증 화면4장과 축약 결과만 docs에 보존한다.

## 남은 사항

트랩 수정 방향·재검토와 사용자 직접 재미·난이도 평가는 남아 있다. 자동 검사로 원작과의 프레임별 동일성이나 전체39실의 새 플레이 평가를 주장하지 않는다. 트랩 구현까지 포함한 전체 요청을 완료로 표시하지 않는다.

## 첨부 화면의 지형 경계 수정

이 증분은 재질 띠 제거까지의 과거 검증이다. 후속 사용자 검토에서 지형과 배경의 구조·재질 불일치를 해결하지 못했다고 확인했으므로 미술 수정 완료의 근거로 사용하지 않는다.

사용자 첨부4장의 벽·천장 명암 띠, 단차 세로띠와 고정 바닥 캡 이음을 수정했다. 공통 금속 몸체 위에 별도 단면을 덧그리던 패스를 제거하고 조명 격자를 공유한다. 고정 지형 캡의 아래45%는 공통 몸체로 연결하며, 상면·먼지·공중 발판 하단은 유지한다. 충돌·방 연결·이동면 좌표는 변경하지 않았다.

실제 Engine SDL 창의5시점(core 상층·가운데 팔, crown, S06, C04) 렌더에서 지형10,807표본의 배경 비침0을 확인했다. 같은 시점의 전후4쌍과 가운데 팔 최종 화면을 직접 열어 표시된 재질 띠·이음의 제거를 확인했다. [전후 비교](../../docs/figures/level-edge-fix/index.html). 논리 지형 자체의 작은 직각 단차는 유지한다.

```powershell
.\.venv\Scripts\python.exe art/level-design/edge-fix-capture.py after
.\.venv\Scripts\python.exe -m tests.smoke.platform_surface_smoke
.\.venv\Scripts\python.exe -m unittest tests.unit.test_environment_silhouette
git diff --check
```

플랫폼 SDL 검사의 금속60표본·먼지12범위, 암부·공유 조명 정점 검사7개와 공백 검사를 통과했다. 첫 명령의 캡처 도구는 로컬 제작 공간에 보존했다. 변경이 없는 충돌·이동·낙하 검사는 이전 결과를 재사용했고 전체 회귀는 실행하지 않았다. 주요 기믹은 별도 로컬 검토 자료 `art/level-design/trap-review.html`로 정리했으며 게임 적용은 보류했다. 현재 렌더 규칙은 docs/level-environments.md에 반영했다.

## 최신 전투·비네팅과 경로 증분 병합

2026-11-30 origin/main의 비네팅·마우스 검격·다중 임시 전하·전 종 크기 조정을 통합했다. 현재 경로의 일반71·보스1과 S04/C04 빈방을 유지하며 새 몸체에 맞춰 needle 팬11단위, C06 팬3단위를 이동하고 C02 다이오드 순찰폭을160에서140으로 조정했다. 지형·이동 규칙은 유지했다.

`scripts/build-field-encounters.py` 재생성, `--check`, `--validate-existing`가 통과했다. 실제 SDL 자산을 사용하는 `tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_spawns_clear_terrain_and_controls_and_reset` 1개와 `tests.integration.test_level_pits tests.integration.test_mouse_combat` 8개를 통과했다. 배치72개체의 몸통·순찰·접지·도약 여유·출입구 안전거리·탄 공간을 검사했다. 전체 회귀와 사용자 직접 플레이는 실행하지 않았다. 미술 통합 수정은 이 병합 뒤 별도 증분으로 검증한다.

## 지형 구조·재질 통합

**FR-007·SC-004:** 승인된 출력부 시안과 실제 화면을 대조해 공통 몸체를 기존 `wall.png`의 오목 패널로 바꾸고 원화의 픽셀 밀도를 되살렸다. 빈 공간 합집합 외곽의 프레임과 방 좌표의 가로보·세로 지지대를 연결한다. 볼트는 부재 안에 놓으며 얇은 림의 국소 접합 그림자는 판금 내부로 절삭한다. 기존의 연속 암부·착지립·먼지를 유지한다. 충돌 모양·방 연결·길 배치와 공중 발판은 변경하지 않았다. 실제 직각 이동 경계를 없앴다는 뜻이 아니라 해당 경계를 판금 구조로 설명하는 수정이다.

### 실제 화면 관찰

동일 비네팅과 카메라 위치에서 core 상층·가운데, crown, S06 위쪽·지면, C04의 전후6쌍을 캡처해 직접 열었다. 골조·오목 패널·체결의 연결, 통로·갭 가독성, 화면 밖으로 뻗는 접합 그림자가 없는지 승인 시안과 비교했다. 독립 시각 검토도 같은6장을 확인했다. crown 천장 하단의 일부 체결은 구조 경계에서 잘리지만 통행을 가리거나 별도 부착물로 뜨지는 않았다. [실제 비교 화면](../../docs/figures/level-material-integration/index.html). 적을 제거한 미술 관찰이며 전투 완주나 사용자 미술 승인이 아니다.

```powershell
.\.venv\Scripts\python.exe art/level-design/edge-fix-capture.py material-final
.\.venv\Scripts\python.exe -m unittest tests.unit.test_environment_caseframe tests.unit.test_environment_silhouette
.\.venv\Scripts\python.exe art/level-design/material-validation.py --output-dir art/level-design/material-final-validation-opaque
git diff --check
```

### 검사 결과와 한계

- 단위10개 통과: 공유 조각 내부의 중복 프레임, 구조재·접합 그림자의 통로 침범, 기존 조명·암부 메시의 경계와 재사용을 검사했다.
- 실제 SDL1280×720의 지정5시점에서 카메라 이동 전후 지형16,286표본의 배경 비침0, 동일 월드 좌표7,875표본의 픽셀 변화0, 보이는 출구27표본의 완전 가림0을 확인했다. core 가운데·S06의 출구는 시야 밖이어서 해당 시점 출구 표본은0이다. [표본 결과](../../docs/figures/level-material-integration/results.json).
- 첫 불투명도 검사에서 새 원화의 내부 알파252~254 때문에 실제 배경색이 비쳤다. 열린 공간을 정확히 제외한 불투명 받침을 추가한 뒤 같은 범위만 재검사해 통과했다. 재질을 지우거나 배경을 더 어둡게 하는 것으로 해결하지 않았다.
- 캐시 준비 뒤 시점별 `scene.draw()` 3회 평균 CPU 제출 시간은 약0.8~2.2ms 증가했다. SDL present·vsync·입력을 포함한 전체 FPS 측정은 아니다.
- 변경하지 않은 충돌·이동·낙하 동작은 앞선 경로 검사와 병합 시 낙하·마우스8검사 근거를 재사용했다. 전체39실 재관찰·전체 회귀·사용자 직접 품질 평가는 실행하지 않았다.

아트 기준과 level-environments는 구조·재질 연결과 내부 접합 그림자를, progress와 spec·plan·tasks는 구현·검증 및 기믹 미채택 상태를 반영한다. 주요 기믹6종의 별도 검토 자료는 유지하며 런타임 적용을 보류한다. README·원화 자산·게임 규칙은 이번 미술 증분에서 변경하지 않았다.

변경 문서와 비교 페이지의 로컬 링크34개, 비교 PNG12개와 결과JSON의 존재·공백을 확인했다. FR-007·SC-004와 T018~T020의 구현·화면 관찰·검사·문서 대응을 대조했다.

## PR 병합 전 최신 main 동기화

카메라 샤프트 보정과 고정 권선 이동 제거를 통합했다. 충돌은 progress의 병행 진행 항목을 모두 보존해 해결했다. 새 카메라 검사 중 core·needle의 접지 좌표가 경로 변경 전 값이어서 2개 메서드의 4개 하위 사례가 실패했다. 실제 지형 상면에 맞춰 core -154/-386, needle180으로 검사 좌표만 갱신하고 두 메서드를 재실행해 통과했다. 함께 실행한 낙하·카메라·전원부 흐름·카메라 단위 총31개 중 나머지29개는 최초 실행에서 통과했다. 게임 카메라 코드는 main 그대로 유지했다.

실행: `.venv/Scripts/python.exe -m unittest tests.integration.test_level_pits tests.integration.test_camera_zones tests.integration.test_power_supply_flow tests.unit.test_room_camera`; 재검사: `tests.integration.test_camera_zones.CameraZoneTests.test_jump_across_a_footprint_height_keeps_the_horizontal_camera`와 `test_internal_shaft_platforms_follow_the_actor_through_zone_seams`.

권선 이동 제거에 따른 생성기 배치 차이를 재생성하여 breaker 금속먼지1개의 위치·순찰 범위만 조정했다. 일반71·보스1을 유지하며 `scripts/build-field-encounters.py --check`와 `--validate-existing`를 통과했다. 기존 비교 화면은 카메라 후속 통합 전의 미술 증분 근거이며 최신 카메라 동작은 이번 표적 검사로 구분한다.
