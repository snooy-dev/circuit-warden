# Verification: 영역 기반 카메라

2026-11-29. FR-001~005 구현·선택 검사·실제 SDL 관찰 완료. 사용자 직접 플레이 평가와 전체 경로 탐험은 별도다.

## 구현과 문서 대응

- 9개 꺾인 방의 겹치는 카메라 영역을 별도 `camera-zones.json`으로 정의했다. 나머지 방은 기존 카메라 방 사각형을 사용한다. 생성되는 map.json·충돌·이동 수치는 변경하지 않았다.
- 단면별 벽 탐색과 `snap=cut`을 없애고 목표 제한·축별 속도·감쇠 추적으로 교체했다. 점프 중 수평 출구는 도약한 층의 높이를 유지한다. 낙하 추적과 이동 방향 앞보기를 제한 영역 안에 적용한다.
- 연속 월드에서는 카메라가 워든 좌표를 변경하지 않는다. 통로 양쪽 환경·적·전하·예고를 화면에 보이는 방 패널로 클립해 표시한다. 적 행동·전하 활성·셔터는 기존 규칙을 유지한다.
- 별도 좌표계의 출력부·냉각부는 반대편 입구로 화면을 전환한다. 이는 주 변환부의 연속 팬 이동과 다르다. 도착 발 높이를 좌표계 차이로 보존하되 새 방 외곽을 우선한다. 초기화·권선 이동·창 축소는 일반 추적과 구분한다.
- docs/architecture.md·level-environments.md·progress.md를 동기화했다. 034 spec·plan은 후속 카메라 기준으로 연결하고 당시 레벨·검증 기록은 보존했다. README·게임 능력·아트 기준·의존성에는 변경이 없다.

## 자동 검사

작업트리에는 `.venv`가 없어 같은 저장소의 게임 Python `D:/GitHub/circuit-warden/.venv/Scripts/python.exe`로 현재 작업트리에서 실행했다. 도구 Python으로 게임 검사를 하지 않았다.

최종 주 검사는 다음 선택 목록으로 `-B -m unittest <선택 목록> -q`를 실행해 **21개, 11.092초, OK**였다.

```text
tests.unit.test_room_camera
tests.integration.test_camera_zones
tests.integration.test_region_scene.RegionSceneTests.test_narrower_viewport_keeps_player_visible_at_region_passage
tests.integration.test_region_scene.RegionSceneTests.test_room_crossing_preserves_feet_height_within_destination_walls
tests.integration.test_region_scene.RegionSceneTests.test_scene_crossing_clamps_arrival_to_destination_walls
tests.integration.test_region_scene.RegionSceneTests.test_power_exits_update_room_without_moving_player_or_cutting_camera
tests.integration.test_region_scene.RegionSceneTests.test_jump_in_front_of_the_port_and_reverse_after_arrival
tests.integration.test_region_scene.RegionSceneTests.test_walk_secondary_and_standby_round_trips
tests.integration.test_character_scene.CharacterSceneTests.test_camera_lags_motion_settles_at_walls_and_resets_with_player
tests.integration.test_character_scene.CharacterSceneTests.test_camera_settles_when_an_interior_wall_stops_the_player
tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_leaving_room_ends_attack_and_return_requires_new_windup
tests.integration.test_charge_scene.ChargeSceneTests.test_capacitor_extends_cast_and_selection_and_travels_to_standby
```

렌더링 대상 변경의 직접 영향 검사로 같은 Python의 `-B -m unittest tests.integration.test_power_supply_enemies tests.integration.test_power_supply_boss -q`도 **15개, 5.48초, OK**였다. 앞 목록과 일부 중복이 있다. 전체 회귀는 실행하지 않았다.

검사에는 5개 벽·문 근처 위치의 정지 점프와 이동 점프, 권선 접점 왕복, 두 viewport의 실제 물리, 창 축소 직후 가시성, 주 변환부 50방향의 좌표·화면 분할 안정성이 포함된다. 이동 점프 검사는 임시로 이전의 x 동일성 보정을 대입했을 때 128 단위 목표 이동으로 실패해 회귀 검출을 확인했다. 기존 전투 smoke의 즉시 벽 정지 기대는 수렴·가시성으로 갱신하고 구문 확인했으며 전체 전투 smoke는 실행하지 않았다.

## 실제 창·입력·화면 관찰

```powershell
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m tests.smoke.camera_smoke --output-dir tmp/camera-zones/native-final
```

SDL `windows` 드라이버·표시된 실제 창·게임 루프에서 Space/A/D 이벤트와 실제 물리·렌더링을 사용했다. 두 크기 **1280×720, 1024×720**에서 6시나리오씩 **12회, 708프레임**을 기록했다. [측정 요약](../../docs/figures/camera-zones/native-summary.json)

| 시나리오 | 결과 |
|---|---|
| HARNESS GUIDE 벽 점프 | 두 크기 모두 수평 카메라 변화 0, 동일 바닥 착지 |
| FAN INTAKE 벽 점프 | 두 크기 모두 수평 카메라 변화 0, 동일 바닥 착지 |
| FAN BAFFLE 출입구 점프 | 두 크기 모두 수평 카메라 변화 0, 동일 바닥 착지 |
| FAN INTAKE↔FAN BAFFLE | 양방향 월드 좌표 연속·접지·배우와 이웃 방 유지 |
| FAN BAFFLE→INPUT CAPACITOR 하강 | 실제 중력으로 전환·착지·시야 유지 |
| S01↔S02 | 도착 입구 접지·배우 가시성·목적지 한계 안의 발 높이 보존 |

연속 월드의 측정된 최대 프레임 카메라 이동은 약 28.84 단위였다. 서로 다른 좌표계인 S01↔S02의 월드 좌표 차이는 연속 이동량 통계에서 제외한다. 출구에서는 배우 중심·발의 가시성을 확인하며 몸통이 화면 경계에 일부 잘리는 기존 출입 방식과 구분했다.

직접 관찰한 비교 시트: [벽 점프 1280](../../docs/figures/camera-zones/jumps-1280x720.jpg) · [벽 점프 1024](../../docs/figures/camera-zones/jumps-1024x720.jpg) · [전환 1280](../../docs/figures/camera-zones/transitions-1280x720.jpg) · [전환 1024](../../docs/figures/camera-zones/transitions-1024x720.jpg) · [주 구역 왕복 GIF](../../docs/figures/camera-zones/power-passage.gif)

최종 수평·수직 전환 258프레임은 이전 방 암전, 적·전하의 갑작스러운 소멸, 우측 2픽셀 밝은 줄이 사라졌는지 추가 대조했다. HARNESS GUIDE의 별도 실행 창도 직접 열어 벽·바닥·배우 배치를 관찰했다. 외부 창 입력의 짧은 점프는 상승 프레임을 포착하지 못했으므로 입력 통과 근거는 위 SDL 이벤트와 연속 프레임 검사로 한정한다.

## 수정 중 발견·해결한 실패

초기 수치 통과 뒤 전환 캡처에서 이전 방이 검은 단면으로 덮이는 문제를 발견했다. 화면 패널 합성과 배우 표시를 연결하고 픽셀 클립을 바로잡아 재촬영했다. 문 높이를 넘는 점프의 좌우 흔들림은 마지막 접지 높이로 해결했다. 먼 권선 이동과 창 축소에서 배우를 놓치는 경로도 회귀 검사로 확인·수정했다. 실패한 중간 결과를 최종 통과로 사용하지 않았다.

## 범위와 Git

각 시나리오는 지정된 바닥·통로 근처에서 시작한다. 수직 전환은 샤프트 위치·하강 속도를 초기화한 뒤 실제 중력으로 검사했으며 전체 상승 경로의 왕복 검사는 아니다. 모든 구역을 시작점부터 전투하며 탐험하거나 사용자가 직접 조작한 결과로 해석하지 않는다.

`feature/camera-zones`를 생성하고 `git fetch origin` 후 `HEAD..origin/main`의 추가 커밋이 없음을 확인했다. 새 명세와 이번에 추가한 문서 링크의 로컬 대상·내용·`git diff --check`를 검사했다. 기존 진행 기록의 과거 아트 링크 중 이 작업트리에 없는 대상은 수정 범위에서 제외했다. 관련 코드·데이터·검사·화면 근거를 함께 로컬 커밋한다. PR 게시·병합은 이번 범위에 없다.
