# Verification: 영역 기반 카메라와 방 장면 전환

2026-11-29. 사용자 후속 요청에 따라 방 사이의 연속 카메라 이동을 즉시 장면 전환으로 수정하고 아래 선택 검증을 완료했다. 이전 구현의 검증 기록·캡처는 커밋 `2802d99`에 보존되어 있으며 현재 전환 규칙의 통과 근거로 사용하지 않는다.

## 구현과 문서 대응

- 방 변경 프레임에 목적지 제한 영역으로 카메라를 즉시 배치하고 추적 속도를 초기화한다. 주 변환부의 플레이어 월드 좌표·중력·이동 속도는 유지한다.
- 환경·적·전하는 현재 방만 표시하고 이웃 방 패널 합성·분할 클립은 제거한다.
- 같은 방 안의 카메라 영역·감쇠 추적·마지막 접지 높이·벽 옆 점프 보정은 유지한다. 별도 좌표계 방은 반대 입구 도착과 허용 범위 안의 발 높이를 보존한다.
- docs/architecture.md·level-environments.md·progress.md와 038 spec·plan·tasks를 새 규칙에 맞춘다. README·게임 능력·충돌 지형·아트·의존성에는 변경이 없다.

## 자동 검사

작업트리에 `.venv`가 없어 같은 저장소의 게임 환경 `D:/GitHub/circuit-warden/.venv/Scripts/python.exe`를 사용한다.

```powershell
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest tests.unit.test_room_camera tests.integration.test_camera_zones tests.integration.test_region_scene tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_passage_ownership_waits_for_the_visible_exit_edge
```

26개, 11.677초, OK. 25통로 양방향·두 viewport(1280×720, 800×600)의 출발/도착 한 방 렌더, 목적지 카메라 즉시 배치·속도 초기화·배우 시야·물리 좌표 보존을 포함한다. 벽 점프·출입구 달리기 점프·낙하·창 축소·권선 이동·후반 별도 좌표 방 도착 검사를 함께 확인했다. 전체 회귀는 실행하지 않았다.

## 실제 창·입력·화면 관찰

```powershell
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m tests.smoke.camera_smoke --output-dir tmp/camera-zones/native-cut
```

SDL `windows` 드라이버의 표시된 게임 창에서 실제 물리·렌더링과 Space/A/D 이벤트를 사용했다. 1280×720·1024×720 각 6시나리오, 총 12회·710프레임을 확인했다. 모든 프레임에서 현재 방 하나만 그려졌으며 전환 프레임은 목적지 카메라 목표와 일치하고 추적 속도가 0이다.

- HARNESS GUIDE·FAN INTAKE·FAN BAFFLE 점프: 두 크기 모두 수평 카메라 변화 0, 원래 바닥 착지.
- FAN INTAKE↔FAN BAFFLE: 양방향 즉시 컷, 워든 월드 좌표·접지 유지.
- FAN BAFFLE→INPUT CAPACITOR: 실제 낙하 중 목적지로 컷, 캐릭터 시야와 아래 바닥 착지 유지.
- S01↔S02: 반대 입구로 컷, 목적지 외곽 안의 발 높이·접지 유지.

직접 관찰한 [전환 1280](../../docs/figures/camera-room-cut/transitions-1280x720.jpg)·[전환 1024](../../docs/figures/camera-room-cut/transitions-1024x720.jpg)에서 출발 방의 출구 화면이 목적지 방의 입구 화면으로 바로 바뀌고, 카메라가 벽을 가로질러 이동하는 중간 화면이 없음을 확인했다. [점프 1280](../../docs/figures/camera-room-cut/jumps-1280x720.jpg)·[점프 1024](../../docs/figures/camera-room-cut/jumps-1024x720.jpg)에서 벽·발판 위치가 유지된다. [왕복 GIF](../../docs/figures/camera-room-cut/power-passage.gif) · [측정 요약](../../docs/figures/camera-room-cut/native-summary.json).

캡처 비교 시트 제작은 Pillow가 없는 게임 Python에서 한 차례 실패한 뒤 기존 도구 Python `.local-tools/python/Scripts/python.exe`로 완료했다. 게임 환경·의존성은 변경하지 않았다.

지정 위치에서 시작한 검사이며 전체 경로 탐험이나 사용자 직접 플레이는 아니다. 수직 검사는 샤프트에서 하강 속도를 초기화한 뒤 실제 중력을 사용했다. 출입구에서 몸통 일부가 화면 끝에 잘리는 기존 방식은 유지하며 중심·발의 시야를 검사했다.

## FAN INTAKE 출구 접근 보정

출구 320 단위 이내에서만 오른쪽 경계를 64 단위 확장하는 경로가 남아 있었다. 이전 SDL 검사는 출구 120 단위 앞에서 시작해 이 접근 변화를 놓쳤다. `camera-zones.json`에 FAN INTAKE의 오른쪽 끝을 전환선에 맞춘 고정 영역을 정의했다. 지형·전환선·캐릭터 물리는 변경하지 않았다.

새 접근 회귀는 수정 전 두 해상도 모두 카메라 중심 불일치로 실패했다. 수정 후 아래 선택 검사 **4개, 2.955초, OK**다.

```powershell
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest tests.integration.test_camera_zones.CameraZoneTests.test_intake_exit_approach_does_not_extend_the_camera_boundary tests.integration.test_camera_zones.CameraZoneTests.test_jump_across_a_footprint_height_keeps_the_horizontal_camera tests.integration.test_camera_zones.CameraZoneTests.test_continuous_horizontal_passage_round_trip_has_no_world_coordinate_jump tests.integration.test_camera_zones.CameraZoneTests.test_narrower_viewport_keeps_player_visible_at_power_passage -q
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m tests.smoke.camera_smoke --output-dir tmp/camera-zones/intake-fixed --case power-horizontal --case intake-jump
```

실제 SDL windows 창의 1280×720·1024×720, **4시나리오·453프레임**을 확인했다. 출구 450 단위 전부터 전환 직전까지 카메라 이동 0, 양방향 즉시 컷, 접지·캐릭터 시야, 벽 옆 점프 수평 이동 0을 확인했다. [접근 전·중·전환 직전·직후](../../docs/figures/intake-fixed/approach.jpg)를 직접 관찰해 벽과 천장 위치가 고정되는 것을 확인했다. [측정 요약](../../docs/figures/intake-fixed/summary.json). 이전 12시나리오 기록 중 이번에 바뀐 FAN INTAKE 관련 결과는 이 검사로 대체하며 다른 방의 유효한 결과는 재사용했다. 전체 회귀·사용자 직접 플레이는 실행하지 않았다.

architecture·progress와 038 spec·plan·tasks를 갱신했다. 다른 기능·아트·README 변경은 없다.

## Git

`git fetch origin` 후 최신 main의 PR #17과 대시·지도 변경을 확인하고 `git merge --no-commit origin/main`으로 `e8cca18`까지 fast-forward했다. 충돌과 사용자 미커밋 변경은 없었다. 통합 후 실제 SDL 입력과 관련 카메라 검사를 실행했다. 이번 수정은 로컬 커밋까지 수행한다.
