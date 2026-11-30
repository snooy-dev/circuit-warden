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
