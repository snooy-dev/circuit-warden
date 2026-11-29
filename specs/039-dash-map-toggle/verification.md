# Verification: 대시 속도와 지도 토글

검사일: 2026-11-29

## 실행 환경
현재 작업트리에 .venv가 없어 동일 프로젝트의 게임 환경 `D:/GitHub/circuit-warden/.venv/Scripts/python.exe`를 사용했다. 실행 cwd는 이번 작업트리이며 도구 Python과 새 의존성은 사용하지 않았다. 아래 명령의 `PY`는 이 절대 경로다.

## 자동 검사

`PY -B -m unittest tests.unit.test_character.CharacterTests.test_dash_world_distance_and_partition tests.unit.test_character.CharacterTests.test_air_dash_holds_height_and_velocity_during_movement tests.unit.test_character.CharacterTests.test_terrain_stops_running_and_dash_and_rejects_teleport_destination tests.unit.test_character.CharacterTests.test_jump_release_waits_for_vertical_motion_to_resume_after_dash tests.unit.test_character.CharacterTests.test_dash_phases_lock_inputs_and_select_recovery tests.unit.test_character.CharacterTests.test_dash_run_recovery_starts_the_current_run_clip tests.unit.test_character.CharacterTests.test_dash_end_selects_idle_when_keys_cancel_or_boundary_blocks tests.unit.test_character.CharacterTests.test_release_during_run_recovery_returns_to_idle_start tests.integration.test_dash_animation tests.integration.test_character_scene.CharacterSceneTests.test_dash_assets_preserve_frame_order_timing_and_pivots tests.integration.test_character_scene.CharacterSceneTests.test_buffered_ground_attack_preserves_first_composite_frame_after_slow_frame -q`

16개 통과. FR-001의 기존 거리 166·속도 1,245·약133ms 체공·시간 분할·벽 충돌·모션 경계·효과 중단·후속 공격을 확인했다. 사용자 거리 유지 정정 이후의 최종 결과다.

지도 검사 `tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_map_toggles_on_tab_press_and_closes_on_focus_loss`, `tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_winding_contacts_and_optional_capacitor_reset`은 앞선 5개 선택 unittest 실행에서 통과했다. 지도 입력·초기화 코드에 후속 변경이 없어 FR-002/003의 결과를 재사용한다.

## 실제 SDL 창·입력과 화면 관찰

- `PY -B -m tests.smoke.map_toggle_smoke --output-dir .tmp-check`: 통과. 실제 SDL 큐로 Tab 누름·자동 반복·뗌·재누름·포커스 상실을 전달했다. 키를 놓은 뒤 열린 지도와 재토글 후 일반 화면 캡처를 직접 관찰했다.
- `PY -B tests/smoke/dash_fx_smoke.py --output-dir .tmp-check`: 통과. 지상·공중, 좌·우 대시의 앞뒤 효과 시간 일치·소멸·장면 해제를 확인했다. 16개 캡처 중 지상 오른쪽·공중 왼쪽 대시 화면을 직접 관찰했다.
- 초기 일회성 지도 검사는 창 생성 직후 8프레임에서 지도가 예상과 달리 닫혀 실패했다. 원인은 확정하지 않았다. 창 초기화 대기를 둔 최종 스크립트에서 두 번 통과했다. 첫 임시 캡처는 호출별 sandbox 임시 폴더가 달라 읽지 못해 작업트리 출력 경로로 재실행했다.

## 문서 영향·남은 범위

basic-gameplay의 조작·거리, game-design의 지도·대시 의도, architecture의 입력·적분 설명, progress를 동기화했다. 기존 긴 power_supply_smoke 경로는 지도 닫기 입력을 수정했으며 전체 탐험 시나리오는 범위 밖으로 실행하지 않았다. 전체 회귀 검사는 요청 범위 밖이다. 사용자 직접 플레이에 따른 속도·거리 선호는 미확인이다. 필수 검사 실패와 문서 불일치는 남아 있지 않다.
