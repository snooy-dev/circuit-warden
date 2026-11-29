# Verification: ATX 전원 구역과 훈련장

## Fan Intake 후속 보정

2026-11-28 사용자 표시의 잘린 팬·겹친 단차·점프 배치를 수정했다. 기존 PNG 자체에서 잘린 날개를 새 7엽 회전자로 교체했다. 런타임 프레임은 470→760, 날개 실반경은 약 258이다. 입력 단자 몸체를 오른쪽으로 옮겨 팬을 드러냈다. 기존 발판 세 개는 상면 y1232·폭240·두께26의 하나로 교체하고 전하를 중앙으로 옮겼다. 바닥 y1352에서 상승120, 아래 보행 공간94다.

- **실제 창·입력:** `.venv/Scripts/python.exe -m tests.smoke.power_supply_smoke --visible --intake-only --output-dir tmp/intake-final-sdl` 통과. 오프닝 인계, 서쪽 x610→746과 동쪽 x1020→894 착지, 아랫길 보행, 동쪽 출구 왕복, 회전 4장과 전하 도착 공간을 확인했다. [착지 화면](../../docs/figures/level-environments/intake-revised.png). 오프닝의 근접 카메라와 전경 케이스는 팬 일부를 자연스럽게 가리며, 원본이나 프레임에 의한 날개 절단과 구별했다.
- **자동 검사:** `-m unittest tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_room_outlines_doors_and_charge_clearance` 1개 통과. 독립 검토에서 게임 Python으로 `-B -m unittest tests.integration.test_power_supply_flow tests.integration.test_region_scene.RegionSceneTests.test_walk_secondary_and_standby_round_trips` 7개와 헤드리스 `-B -m tests.smoke.power_supply_smoke --intake-only` 통과. 전체 회귀는 실행하지 않았다.
- **독립 계산·자산 검사:** 30/60/120Hz의 실제 캐릭터 업데이트에서 양방향 전폭 착지, 짧은 점프 후 안전한 바닥 복귀, 아랫길 보행을 확인했다. 새 회전자 불투명 실반경142.03px·330px 캔버스·게임 지름600이며 15도 간격 24각에서 프레임의 불투명 픽셀과 겹침0. PNG 원본/결과 해시, 이진 알파·12색, 단일 발판과 생성 원본 좌표 일치를 확인했다.
- **문서·남은 확인:** 현재 배치는 docs/level-room-layouts.md, 팬 출력은 docs/architecture.md, 상태는 docs/progress.md에 반영했다. 다른 방과 기본 물리는 유지했다. 사용자 직접 플레이의 난도·미술 평가는 아직 받지 않았다.

## 부품 단면과 배경 재설계

2026-11-28 후속 반영. [현재 단면도](../../art/levels/power-supply/case-review/layout.png) · [이동면과 중경 부품 비교](../../art/levels/power-supply/case-review/sections.jpg) · [방별 실게임 화면](../../art/levels/power-supply/case-review/rooms.jpg) · [플레이 중 탐색 지도](../../art/levels/power-supply/case-review/discovery.png)

### 참조 장면 관찰

잊혀진 교차로 지도에 속한 41개 장면에서 타일맵 폭·높이를 읽고 청크 크기와 개수로 교차 확인했다. 38가지 규격이 있었다. 타일맵 외곽은 장면 전체를 감싸므로 플레이할 수 있는 면적과 다르다. 각 장면의 고정 출구 좌표와 배경 구성 요소는 [교차로 전역 분석 지도](../../art/levels/reference/forgotten-crossroads.html)에서 확인할 수 있다.

| 장면 | 저장된 타일맵 | 배치와 동선 |
|---|---|---|
| 07 서부 수직실 | 43 × 115 | 측면 출구가 위·가운데·아래에 흩어지고 바닥 출구가 따로 있다. 승강기 지지대는 x 약 32.3에서 높이를 달리해 반복된다. 배경의 승강기 부재도 여러 높이와 깊이에 걸쳐 있다. |
| 47 정거장 | 47 × 19 | 벤치의 위치는 (29.3, 5.7)이다. 뒤쪽 기둥과 아치는 x 약 23·27·31·36·40에서 각각 짝을 이룬다. 벤치는 두 기둥 사이에 놓이고 오른쪽 출구는 y 7에 있다. |
| 01 우물 아래 | 100 × 42 | 우물 뒤쪽 부품이 하나의 부모 아래 묶인다. 가까운 아치와 먼 도로는 깊이를 달리해 배치된다. |

### 게임 적용과 확인

20개 방은 모두 폭·높이 조합이 다르다. 케이블 클램프 1250 × 310, 송풍 배플 920 × 1508, 변압기 창 1310 × 1500이다. 이 수치는 월드 픽셀 단위의 외곽이다. 변압기 창의 세 팔과 PFC 중앙의 막힌 공간은 소속 판정·충돌·Tab 지도·앞쪽 가림판에서 같은 좌표를 사용한다. 물리 통로는 측면 17개, 상하 8개이며 권선 접점은 세 쌍이다.

팬 하우징과 날개가 같은 축에 있고, 송풍 배플의 받침과 리벳이 이동면에서 뒷판으로 이어진다. 변압기 몸체는 팔 사이의 단면에, 방열 블록은 상승로 양옆에 들어간다. 2차 필터부터 클램프까지 케이블 하나가 배선 가이드를 따라 두 방 경계를 넘는다. [실장 원화와 재질](../../art/levels/power-supply/case-source/)

| 검사 | 실행 결과 |
|---|---|
| 게임 자동 검사 | 게임 Python으로 `-m unittest tests.integration.test_power_supply_flow tests.integration.test_power_supply_boss tests.integration.test_power_supply_enemies tests.integration.test_charge_scene` 41개 통과. 물리 통로 25개의 양끝, 고리 중앙의 막힘, 모든 방의 전하 도착 공간을 포함한다. |
| 시작점부터 SDL 이동 입력 | `-m tests.smoke.power_supply_smoke`로 권선·접지·배플 귀환·보스·출력·R 통과. 같은 모듈의 `--ground-first`로 접지·방열핀·굽은 배선 낙하·클램프 귀환 통과. `--transformer`로 상단 2차 필터 왕복, 가운데 권선 접점, 하단 PFC와 납땜면 진입 통과. |
| 독립 구간 SDL 입력 | `--capacitor`로 추가 점프와 선택 콘덴서 도달, `--encounters-only`로 먼지 검 적중·팬 비행·콘덴서 방전과 R 통과. 이 두 검사는 지정 위치에서 시작한다. |
| 화면 관찰 | 실제 창에서 New Game, 흡기구 방전, 조작 인계를 확인했다. 20개 방 각각은 캐릭터와 카메라를 해당 방에 배치해 캡처했다. |
| 정적 데이터와 브라우저 | `map_nav.py check`의 조작점 11/11 도달, 미도달 공간·얇은 틈 0. `map_bundle.py validate --require-sha256` 오류 0. 공용 규격이 게임 전용 `enemies`, `passages`를 건너뛴다는 경고 1개. `build_scene_preview.py --strict`와 Chromium의 전체 조작점 순회 통과. 브라우저 탐색기의 41개 방 선택도 확인했다. |

사용자 직접 조작에 따른 가독성·난도 평가는 남아 있다. 전체 회귀는 요청 범위에 따라 실행하지 않았다.

## 앞선 배치의 검증 기록

2026-11-28 첫 배치. [당시 구역도](../../art/levels/power-supply/fracture-review/layout.png) · [당시 화면](../../art/levels/power-supply/fracture-review/rooms.jpg) · [진행 중 화면](../../art/levels/power-supply/fracture-review/routes.jpg)

## 설계 근거

잊혀진 교차로의 지도 계층에서 고유 장면 41개를 식별하고 출구의 목적지와 반대편 도착 지점을 연결했다. 교차로 내부 연결은 45쌍이며 독립 순환은 5개다. 07·03번은 각각 이웃이 여섯이고 33번은 다섯이다. 14개 장면은 교차로 안의 이웃이 하나다. 지도 상점·정거장·전투·보상과 이웃 지역 경계는 각기 다른 이유로 방문을 유도한다. 주문 보유와 감염 상태에 따라 같은 통로의 접근성이 달라진다. 개별 장면에서 확인한 배치와 통로 좌표, 별도 실내 및 외부 연결은 [교차로 전역 연결도](../../art/levels/reference/forgotten-crossroads.html)에서 찾을 수 있다.

전원공급장치에는 이 구조를 공기 통로와 주 변압기 옆의 두 수직 공간, 입력부로 돌아갈 이유를 주는 권선, 반대편 클램프, 피드백 기판의 선택 보상으로 옮겼다. 방 20개를 가로 통로 18개와 기판 개구부 10개로 잇고 권선을 위한 접점 세 쌍을 따로 두었다. 접지 복구는 게임 안의 시험 인터록 조건이다.

흡기 팬·에어 배플·PCB 체결·초크·방열판·배선은 PC 파워 내부의 부품 형태를 참고했다. 게임 원화 7장으로 배경 12종, 부품과 조작점, 재질별 이동면, 훈련장과 방전을 제작했다. [제조사 부품·조립 자료](https://www.corsair.com/us/en/explorer/diy-builder/power-supply-units/how-to-avoid-power-supply-pitfalls/) · [원화](../../art/levels/power-supply/fracture-source/)

## 게임 검증

게임 Python은 `.venv/Scripts/python.exe`를 사용했다. 아래 명령은 프로젝트 루트 기준이다.

| 검사 | 실행과 결과 |
|---|---|
| 직접 영향권 자동 검사 | `-m unittest tests.integration.test_power_supply_flow tests.integration.test_power_supply_boss tests.integration.test_power_supply_enemies tests.unit.test_basic_enemy tests.integration.test_character_scene.CharacterSceneTests.test_jump_onto_training_platform_and_walk_off tests.unit.test_charge_teleport tests.integration.test_charge_scene` 82개 통과. 모든 접점의 양방향 도착, 350 거리 전하의 보상 전후 차이, 재시작을 포함한다. |
| 권선 우선 | `-m tests.smoke.power_supply_smoke --output-dir tmp/atx-final-main` 통과. 시작점에서 SDL 키 입력으로 비활성 단자, 권선 획득, 절연 슬롯 왕복, 접지, 두 층 상승, 흡기 단자 재방문, 보스 처치, 출력과 R을 확인했다. |
| 접지 우선 | 같은 모듈의 `--ground-first --output-dir tmp/atx-final-east` 통과. 시작점부터 권선 없이 버스바를 건너 접지를 복구하고 두 기판 개구부를 올라 배선 가이드에서 낙하한 뒤 클램프를 반대편에서 열어 방열판으로 돌아갔다. |
| 선택 콘덴서 | `--capacitor --output-dir tmp/atx-final-cap` 통과. 권선을 보유한 2차측 필터의 마지막 지지대에 워든을 배치한 다음 SDL 입력으로 240 높이 차를 넘고 세 발판을 올라 보상을 얻었다. |
| 일반 적 | `--encounters-only --output-dir tmp/atx-final-enemies` 통과. 개별 전투 위치에서 금속 먼지 검 적중, 팬 경고와 비행, 콘덴서 경고와 피격, R을 확인했다. |
| 훈련장 | `-m tests.smoke.combat_reimplementation_smoke --output-dir tmp/atx-training-2` 실제 창 통과. 점프·연속 점프·카메라·아래 베기·동쪽 세 발판·낮은 칸막이·두 번째 적을 확인했다. 다른 창 검사와 겹친 실행에서는 발판 이동 입력 대기가 만료되어 창을 단독으로 다시 실행했다. [화면](../../art/levels/power-supply/fracture-review/training.png) |
| 타이틀과 오프닝 | 실제 창에서 타이틀의 New Game 입력, 자동 방전, 흡기구에서 D 입력으로 60 이상 이동을 확인했다. [방전](../../art/levels/power-supply/fracture-review/character-strike.png) · [인계](../../art/levels/power-supply/fracture-review/character-handoff.png) |

20개 방 화면은 각 방에 카메라와 캐릭터를 배치한 렌더 검사다. 진행 검사의 두 가지 시작 경로는 시작점부터 이동 입력으로 연결했다. 사용자 직접 조작에 의한 난도·흥미 평가는 남아 있다.

## 데이터와 미리보기

- `map_bundle.py validate --bundle assets/levels/power-supply/map.json --require-sha256`에서 에셋 해시를 대조했다. 오류 0개. 공용 규격에서 게임 전용 최상위 필드 `enemies`와 `passages`를 건너뛴다는 경고 1개가 있다. 게임은 두 필드를 읽어 적과 지도를 구성한다.
- `map_nav.py check --bundle assets/levels/power-supply/map.json --output-dir tmp/atx-final-nav --publish-on-fail` 통과. 초기 정적 검사에서 빈 격자 두 곳을 미도달 공간으로 집계해 월드 외곽을 충돌로 채웠다. 최종 격자 12, 조작점 11/11 도달, 미도달·얇은 틈 0.
- `build_scene_preview.py --bundle assets/levels/power-supply/map.json --output-dir tmp/atx-final-preview --strict` 통과. 로컬 Chromium에서 `traverseAll()` 통과. 이 검사는 평면 이동을 사용하며 점프·셔터·전투는 위 SDL 시나리오로 확인했다.
- 로컬 Chromium에서 교차로 전역 연결도의 41개 방을 각각 선택하고 방 설명과 07번의 여섯 이웃을 확인했다. 전체 회귀는 요청 범위에 따라 실행하지 않았다.

## 구역 왕복 경계 일치

아래는 앞선 증분의 기록이며, 현행 판정 위치와 유효 검사는 뒤의 「전환 판정과 레벨 경계 정렬」을 따른다.

2026-11-29. 통로 안에서 이전 방을 유지하던 판정을 첫 방 소속으로 고정했다. 첫 방→둘째 방 진입 위치는 유지하고 복귀도 같은 선을 쓴다. 명세 FR-007·계획·T009와 docs/level-environments.md·progress.md를 동기화했다. 지형·별도 장면의 대응 입구·입력은 변경하지 않았다.

- 자동 검사: `.\.venv\Scripts\python.exe -m unittest tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_camera_and_floor_reach_both_ends_of_each_passage tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_room_outlines_doors_and_charge_clearance tests.integration.test_region_scene.RegionSceneTests.test_continuous_power_room_cut_does_not_snap_camera` 3개 통과. 25개 통로의 양방향 경계 앞·정확한 경계·뒤와 소속·지지면·배우 시야·카메라 연속성을 포함한다.
- 직접 영향 검사: 같은 Python의 `-m unittest tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_charge_activation_requires_open_path_and_visible_destination` 1개 통과. 구역 소속을 공유하는 전하 활성·경로 차단을 확인했다.
- 실제 창: `.\.venv\Scripts\python.exe tmp/room-boundary/check.py`로 FAN BAFFLE↔PFC WINDING에서 SDL A/D 입력 왕복과 접지를 확인했다. 월드 경계 x=-1426, 전환 프레임 x=-1425.38/-1435.97로 프레임 이동량 내에서 같은 선을 왕복했다. 양쪽 전환 화면의 배우와 바닥을 직접 관찰했다. 초기 검사 스크립트의 방 ID 오기는 수정 후 재실행했다.
- Git: `git fetch origin` 후 `git merge --no-commit origin/main`은 Already up to date. 기존 미커밋 아트·지침 변경은 보존했다.
- 전체 회귀와 사용자 직접 플레이 평가는 실행하지 않았다. 실제 창은 대표 가로 통로, 다른 가로·세로 통로는 위 자동 검사로 확인했다.

## 전환 판정과 레벨 경계 정렬

2026-11-29. 기존 왕복 일치 수정은 가로 17개 통로에서 실제 경계보다 184, 세로 8개에서 14.5~154만큼 떨어진 표시 여백 끝을 그대로 사용했다. 이 오차를 제거해 방 공극·지형의 실제 접합선을 양방향 소속 판정에 사용한다. 서비스 출입점 43곳의 끝면·바닥·도착 공간은 일치해 유지하며, 끝에 닿기 전 목적지 안내가 사라지는 문제와 대기전원 도착 첫 화면의 수평 카메라 재고정을 수정했다. S06 오른쪽·C01 오른쪽·C08 오른쪽·대기전원 오른쪽의 문틀을 가리던 전경 케이블도 제외했다.

- **자동 검사 10개 통과:** 게임 Python의 `-m unittest`로 `tests.integration.test_power_supply_flow.PowerSupplyFlowTests`의 `test_all_passages_switch_at_the_physical_room_seam`, `test_room_outlines_doors_and_charge_clearance`, `test_charge_activation_requires_open_path_and_visible_destination`과 `tests.integration.test_region_scene.RegionSceneTests`의 `test_continuous_power_room_cut_does_not_snap_camera`, `test_standby_internal_divisions_keep_the_same_floor_and_player`, `test_walk_secondary_and_standby_round_trips`, `test_each_region_port_uses_the_far_edge_and_grounds_the_return`, `test_room_crossing_preserves_screen_feet_and_meets_the_entry_edge`, `test_scene_crossing_preserves_normalized_screen_feet`, `test_all_shutters_stop_walking_and_only_the_service_side_releases`를 선택 실행했다. 경계 앞뒤·정확한 경계, 양방향 접지·배치 공간·카메라, 38개 후반 방향·두 viewport, 장면 왕복·셔터를 포함한다.
- **실제 SDL:** `.\.venv\Scripts\python.exe tmp/transition-audit/capture_seams.py`로 25통로 경계 ±1의 50장 캡처·배치 가능 검사를 통과했다. 모든 화면을 직접 열어 방 표기·개구·배우·지형을 대조했다. `walk_seams.py`는 가로 17통로의 양방향 34회 SDL A/D 입력·접지, `vertical_seams.py`는 세로 8통로의 양방향 16회 상승·낙하 물리 전환을 확인했다. 세로 검사는 경계 근처에서 초기 위치·속도를 설정했으며 시작점부터 전체 점프 경로를 재주행한 것은 아니다.
- **서비스 출입점:** `.\.venv\Scripts\python.exe -B tmp/transition-audit/service_capture.py`로 43개 열린 끝점과 10개 잠긴 셔터를 실제 SDL 1280×720에서 캡처했다. 열린 끝점 모두 접지·배치 가능, 1단위 앞에서 실제 이동 한계까지의 거리와 판정선이 일치하고 53개 시점에서 접근 안내가 유지됐다. 셔터의 안쪽 접촉면과 표시가 맞는다.
- **가림 수정 재확인:** 같은 서비스 캡처 명령에 `--recheck`를 붙여 S06→S07, C01→C08, C08→배기구, 대기전원→흡기구의 네 화면을 다시 촬영하고 문틀·배우·접지면 노출을 직접 확인했다. 최종 네 곳의 좁은 창 화면은 추가 촬영하지 않았다.
- **문서·Git:** FR-007·계획·T010 및 docs/level-environments.md·progress.md를 현행 기준으로 맞췄다. `git fetch origin`과 `git merge --no-commit origin/main`은 최신 반영 상태였다. 무관한 아트·지침 미커밋 변경은 보존한다.
- **범위 밖:** 전체 회귀·시작점부터 전 구역 탐험·사용자 직접 조작감 평가는 실행하지 않았다. 동일 방향으로 열린 방 쌍의 입구에서 계속 같은 키를 누르면 벽 쪽을 향하는 기존 입력 인계는 위치 조정 범위에서 바꾸지 않았다. 수직 경계 일부 시점에서 하단 방 이름 HUD가 발 부근을 가리는 현상은 별도 UI 검토 대상이다.


## 출구 일부 노출과 화면 경계 전환

2026-11-29 후속 수정. 위 공극 경계 정렬만으로 화면에 남는 통로 문제를 해결하지 못했으므로 현행 기준은 이 절로 대체한다.

- **구현:** 공통 ExitView로 출구 노출 깊이(기본 월드 64, 실제 공간에 따라 제한), 카메라 끝면, 전환선을 묶었다. 주 변환부 25통로 양방향과 서비스 출입점 43곳에 적용했다. 출구 직전에도 배우를 화면 안으로 끌어오던 카메라 보정을 출구 축에서 해제하고, 도착 위치와 카메라를 목적지 입구에 함께 맞췄다. 대기전원 내부의 연속 구간 구분은 장면 전환이 아니며 기존 연속 동작을 유지한다.
- **자동 검사:** 게임 Python으로 `-m unittest tests.integration.test_region_scene`의 13개와 `tests.integration.test_power_supply_flow.PowerSupplyFlowTests`의 `test_passage_ownership_waits_for_the_visible_exit_edge`, `test_room_outlines_doors_and_charge_clearance`, `test_charge_activation_requires_open_path_and_visible_destination`를 선택 실행했다. 총 16개 통과. 첫 실행에서 예전 차폐판 끝면·화면 밖 전하 선택 기대가 남은 두 검사가 실패해 현행 화면 경계 기준으로 수정하고 해당 두 개를 재실행해 통과했다. 주 변환부 50방향의 정지·전환·도착·되튐 방지와 서비스 왕복·셔터·화면상 발 높이·창 크기 변경을 포함한다.
- **실제 창 전체 출구:** `.venv/Scripts/python.exe tmp/exit-camera/capture_all.py`로 1280×720과 1024×720에서 93방향씩 총 186장을 촬영했다. 열린 출구의 전환선 1단위 전에서 화면 끝면 일치, 전환선 앞/위의 배치 가능, 수평 출구 접지와 끝면까지 이동 가능 검사를 통과했다. 13개 비교 시트를 직접 열어 배우와 통로가 의도한 화면 끝에 있고 긴 남은 통로가 노출되지 않는지 관찰했다. 이 검사는 모든 출구까지 시작점부터 걸어간 것이 아니라 각 출구 직전 배치 검사다.
- **실제 이동:** `.venv/Scripts/python.exe tmp/exit-camera/walk_intake.py`로 두 해상도에서 SDL 이동 입력과 실제 업데이트·렌더를 통해 FAN INTAKE↔FAN BAFFLE 왕복을 확인했다. 카메라 정지, 화면 끝 통과 전환, 목적지 입구 도착, 반대 입력 귀환을 확인했다. [실제 왕복 기록](../../art/levels/exit-camera/intake-roundtrip.gif).
- **문서·Git:** FR-007·계획·T011, docs/level-environments.md와 progress.md를 현행 기준으로 갱신했다. `git diff --check` 통과. 원격 main 병합은 Already up to date였으며 무관한 사용자 변경은 보존한다.
- **미실행·한계:** 전체 회귀와 시작점부터 모든 이동 경로 재탐험은 요청 범위 밖으로 실행하지 않았다. 사용자 직접 조작감 평가는 남아 있다. 같은 쪽으로 열린 서비스 방 쌍의 키 입력 인계는 기존 동작이며 이번 카메라·전환선 변경에서 조작 규칙을 추가하지 않았다.


## 벽 기준 카메라 제한

2026-11-29 후속 지시에 따라 출구 접근 시 정지하던 이전 절의 카메라 규칙을 대체한다.

- **변경:** 출구 전용 당김과 배우를 강제로 화면 안에 유지하던 별도 보정을 제거했다. 연결된 공극의 가로·세로 벽 범위와 짧은 출구 통로를 합쳐 동일한 목표 제한에 사용한다. 양쪽 벽 사이가 화면보다 좁으면 중앙을 목표로 유지한다. 공간이 꺾여 목표 범위가 달라질 때에는 보간한다. 서비스 출구는 바닥~천장 전체에서 같은 제한을 적용하며 도착 시 이전 발 높이보다 목적지 벽 범위를 우선한다.
- **자동 검사:** `.venv/Scripts/python.exe -m unittest tests.integration.test_region_scene tests.unit.test_room_camera` 최종 19개 통과. 좁은 공간의 양쪽 출구, 일반 벽과 출구 제한, 연결된 단면, 꺾인 공극 보간, 점프 중 서비스 통로, 별도 장면 도착 제한과 왕복을 포함한다. 기존 화면 끝 일치·무조건 발 높이 보존 검사는 새 지시의 벽 우선 기준으로 변경했다.
- **실제 SDL 출구 검사:** `.venv/Scripts/python.exe tmp/exit-camera/capture_walls.py`로 주 변환부 50방향과 서비스 43출입점, 두 해상도(1280×720/1024×720)의 총 186장을 촬영했다. 전환 직전 배치 가능·수평 접지·벽 범위·플레이어 중심의 화면 내 위치를 통과했다. 첫 검사에서 네 주 변환부 방향이 잘못된 공극을 선택하는 것을 발견해 출구 통로를 방 형태에 합친 뒤 전체 출구 검사를 재실행했다. 대표 14방향·두 해상도의 비교 시트를 직접 관찰했다. [비교 화면](../../art/levels/exit-camera/wall-bounds-comparison.jpg)
- **실제 이동:** `.venv/Scripts/python.exe tmp/exit-camera/walk_walls.py`로 두 해상도의 FAN INTAKE↔FAN BAFFLE SDL 입력 왕복·접지·전환 좌표를 통과했다. 기록은 `tmp/exit-camera/walls-intake-{1280,1024}/`에 남았다. 전체 출구 캡처는 각 위치에서 시작했으며 모든 경로를 걸어서 주행한 것은 아니다.
- **판정 해석:** 좁은 축에서는 양쪽 벽 중앙을 우선하므로 전환선과 화면 끝의 일치를 요구하지 않는다. 두 크기의 각 30/27방향에서 이 차이가 있었고 전부 해당 축이 화면보다 작은 경우였다. 정상 폭에서는 출구 끝면과 카메라 끝면이 일치했다.
- **문서·Git:** FR-007·계획·T012 및 현행 레벨 문서·progress를 갱신했다. 원격 main은 Already up to date였고 `git diff --check`를 확인했다. 다른 작업의 아트·지침 변경은 보존한다. 전체 회귀·전체 경로 주행·사용자 직접 조작감 평가는 미실행이다.

## 좁은 레벨 배치와 천장 추적 정정

2026-11-29. 앞선 좁은 방 예외와 완료 판정은 잘못이었다. 화면 안에 통로가 남았는데 전환되는 현상을 허용했고, 지역 천장 단면을 수직 카메라 경계로 사용해 수평 보행 중 화면이 내려갔다. 앞 절의 판정 해석을 폐기하고 사용자 지적에 따라 레벨 공간을 확보했다.

- **레벨:** 주 변환부 20실의 공유 좌표를 확장해 월드는 13800×3688, 가로 출구 단면은 최소 1320, 세로 전환 방 높이는 최소 730으로 조정했다. S05는 1240→1400으로 확장했다. 기존 연결·보상·원화는 유지하고 하부 귀환 발판과 발코니의 154 높이 계단 두 개를 보강했다. 피드백 보드 진입에는 여전히 보조 점프가 필요하다. 생성 원본과 map.json을 함께 수정했다.
- **카메라·전환:** 수직 제한은 방 전체 높이를 사용해 같은 바닥에서 천장 모양을 따라가지 않는다. 추적 보간 후 벽 제한을 적용해 벽 도달이 지연되지 않는다. 세로 전환선과 착지면이 정확히 겹쳐 전환되지 않던 ARCHIVE→SPINDLE은 1단위 이동 여유를 확보했다. 확장된 방 끝에 드러난 원경의 빈 띠는 그림 크기·시차 범위로 보정했다.
- **신고 장면 실제 이동:** `.\.venv\Scripts\python.exe tmp/exit-camera/ceiling_walk.py`의 이전 기록과 `tmp/exit-camera/ceiling_final.py`를 대조했다. FAN BAFFLE 같은 바닥 보행에서 전환 전 카메라 높이 변화는 약 243→0이다. [실제 보행 전후](../../art/levels/exit-layout-v2/ceiling-walk.gif). 오른쪽 출구에서 전환선 너머 노출은 1280×720의 248px, 1024×720의 120px에서 각각 0px로 줄었다. [주 구역 비교](../../art/levels/exit-layout-v2/main-comparison.jpg), [S05 비교](../../art/levels/exit-layout-v2/service-comparison.jpg).
- **전체 연결부 실제 이동:** 게임 Python으로 `tmp/exit-layout/walk_main.py`, `tmp/exit-layout/walk_all_service.py`, `tmp/exit-layout/walk_scene_handoffs.py`를 실행했다. 두 창 크기에서 주 구역 50방향씩 100회, 서비스 연결 38방향씩 76회, 장면 왕복·최종 완료 5방향씩 10회로 총 186회 확인했다. 마지막 프레임의 화면 끝과 전환선 일치, 목적지·도착 공간, 수평 접지를 확인했다. 장면 전환은 HP·보조 점프 유지와 완료 시점도 확인했다. 첫 실행 일부에서 이동 입력이 멈춰 재시도했으며 최종 전체 실행은 통과했다.
- **화면 관찰:** 위 실제 이동의 주 구역 300장, 서비스 228장, 장면 인계 30장을 비교 시트로 모두 관찰했다. 원경 보정 후 주 구역 전환 직전 100장을 다시 촬영·관찰해 빈 띠가 사라지고 화면 끝과 전환선이 일치함을 확인했다. 이동 검사는 출구 근처에서 시작했다. 주 구역 검사는 전투 간섭을 배제했고 세로는 초기 위치·속도를 설정한 후 실제 물리로 이동했다. 시작점부터 전투하며 모든 경로를 주행했다는 의미가 아니다.
- **도달성:** `tmp/exit-layout/main_route_qa.py`의 `balcony`, `bay`, `original` 검사는 소프트웨어 SDL에서 실제 캐릭터 물리를 사용했다. 보강한 하부 귀환 17회, 발코니 일반 2회·보조 1회, 기존 경로 일반 33회로 53회 점프·착지를 확인했다. 실제 창의 연속 탐험 관찰과 구분한다.
- **선택 자동 검사:** `.\.venv\Scripts\python.exe -m unittest tests.integration.test_power_supply_flow tests.integration.test_region_scene tests.unit.test_room_camera tests.integration.test_power_supply_boss.PowerSupplyBossTests.test_gate_requires_both_relay_and_boss_and_resets tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_spawns_clear_terrain_and_controls_and_reset` — 27개 통과. 결과는 `tmp/exit-layout/targeted-check.txt`에 남았다. 이후 원경 그림의 시차 제한만 보정했고 실제 창 재촬영으로 확인했다.
- **문서·검사 유지:** FR-007·계획·T013 및 현행 레벨 문서·진행 상태를 동기화했다. 기존 테스트 좌표와 스모크 경로를 map.json의 좌표 변환에 맞췄다. 스모크 파일은 구문·차이 검사만 했으며 전체 경로는 실행하지 않았다. 원격 main 병합은 Already up to date였다. 무관한 사용자 아트·지침 변경은 보존했다.
- **미실행:** 전체 회귀, 시작점부터 끝까지의 전체 탐험, 사용자 직접 조작감 평가는 수행하지 않았다. 이번 완료 범위는 레벨 공간·카메라 높이·전체 연결부의 화면 경계 전환 보정이다.


## 누락된 경계 보정 복원과 라운딩

2026-11-29 사용자 요청, FR-008/009·T014~016. 시작 HEAD `853eaae`에는 `27fd3ad`·`658e96d`가 없고 `feature/environment-dust-audit`에만 있었다. 과거 수정이 적용됐다는 전제는 현재 실행본에 맞지 않았다. 두 변경을 현재 환경 자산 경로·방별 지형·카메라·전하 코드에 맞춰 복원하고 추가 보정했다.

- **변경:** 개선된 face/ledge 원본과 SHA를 복원하고 금속 상면 UV·먼지 위치를 맞췄다. 남은 천장 검은 선은 단면 여백과 접합부 끝 페이드가 원인이었다. 이를 없애고 얇은 림도 같은 케이스 재질로 채웠다. 깊은 내부는 불투명한 암부로 감쇠한다. 직선 절곡은 1/4 타원 단면으로 바꾸고 그림·충돌을 공유한다. 기존 경로·카메라·출입구·장치 받침은 보존한다.
- **발견·해결:** 최초 실행의 소수 높이 `range` 오류는 소수 치수를 보존하는 분할로 수정했다. S08 연속 이동에서 둥근 어깨의 계단형 충돌에 걸려 x1087/y325에 머무는 실제 결함을 발견했다. 해당 지형에 접지하고 위·앞이 비었을 때만 원래 윗면으로 오르게 해 x1235/y329, 계속 이동 후 x1415/y199를 확인했다. 일반 벽·공중·다른 지형의 받침에는 적용하지 않는다. 공격 중 이동에도 같은 조건을 연결했다.
- **환경:** 이 워크트리에는 `.venv`가 없어 기존 게임 환경 `D:/GitHub/circuit-warden/.venv/Scripts/python.exe`를 명시해 사용했다. 의존성·전역 환경은 변경하지 않았다. 아래 `GAMEPY`는 이 실행 파일을 뜻한다.

### 자동 검사와 실제 SDL 입력

- `GAMEPY -m unittest tests.unit.test_terrain_contours tests.unit.test_collision tests.unit.test_character.CharacterTests.test_round_shoulders_allow_grounded_inward_approach_and_outward_departure tests.unit.test_character.CharacterTests.test_round_shoulder_step_rejects_ceiling_and_raised_horizontal_obstruction tests.unit.test_character.CharacterTests.test_round_corner_airborne_wall_contact_slides_down_without_step_up tests.unit.test_character.CharacterTests.test_ordinary_low_step_is_not_promoted_to_rounded_shoulder tests.unit.test_character.CharacterTests.test_round_step_requires_support_from_the_contoured_object tests.unit.test_character.CharacterTests.test_ground_attack_walk_uses_round_shoulder_and_preserves_world_clamp tests.unit.test_character.CharacterTests.test_terrain_stops_running_and_dash_and_rejects_teleport_destination tests.unit.test_character.CharacterTests.test_lands_on_platform_and_stops_rise_at_ceiling tests.unit.test_character.CharacterTests.test_attack_starts_at_first_frame_and_resumes_held_key tests.unit.test_character.CharacterTests.test_air_attack_preserves_jump_arc_and_resumes_fall -v` — 23개 통과.
- `GAMEPY -m unittest tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_charge_above_intake_platform_activates_from_floor tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_charge_activation_requires_open_path_and_visible_destination tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_room_outlines_doors_and_charge_clearance tests.integration.test_region_scene.RegionSceneTests.test_each_region_port_uses_the_screen_edge_and_grounds_the_return` — 4개 통과.
- `GAMEPY -m tests.smoke.platform_surface_smoke` — 실제 SDL 금속 60표본·먼지 12범위 통과. `GAMEPY -m tests.smoke.terrain_contour_smoke` — 1배·0.5배 289개 복원 표본, 몸체 불투명·렌더 상태 복원 통과.
- `GAMEPY -m tests.smoke.terrain_contour_play_smoke --output-dir art/levels/terrain-rounded-play` — 실제 SDL 키 입력 10시나리오·992프레임, 침투 없음. 좌우 어깨 접근·이탈과 천장/전방 차단은 위 단위 검사에서 별도로 확인했다. `trajectory.json`과 캡처는 로컬 제작 폴더에 보존한다.
- `GAMEPY -m tests.smoke.environment_opacity_smoke --output-dir art/levels/boundary-rounding/opacity-final` — 최종 재질 적용 후 39실·211시점·541,477표본에서 배경 비침 0.

### 화면 관찰과 문서

- `GAMEPY scripts/survey-levels.py art/levels/boundary-rounding/final --native --areas power storage cooling training` — 39실·211개 실제 SDL 캡처. 케이스 재질 통합 후 `GAMEPY scripts/survey-levels.py art/levels/boundary-rounding/unified --native --areas power`로 주 변환부 20실·147개 캡처를 교체했다. 39실 대표 화면을 비교 시트에서 직접 관찰했다. 모든 211개 개별 프레임을 확대 관찰했다는 의미는 아니다.
- 같은 RoomSurvey를 상속해 main 시점의 intake/ring/S02/C02/left만 저장하고 `Engine(1024,720)`에서 실행한 좁은 화면 5곳을 직접 관찰했다. 원본 HEAD를 별도 로컬 폴더에 추출해 같은 네이티브 SDL로 수정 전도 촬영했다. [수정 전후](../../docs/figures/level-environments/boundary-rounded.jpg)는 두 네이티브 실행 결과다. 초기 소프트웨어 캡처는 색 비교 근거에서 제외했다.
- 아트·기술 구조·기본 이동·레벨 환경·progress와 spec/plan/tasks를 동기화했다. `git diff --check` 통과. 복원 PNG는 원 커밋과 바이트가 일치하며 현행 출처 manifest의 해시·UV도 확인했다. README는 변경하지 않았다.
- **미확인·범위 밖:** 사용자 직접 조작감·미술 선호, 시작부터 끝까지의 전투 탐험, 전체 회귀는 수행하지 않았다. 방 배치를 동굴 형태로 재설계하거나 모든 오목 접합부를 곡면으로 바꾸지는 않았다. PSU의 평평한 이동면과 보호된 출입구는 유지한다. 2026-11-30 사용자가 PR 게시·main 병합을 승인했다. 최신 origin/main은 이미 포함돼 추가 코드 변경 없이 기존 검증 결과를 재사용한다.


## 방 단위 연속 암부

2026-11-30, FR-009 후속 보정. 블록별 절삭 대신 방 단위 연속 거리장·공통 금속 바탕을 사용한다. 사용자 후속 요청에 따라 암부 전이를 72월드 단위로 넓히고 단면 조각 끝을 48단위로 섞었다. 실제 충돌 합집합의 작은 직각 홈과 착지선은 보존하며 장식용 미세 충돌·자동 단차 상승은 제거했다. 이전 라운딩의 검사 기록은 당시 커밋에 대한 근거이며 현행 이동·화면 기준은 본 절을 따른다.

### 자동 검사와 실제 입력

`GAMEPY`는 `D:/GitHub/circuit-warden/.venv/Scripts/python.exe`이다. 현재 워크트리에 게임 가상환경이 없어 같은 프로젝트의 기존 게임 환경을 사용했다.

- `GAMEPY -m unittest tests.unit.test_environment_silhouette -v`: 6개 통과. 통로를 침범하지 않는 메시, 겹친 지형의 개구부, 분할 접합 불변성, 표면 보존·깊은 암부, 캐시와 최적화 일치를 확인했다.
- `GAMEPY -B -m unittest tests.unit.test_character.CharacterTests.test_visual_contours_preserve_flat_platform_landing_and_departure tests.unit.test_character.CharacterTests.test_visual_contours_do_not_step_over_logical_obstruction tests.unit.test_character.CharacterTests.test_visual_contours_preserve_airborne_wall_contact tests.unit.test_character.CharacterTests.test_ground_attack_walk_preserves_logical_platform_and_world_clamp tests.unit.test_character.CharacterTests.test_ordinary_low_step_blocks_grounded_movement tests.unit.test_character.CharacterTests.test_decoration_contours_do_not_change_collision tests.unit.test_character.CharacterTests.test_terrain_stops_running_and_dash_and_rejects_teleport_destination tests.unit.test_character.CharacterTests.test_lands_on_platform_and_stops_rise_at_ceiling tests.unit.test_character.CharacterTests.test_attack_starts_at_first_frame_and_resumes_held_key tests.unit.test_character.CharacterTests.test_air_attack_preserves_jump_arc_and_resumes_fall tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_charge_above_intake_platform_activates_from_floor tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_charge_activation_requires_open_path_and_visible_destination tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_room_outlines_doors_and_charge_clearance tests.integration.test_region_scene.RegionSceneTests.test_each_region_port_uses_the_screen_edge_and_grounds_the_return tests.unit.test_region_traversal.RegionTraversalTests.test_all_exits_allow_walking_return -v`: 15개 통과.
- `GAMEPY -B -m tests.smoke.room_silhouette_play_smoke --output-dir art/levels/room-silhouettes/play`: 실제 SDL 키 입력 10시나리오·938프레임, 침투 없음. 최초 훈련장 복귀 검사는 착지 뒤 적에게 밀려 실패했다. 같은 입력으로 frame40에 정상 착지를 확인하고 frame46 도착으로 판정 시점을 한정했다. 전투 수치·적·지형은 바꾸지 않았다. 이후 재질 보정은 충돌·입력 코드가 동일해 이 결과를 재사용했다.
- `GAMEPY -m tests.smoke.environment_opacity_smoke --output-dir art/levels/room-silhouettes/opacity-verified`: 최종 39실·213시점·596,230개 지형 표본, 배경 비침 0. 검사에서 이전의 잘라낸 모서리 제외를 제거해 원래 논리 지형 전체를 대상으로 했다.
- `GAMEPY -m tests.smoke.platform_surface_smoke`: 실제 SDL 금속 60표본·먼지 12범위 통과.

### 화면 관찰·성능·범위

- `GAMEPY scripts/survey-levels.py art/levels/room-silhouettes/verified --native`: 최종 39실·213시점 캡처. 39실 대표 화면을 비교 시트에서 관찰했고 주요 천장·단차를 개별 화면으로 확인했다. 213개 모두를 확대 관찰했다는 의미는 아니다. 같은 방식의 변경 전 39실·212시점과 [전후 비교](../../docs/figures/level-environments/room-silhouettes.jpg)를 만들었다. 시점 수 차이는 장식 절삭 충돌 제거 후 접지 후보 변화다.
- `GAMEPY art/levels/room-silhouettes/capture_selected.py art/levels/room-silhouettes/narrow 1024`: RoomSurvey의 캡처를 intake/kiln/needle/ring/S02/S08/C02/left의 main 시점으로 제한한 로컬 검사. 실제 저장·관찰은 1024×720 8장이다. 상위 survey가 출력하는 전체 후보 수를 저장한 프레임 수로 해석하지 않았다.
- 대표 4실의 1280×720 범위에서 청크 메시 최초 생성은 79–311ms, 캐시 이후 정점 변환은 30회 중앙값 3.18–4.89ms였다. 전체 SDL 프레임 성능 측정은 아니며 첫 진입 계산 비용은 남는다.
- 아트·구조·환경·기본 이동·progress와 spec/plan/tasks를 동기화했다. 사용하지 않는 절삭 합성·충돌 모듈과 전용 검사는 제거하고 실제 이동 smoke를 현행 이름으로 유지했다. `git diff --check` 통과. 기존 PNG를 재사용했으며 새 에셋 생성은 필요하지 않았다.
- 사용자 최종 미술 선호·직접 조작감, 처음부터 끝까지 전투 탐험, 전체 회귀는 확인하지 않았다. 이번 작업은 내부 명암과 재질 연결 보정이며 실제 레벨의 계단·직각 충돌 구조 자체를 동굴 곡선으로 바꾸지는 않았다.


### 암부 전이 길이 확대

2026-11-30 후속 요청으로 전이 길이를 72→144월드 단위로 늘렸다. 확대된 전이를 중간에 잘라 완전 검정으로 만들지 않도록 생략 깊이는 240→360, 거리장 탐색 범위는 408→528로 함께 조정했다. 단면 접합·충돌·이동 코드는 동일하다.

- `GAMEPY -m unittest tests.unit.test_environment_silhouette.EnvironmentSilhouetteTests.test_flat_contact_stays_visible_and_deep_body_is_opaque tests.unit.test_environment_silhouette.EnvironmentSilhouetteTests.test_chunk_optimization_preserves_field_and_drops_unused_vertices -v`: 표면 보존·깊은 암부·최적화 일치 2개 통과.
- `GAMEPY art/levels/room-silhouettes/capture_selected.py art/levels/room-silhouettes/long-fade`: 실제 SDL 대표 8장 저장. 훈련장 단차와 kiln 천장을 개별 관찰해 더 긴 명암 전이를 확인했다. [72/144 비교](../../docs/figures/level-environments/long-fade.jpg). 나머지 이동·비침 검사는 관련 형상·코드가 같아 앞선 결과를 재사용했다. 사용자 미술 판단은 미확인이다.
