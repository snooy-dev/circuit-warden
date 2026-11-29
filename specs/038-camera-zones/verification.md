# Verification: 전 구역 출구 카메라 경계

2026-11-30. FAN INTAKE를 포함한 모든 출구의 접근 화면을 직접 확인하고 경계를 조정했다. 이전 단계의 기록은 `3743b43`과 그 이전 커밋에 보존한다.

## 발견과 수정

주 변환부 25통로·50방향을 조사하니 FAN INTAKE→FAN BAFFLE을 제외한 **49방향·19실**에서 출구 320 단위 접근 조건에 따라 경계가 달라졌다. 이는 프레임 경계 수치이며 49방향 모두 같은 크기로 실제 화면이 움직였다는 뜻은 아니다. 두 해상도의 321→319 단위 목표 연속성 회귀는 수정 전 100표본 중 96개에서 실패했다.

- 카메라 영역의 벽과 개구 범위가 맞닿은 문만 고정 출력 경계에 연결한다. 영역 선택용 범위는 별도로 유지한다. 먼 출구가 다른 층의 영역을 늘리지 않는다.
- FAN INTAKE도 같은 공통 계산으로 기존 고정 경계를 유지한다. 별도 예외 데이터는 제거했다.
- FAN BAFFLE 중간 영역이 하층 문과 잘못 겹치던 구간을 줄여 아래 통로 영역이 선택되게 했다.
- 서비스 출구 43방향은 거리 조건형 결함은 없었다. 같은 벽의 여러 층 출구는 마지막 접지 높이에 가까운 전환선을 유지해 점프 중 경계가 풀리지 않게 했다.
- 화면 검토에서 낮은 영역의 중앙 정렬 때문에 수직 전환선이 화면 안쪽에 남고 검은 하부가 과하게 보이는 것을 확인했다. 수직 상·하행은 전환선 바깥에 **64 단위 고정 여백**을 두고, 낮은 영역의 한쪽 수직 출구를 화면 끝에 정렬한다. 상행 직전의 머리와 하행 직전의 발을 보존한다.
- earth→kiln의 전환 데이터는 실제 공극 끝 −764에 맞춰 1 단위 정정했다. 기존에도 공극 소속 판정은 −764를 넘어야 바뀌므로 실제 물리 전환 시점은 유지한다.

## 자동 검사

현재 작업트리에서 게임 환경 `D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest <아래 선택 목록> -q` 실행: **12개, 6.913초, OK**.

```text
tests.unit.test_room_camera.RoomCameraTests.test_zone_binds_only_the_openings_on_its_own_wall
tests.unit.test_room_camera.RoomCameraTests.test_stacked_service_exits_keep_the_landing_floor_during_jump
tests.integration.test_camera_zones.CameraZoneTests.test_every_power_passage_has_a_continuous_approach_target
tests.integration.test_camera_zones.CameraZoneTests.test_intake_exit_approach_does_not_extend_the_camera_boundary
tests.integration.test_camera_zones.CameraZoneTests.test_jump_across_a_footprint_height_keeps_the_horizontal_camera
tests.integration.test_camera_zones.CameraZoneTests.test_running_jump_does_not_change_the_doorway_target_abruptly
tests.integration.test_camera_zones.CameraZoneTests.test_narrower_viewport_keeps_player_visible_at_power_passage
tests.integration.test_camera_zones.CameraZoneTests.test_continuous_horizontal_passage_round_trip_has_no_world_coordinate_jump
tests.integration.test_camera_zones.CameraZoneTests.test_falling_through_power_shaft_uses_gravity_and_stays_in_view
tests.integration.test_region_scene.RegionSceneTests.test_power_exits_cut_to_only_the_destination_without_moving_player
tests.integration.test_region_scene.RegionSceneTests.test_room_crossing_preserves_feet_height_within_destination_walls
tests.integration.test_region_scene.RegionSceneTests.test_scene_crossing_clamps_arrival_to_destination_walls
```

수정 후 목표 연속성 100표본 모두 통과. 50방향의 즉시 컷·캐릭터 위치·가시성과 16개 수직 방향·두 크기의 고정 여백 및 머리·발 시야를 확인했다. 최신 지형에서 통과 가능한 위치에 맞춰 rift→archive의 발 높이와 earth↔kiln의 샤프트 가로 표본도 보정했다.

## 실제 SDL 화면 직접 확인

```powershell
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m tests.smoke.exit_views_smoke --output-dir tmp/camera-zones/all-exits-final
# 수직 여백 조정 뒤 변경된 power만 재촬영
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m tests.smoke.exit_views_smoke --output-dir tmp/camera-zones/all-exits-final --group power
```

표시된 SDL windows 창, 1280×720·1024×720. **93방향 × 450·319·1 단위 지정 위치 × 두 크기 = 558화면**을 촬영하고 38개 비교 시트 전부 직접 관찰했다. 수직 여백 변경 뒤 주 변환부·서비스 52방향은 재촬영·재관찰했다. 93방향은 주 변환부 내부 50, 출력·냉각부 40, 주 변환부 서비스 2, 대기전원 서비스 1이다.

[전체 화면 모음](../../docs/figures/exit-boundaries/index.html) · [위치·영역·배치 가능성](../../docs/figures/exit-boundaries/views.json)

검사 화면은 출구가 열린 상태에서 위치를 지정하고 실제 게임 렌더러로 그렸다. 출구 직전 186표본은 모두 실제 충돌상 배치 가능하다. 먼 450·319 표본 중 지형과 겹치는 곳은 `placeable=false`로 남기며 전체 보행 가능 근거로 사용하지 않는다. 두 크기에서 FAN INTAKE 경계 보존, 같은 영역의 접근 경계 확장 제거, crown→core의 과한 하부 여백 감소, spindle→archive·earth→kiln·kiln→balcony의 상행 머리·발 보존을 확인했다.

spindle→archive와 kiln→balcony의 319→1 표본에서는 카메라가 23 단위 이동한다. 같은 영역에서 고정 상단까지 남은 거리만 정상 추적한 것이며 경계 자체는 변하지 않는다. 꺾인 방의 서로 다른 영역 선택과 접근에 따른 제한 경계 확장을 구분했다. 수평 출구 직전의 반신 컷은 기존 방식이다.

## 실제 입력·이동

```powershell
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m tests.smoke.camera_smoke --output-dir tmp/camera-zones/all-exits-motion --case gauge-horizontal --case power-horizontal --case power-vertical --case region-horizontal --case rift-door-jump --case intake-jump
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m tests.smoke.camera_smoke --output-dir tmp/camera-zones/gauge-final --case gauge-horizontal
# 수직 여백 조정 뒤 상향·하향을 최종 검증
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m tests.smoke.camera_smoke --output-dir tmp/camera-zones/vertical-final --case power-vertical --case power-up
```

유효한 최종 결과는 이전 하강·gauge 왕복 각 두 건을 새 결과로 대체해 **14시나리오·1,118프레임**이다. [측정 요약](../../docs/figures/exit-boundaries/motion-summary.json) · [이동 1280](../../docs/figures/exit-boundaries/motion-1280x720.jpg) · [이동 1024](../../docs/figures/exit-boundaries/motion-1024x720.jpg).

- EMI FILTER↔TRANSFORMER WINDOW, FAN INTAKE↔FAN BAFFLE: 450 단위 전부터 실제 A/D 접근, 방 안 카메라 이동 0, 즉시 컷·왕복·접지.
- FAN BAFFLE→INPUT CAPACITOR: 샤프트에서 하강 속도를 초기화한 뒤 실제 중력 낙하·전환·착지.
- CHASSIS EARTH→SWITCHING HEATSINK: 실제 받침(3370, −820)에서 Space 점프로 상행 전환. 전체 등반이나 이후 착지까지의 검사는 아니다.
- S01↔S02: 별도 좌표 방 왕복·접지·발 높이 보존.
- FAN INTAKE·FAN BAFFLE 출입구 점프: 수평 카메라 변화 0, 같은 바닥 착지.

gauge native 실행 중 두 차례 도착 직전 입력 이동이 멈춰 timeout으로 실패했다. 당시 화면 촬영 창이 동시에 실행돼 포커스 변화 가능성이 있었으나 원인을 단정하지 않았다. 수치 물리 검사는 정상 통과했고 자동 보행이 A/D 누름 이벤트를 매 프레임 유지하도록 검사 도구를 보완한 뒤 최종 실제 SDL 왕복을 완료했다. 게임 입력 코드는 변경하지 않았다. 이후 수직 최종 검사는 다른 창 검사 종료 뒤 순차 실행했다. 실패한 중간 표본은 최종 통과 수에 포함하지 않았다.

## 범위와 문서·Git

전체 시작점부터의 탐험·전투·사용자 직접 조작감·전체 회귀는 실행하지 않았다. 지정 위치 화면, 자동 계산, 실제 SDL 이동 결과를 구분한다. 전투 피격을 제거한 gauge 이동 검사는 전투 검증으로 해석하지 않는다.

architecture·level-environments·progress와 038 spec·plan·tasks를 현재 규칙으로 맞췄다. README·아트·게임 환경 의존성은 변경하지 않았다. 최신 main `8b7a4de`를 충돌 없이 fast-forward해 지형·전투·입력 변경을 통합한 상태에서 검사했다. `git diff --check`와 새 문서 링크를 확인하고 관련 코드·검사·화면 근거만 로컬 커밋한다.
