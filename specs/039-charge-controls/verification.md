# Verification: 전하 활성 복구와 일시정지 메뉴

검증일: 2026-11-29. 이번 작업트리에는 .venv가 없어 기존 게임 환경 `D:/GitHub/circuit-warden/.venv/Scripts/python.exe`를 사용했다. 의존성·전역 환경은 변경하지 않았다.

## 원인과 FR-001

기본 반경은 최초 `11f0345`부터 300이다. `a4b0cc8`에서 지정 격벽 대신 전체 이동 지형을 순간이동 경로 차단에 사용했다. FAN INTAKE 전하 중심 (맵 좌표 814, 1638.5)에 대해 바닥의 (540,1800), (620,1800), (814,1800)에서 각각 거리 약 299.13·228.11·120.00으로 도착점 충돌은 없지만 얇은 발판 때문에 비활성임을 재현했다.

현재 방의 rim과 닫힌 셔터만 경로 차단에 사용하도록 바꿨다. 일반 지형의 충돌·렌더·도착점 검사와 기본/강화 반경은 유지했다. 새 회귀 검사는 세 위치의 활성과 실제 소비를 확인한다. 최초 검사 작성에서 옛 author 좌표 변환을 중복 적용한 실패는 현재 맵의 _point를 직접 사용하도록 고쳐 해결했다.

## 전하·재시작 표적 검사

아래 명령으로 10개 통과했다. FR-001~003에 해당하는 발판·격벽·시야·생성·반복·소비·쿨다운·커서 변환·강화 거리와 이동·사망 초기화·오프닝 Skip을 확인했다.

```powershell
D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest tests.integration.test_charge_scene.ChargeSceneTests.test_skill_cast_preserves_air_action_and_is_spent_once tests.integration.test_charge_scene.ChargeSceneTests.test_skill_rejects_unusable_aim_without_charging_cooldown tests.integration.test_charge_scene.ChargeSceneTests.test_skill_cursor_uses_current_window_to_output_mapping tests.integration.test_charge_scene.ChargeSceneTests.test_capacitor_extends_cast_and_selection_and_travels_to_standby tests.unit.test_basic_enemy.EnemyChargeTests.test_player_protection_expires_and_dead_player_can_reset tests.unit.test_charge_teleport.ChargeTeleportTests.test_distance_boundary_and_transition_reversal_partition tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_charge_above_intake_platform_activates_from_floor tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_charge_activation_requires_open_path_and_visible_destination tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_cutscene_skip_accepts_following_movement_before_update tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_cutscene_hands_off_naturally_and_restart_only_plays_short_entry -q
```

재시작이 공격·대시·순간이동 연결과 예약을 정리하고 텍스처를 재사용하는 직접 영향 검사 2개도 통과했다.

```powershell
D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest tests.integration.test_basic_enemy.BasicEnemySceneTests.test_restart_during_attack_or_dash_clears_animation_and_keeps_textures tests.integration.test_basic_enemy.BasicEnemySceneTests.test_restart_clears_teleport_state_and_reuses_charge_art -q
```

## 메뉴·공유 설정 검사

다음 7개 통과. FR-003~005: 정지 중 전투·입력 격리와 타이머 정지, 재개, 오프닝 정지/재시작, 설정/복귀, 사망 후 후반 구역 재시작, 마우스 타이틀 복귀 및 타이틀 설정/New Game, 버튼 입력·화면 전환 좌표를 확인했다. 소프트웨어 SDL 렌더를 포함한다.

```powershell
D:/GitHub/circuit-warden/.venv/Scripts/python.exe -X utf8 -B -m unittest tests.integration.test_pause_menu tests.unit.test_ui_input tests.unit.test_engine.EngineTests.test_pending_fullscreen_uses_old_output_for_click_then_refreshes -v
```

## 실제 SDL 창 입력·화면

```powershell
D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m tests.smoke.charge_controls_smoke --output-dir docs/figures/charge-controls
```

통과. 실제 창에 SDL 키/마우스 이벤트를 넣어 발판 아래 활성→전하 소비, R 생성(동일 워든 유지), Esc 정지(좌표·전하 시간·쿨다운 불변), 설정의 1024×720 전환, 재개, 메뉴 재시작, 마우스로 메인화면 복귀와 자원 해제를 확인했다. 초기 smoke의 고정 논리 좌표 클릭과 퇴장한 scene을 통한 캡처 실패는 viewport 기반 클릭과 현재 타이틀의 캡처로 수정했다. 제품 실패로 숨기거나 성공에 포함하지 않았다.

직접 관찰: [1280×720 메뉴](../../docs/figures/charge-controls/character-pause-menu.png), [1024×720 설정](../../docs/figures/charge-controls/character-pause-settings-small.png). 문자 잘림·겹침 없이 설정값과 선택 표시를 확인했다. [발판 전하 활성](../../docs/figures/charge-controls/character-platform-charge-active.png), [메인화면 복귀](../../docs/figures/charge-controls/character-returned-main-menu.png)도 저장했다.

## 문서 대응과 미확인

전하·기본 조작·기본 적·게임 설계·기술 구조·progress와 tests 안내를 동기화했다. 원본 018/022 등 완료 명세는 당시 검증 근거로 유지하며 현재 변경은 039가 소유한다. 기존 게임 smoke는 메뉴 재시작과 SDL_QUIT 종료에 맞췄다. 루트 README는 사용자 보호 규칙에 따라 수정하지 않았다. 아트와 레벨 배치 데이터는 변경하지 않았다.

명세 5개 요구사항 모두 구현·검사 tasks에 대응하며 분석에서 미해결 모순/미정은 없다. 사용자 직접 플레이와 최종 조작감은 미확인이다. 전체 회귀와 기존 모든 smoke는 요청 범위가 아니므로 실행하지 않았다.

문서/정적 검사: `git diff --check` 통과. 변경 Python의 AST 구문 분석과 변경·추가 Markdown 15개의 새 링크를 확인했다. 기존 본문에 이미 있던 누락 아트 링크 16건은 HEAD와 대조해 이번 작업과 무관함을 확인했고 수정하지 않았다.

## PR 병합 전 main 통합

origin/main `e8cca18`의 대시 가속·지도 토글을 반영했다. 코드 충돌 없이 병합됐고 progress와 기본 조작 문서의 충돌은 양쪽 기능을 보존했다. R 생성과 Esc 재시작 안내를 유지했다.

```powershell
D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest tests.integration.test_pause_menu tests.integration.test_dash_animation tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_map_toggles_on_tab_press_and_closes_on_focus_loss tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_winding_contacts_and_optional_capacitor_reset tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_charge_above_intake_platform_activates_from_floor tests.integration.test_charge_scene.ChargeSceneTests.test_skill_cast_preserves_air_action_and_is_spent_once -q
```

14개 통과. 일시정지·대시·지도 토글·재시작·발판 전하·R 생성의 직접 영향 범위를 검사했다. 실제 창 화면 결과는 기존 유효 결과를 재사용했으며 전체 회귀는 실행하지 않았다. `git diff --check` 통과.

PR 생성 중 main에 추가된 `fcefe43`의 FAN INTAKE 카메라 고정도 충돌 없이 반영했다. `PY -B -m unittest tests.integration.test_camera_zones.CameraZoneTests.test_intake_exit_approach_does_not_extend_the_camera_boundary tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_charge_above_intake_platform_activates_from_floor tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_charge_activation_requires_open_path_and_visible_destination -q` 3개 통과. PY는 위 게임 환경의 절대 경로이며 공백 검사도 통과했다.
