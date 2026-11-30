# Verification: 전하 재고와 인게임 HUD

날짜: 2026-11-30. 상태: 구현·선택한 검증 통과. 사용자 직접 미술/밸런스 평가는 미확인.

## 실행 환경

현재 워크트리에는 `.venv/`가 없어 원본 checkout의 게임 Python 3.14.7 환경을 그대로 사용했다. 실행 cwd는 이 워크트리이며 다른 checkout 코드를 실행하지 않았다. 의존성·전역 환경·도구 환경 변경 없음.

```powershell
$gamePython = 'D:/GitHub/circuit-warden/.venv/Scripts/python.exe'
```

## 자동 검사

FR-002/003: 아래 선택한 13건 통과(5.714초). 전체 회귀는 실행하지 않았다.

```powershell
$chargeCases = @(
  'test_capacitor_extends_cast_and_selection_and_travels_to_standby',
  'test_skill_cast_preserves_air_action_and_each_charge_is_spent_once',
  'test_skill_lifetime_pause_and_restart',
  'test_three_casts_replace_groups_and_recover_one_by_one',
  'test_skill_skips_blocked_or_invalid_output_and_ignores_cursor',
  'test_skill_finds_two_clear_positions_when_near_candidate_would_block_both',
  'test_death_discards_skill_charges_and_blocks_casting',
  'test_power_room_change_discards_skill_charges_and_keeps_cooldown',
  'test_stock_and_recharge_progress_survive_region_round_trip',
  'test_environment_replaces_consumed_charge_after_delay_even_after_enemy_defeat',
  'test_environment_retries_a_blocked_site_without_reusing_spent_object'
) | ForEach-Object { "tests.integration.test_charge_scene.ChargeSceneTests.$_" }
& $gamePython -B -m unittest -v @chargeCases tests.integration.test_region_scene.RegionSceneTests.test_charge_cannot_cross_a_closed_service_shutter tests.integration.test_pause_menu.PauseMenuTests.test_pause_freezes_combat_and_discards_held_and_queued_input
```

HUD 통합 후 아래3건 통과(2.460초). 위와 중복2건, 추가 자산/장면 수명1건으로 고유 자동 검사 총14건이다.

```powershell
& $gamePython -B -m unittest -v tests.integration.test_character_scene.CharacterSceneTests.test_real_asset_draw_and_fresh_scene_lifetime tests.integration.test_charge_scene.ChargeSceneTests.test_three_casts_replace_groups_and_recover_one_by_one tests.integration.test_charge_scene.ChargeSceneTests.test_stock_and_recharge_progress_survive_region_round_trip
```

## 실제 SDL 창·입력·화면

```powershell
& $gamePython -B -m tests.smoke.gameplay_hud_smoke --output-dir art/ui/hud-check-1280 --width 1280
& $gamePython -B -m tests.smoke.gameplay_hud_smoke --output-dir art/ui/hud-check-1024 --width 1024
```

FR-001~004: 두 크기 모두 대기전원·전원·출력·냉각 통과. 각 구역에 SDL R 키3회/4회 거부, 정지 동결, 8초 회복, 피격·사망 상태, Esc 메뉴 재시작을 확인했다. HP 5칸의 실제 RGB를 체력 상태에 맞게 검증했고 반복 그리기에 이미지 수 증가 없음·장면 종료 시 전하 이미지 닫힘을 확인했다. 지도·오프닝에는 HUD 호출이 없다. 크기별39장(실제 HUD 영역 직접 읽기1장 포함)을 로컬 art에 보존했다.

초기 검사 스크립트의 Esc 전달 누락과 과거 냉각 fixture 좌표의 현행 지형 불일치를 수정했다. 게임 결함으로 처리하지 않았으며 냉각은 실제 시작 위치로 검사했다. 최종 두 실행은 전 항목 통과했다.

직접 관찰: [원본 크기 HUD](../../docs/figures/gameplay-hud/hud-only.png), [전원 전체](../../docs/figures/gameplay-hud/power-full.png), [재고0](../../docs/figures/gameplay-hud/power-empty.png), [피격/재고1](../../docs/figures/gameplay-hud/storage-hurt.png), [1024 냉각](../../docs/figures/gameplay-hud/cooling-1024.png), [메뉴](../../docs/figures/gameplay-hud/pause.png), [지도](../../docs/figures/gameplay-hud/map.png), [오프닝](../../docs/figures/gameplay-hud/opening.png). 코어의 밝음/빈 상태와 전하구 활성 차이, 하단 안내 비가림, 메뉴 아래 합성, 지도/오프닝 숨김을 관찰했다. 이미지 생성 합성이 아닌 실제 SDL 출력이다.

## 문서·범위·한계

- systems의 체력 표시·전하 규칙, game-design HUD, architecture 공통 출력·인계, art-direction 채택 원화, progress와 tests 안내를 동기화했다. README는 변경하지 않았다.
- 새 HUD 텍스처 없이 코드 픽셀 원화와 실제 ChargeArt를 재사용한다. 선택 원본 비교 시트는 docs/art-references에 보존하며 art는 추적하지 않는다.
- 재시전은 이전 기술 전하 묶음을 교체한다. 8초 순차 회복과 함께 조정 가능한 기술 기본값이다.
- 기존 출력/냉각 재시작의 HP는 진입 체력을 복원한다(예: 진입 HP2면 재시작 HP2). 재고는 항상3으로 복원한다. 이번 UI 작업에서 기존 회복 규칙은 바꾸지 않았다.
- 자동 입력·정해진 위치 화면 관찰을 통과했지만 사용자 직접 조작감·연속 전투 밸런스·최종 미술 품질 승인은 별도다. 전체 회귀·전체 맵 플레이는 요청 범위 밖으로 미실행했다.
- 읽기 전용 독립 검토에서 재고 인계·HUD 자원 수명 차단 결함 없음. 신규 명세 문서의 상대 경로 검사와 `git diff --check`를 통과했다.


## 회로형 HUD와 실시간 효과

2026-11-30 후속 사용자 승인 배치를 적용했다. 이전 섹션은 최초 삼각 전하 HUD의 증거이며 현행 외형은 이 절을 따른다.

- 왼쪽 세로 배터리3층, 중심축을 맞춘 오른쪽 권선5칸, 구리 측면접점·절연소켓·하단 복귀배선을 `game/gameplay_hud.py`의 정수 픽셀 원화로 구현했다. 시안 이미지를 그대로 잘라 붙인 것이 아니라 게임 해상도로 재제작했다.
- 살아 있는 권선의 이동 하이라이트·배선 전류점, 피격 칸 외곽의 0.32초 방전, 배터리 사용/회복 층의 0.28초 펄스, 다음 충전층의 낮은 밝기 진행을 표시한다. 정지 메뉴에서 시간 동결, 네 구역 재시작 시 효과 초기화. 잃은 HP의 면을 다시 밝히지 않는다.
- `git fetch origin` 성공 후 `origin/main` 병합. docs/progress.md 충돌은 양쪽 진행 항목 보존으로 해결했다. 최신 전투·전기 베기 변경을 유지한다.

실행 명령(게임 Python은 위 환경 경로):

```powershell
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest -v tests.unit.test_gameplay_hud
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest -v tests.integration.test_character_scene.CharacterSceneTests.test_real_asset_draw_and_fresh_scene_lifetime tests.integration.test_charge_scene.ChargeSceneTests.test_three_casts_replace_groups_and_recover_one_by_one tests.integration.test_charge_scene.ChargeSceneTests.test_stock_and_recharge_progress_survive_region_round_trip
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m tests.smoke.gameplay_hud_smoke --output-dir art/ui/coil-runtime --width 1280
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m tests.smoke.gameplay_hud_smoke --output-dir art/ui/coil-runtime-1024 --width 1024
```

결과: 자동4검사 통과. SDL 두 크기·네 구역에서 R3회/4회 거부, 충전, 피격, HP RGB, 메뉴 정지(효과 시간 포함), 재시작, 지도·오프닝 숨김, 이미지 수명 통과. 지역 재시작 경로의 효과 초기화를 추가한 뒤 1280 네 구역을 재실행하고 초기화 직접 단언까지 통과했다. 해당 수정은 해상도 독립 상태 초기화이며 1024 렌더 결과는 재사용했다.

애니메이션 fixture 첫 실행에서는 재시작 후 다시 생성된 적과 take_hit의 방향 인수를 피해량으로 오인해 기대 HP와 달랐다. 적을 제거하고 두 번의 실제 take_hit(0)을 간격을 두어 실행하도록 fixture를 수정했다. 최종 기록은 통과 실행에서 생성했다.

[실제 HUD](../../docs/figures/gameplay-hud/coil/hud-only.png) · [실제 전류·사용·피격·충전 GIF](../../docs/figures/gameplay-hud/coil/live-effects.gif) · [전체 화면](../../docs/figures/gameplay-hud/coil/power-full.png) · [체력3/재고1](../../docs/figures/gameplay-hud/coil/hurt-stock1.png) · [1024 냉각](../../docs/figures/gameplay-hud/coil/cooling-1024.png).

GIF는 실제 SDL HUD 영역의 75프레임을 기존 로컬 FFmpeg로 묶었다. 게임 환경에 Pillow가 없어 GIF 내보내기만 기존 FFmpeg를 사용했으며 새 의존성을 설치하지 않았다. 정지 화면을 직접 열어 배치·짙은 빈 권선·충전층을 관찰했다. 사용자 직접 미술·장시간 플레이 평가는 미확인이다. 전체 회귀는 범위 밖이다.

아트 기준·architecture·game-design·체력/전하 시스템·progress·spec/plan/tasks/analysis를 현행 구현과 동기화했다. README와 게임 규칙은 바꾸지 않았다.


## 우클릭 대상 표시

사용자 후속 요청으로 실제 우클릭 자동 선택 대상을 월드의 흰 네 귀퉁이로 표시했다. nearest_charge를 입력·미리보기가 공유하며 소비 전하·겹친 위치·이동 불가 대상·동률 규칙은 유지한다. 공통 장면에서 프레임당 한 번 대상을 계산하고 전하의 방별 출력과 함께 그린다. 지도·오프닝에서는 선택 표식을 설정하지 않으며 사망·무효 출력에도 대상이 없다.

게임 Python으로 다음 실행을 통과했다:

- `-B -m unittest -v tests.integration.test_charge_scene.ChargeSceneTests.test_right_click_nearest_ignores_cursor_and_filters_invalid_targets tests.integration.test_charge_scene.ChargeSceneTests.test_right_click_without_target_or_valid_output_does_nothing`: 2건 통과. 표시 대상과 실제 선택의 일치·소비 후 대상 변경 단언을 포함한다.
- `-B -m tests.smoke.auto_charge_target_smoke`: 실제 SDL1280에서 표식 대상, 우클릭 소비, 다음 대상 이동을 확인했다. [이동 전](../../docs/figures/gameplay-hud/auto-target/before.png)·[이동 후](../../docs/figures/gameplay-hud/auto-target/after.png)를 직접 열어 네 귀퉁이가 대상만 감싸는 것을 관찰했다.
- `git diff --check`: 통과. 전하 시스템·아트 기준·진행 상태와 spec/plan/tasks/analysis를 동기화했다. 전체 회귀와 사용자 직접 플레이는 미실행이다. 기존 HUD 수치·생성 재고 규칙은 바꾸지 않았다.


## 하단 상시 안내 제거

PowerSupplyMap.navigation_hint 기본 반환을 None으로 바꾸었다. 게임 Python `D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -`로 일회 SDL1280 장면을 실행했다. CharacterScene(power_supply=True)·prepare(power) 후 power_hint.visible=False를 단언하고 실제 화면을 저장했다. SDL_KEYDOWN TAB을 두 번 전달해 map_open=True/False와 지도 그리기를 확인했다. [실제 화면](../../docs/figures/gameplay-hud/no-area-hint.png)을 열어 하단 상시 문구 제거를 관찰했다. 상호작용·사망·진행 알림 분기 및 Tab 입력 코드는 변경하지 않았다. architecture/progress와 명세·계획·작업 목록을 동기화했다. 전체 회귀는 범위 밖으로 미실행. 최신 main의 공중 전하 생성 변경을 fast-forward로 보존했다.
