# Verification: 전기 베기 v8

날짜: 2026-11-30. 사용자 게임 통합 요청과 후속 PR·병합 요청 범위.

## 결과

- FR-001 / SC-001: 원본 PNG/JSON 네 파일을 Python 표준 hashlib·바이트 비교로 확인했다. 38프레임 좌표·33ms duration·피벗과 RGBA8·768×800을 확인했다. SHA는 assets/warden-fx/electric-v8.provenance.json에 보존한다.
- FR-002: 원본 첫 가시 프레임을 일반20ms·아래30ms에, 전개 종료를100/120ms에 맞췄다. 전체350/210ms와 공격 모션·판정·쿨타임은 그대로다. 검광과 방전은 같은 원본 프레임이라 함께 재매핑된다.
- FR-003: 상태 종료·취소·시간 정지·반동·연속 공격과 자원 해제를 표적 검사했다. 새 효과 객체나 별도 잔광 수명은 없다.
- 아래 시각 크기: 동일60ms에서 기존 선명한 외곽124×154, v8 1.7배125.8×151.3. 소켓(-5×방향,-31). 균일 배율로 형태를 보존한다. 최초0.7배 축소본은 채택하지 않는다. 기존처럼 시각 외곽과54×76 사각 판정은 동일하지 않다.

## 자동 검사

게임 Python `.\.venv\Scripts\python.exe -m unittest`로 다음11개 표적을 실행·통과했다. 이전 턴 유효 결과를 재사용하고 아래 배율 수정 뒤 아래 적중 프레임 검사를 다시 통과했다.

- tests.integration.test_electric_slash: 3개(준비/유효/종료, 정지/반복 draw, 피격/대시/순간이동 취소).
- tests.integration.test_character_scene.CharacterSceneTests: test_buffered_ground_attack_advances_composite_by_time_after_dash, test_ground_attack_moves_then_runs_in_latest_direction, test_real_asset_draw_and_fresh_scene_lifetime.
- tests.integration.test_downstrike.DownstrikeTests.test_late_listed_enemy_is_hit_first_and_dash_is_restored.
- tests.integration.test_combat_impact.CombatImpactTests: test_survivor_has_feedback_without_global_freeze, test_kill_is_immediate_but_visuals_remain_and_reset_clears_them.
- tests.integration.test_combat_impact.AttackReachTests.test_visible_swing_reaches_enemy_and_stops_outside_edge.
- tests.integration.test_mouse_combat.MouseCombatTests.test_air_click_selects_downstrike_but_ground_click_stays_horizontal.

기존 좌우 이동 검사의 화면(0,0) 클릭은 현재 커서 조준 규칙상 왼쪽을 가리켜 최초 실패했다. 마지막 이동 방향을 사용하는 J 입력으로 검사 목적을 보존해 정정했고 재실행 통과했다. 제품 입력 규칙은 바꾸지 않았다.

## 실제 SDL 실행·관찰

최종1.7배 적용 후 두 명령을 실행했다.

```powershell
.\.venv\Scripts\python.exe -m tests.smoke.electric_slash_smoke --output-dir docs/figures/electric-slash
.\.venv\Scripts\python.exe -m tests.smoke.combat_impact_smoke --output-dir docs/figures/electric-slash
```

양방향 지상·공중·아래 베기의 전개·소멸·종료와 좌우 적중·처치·피격·아래 반동 모두 PASS. 실제 창 입력과 렌더 캡처를 사용했다. 최종 아래 베기 화면에서 기존에 가까운 크기와 발밑 정렬을 확인했다. [화면 모음](../../docs/figures/electric-slash/index.html).

## 문서·검토·한계

art-direction·architecture·basic-enemy 설명·progress와 명세/계획을 동기화했다. game-design·기존 시스템 수치·README는 변경하지 않았다. 읽기 전용 별도 검토에서 상태 수명·반동·반복 그리기의 결함은 발견하지 못했다. `git diff --check` 통과. 최신 origin/main 추가 커밋 없음 확인.

SC-DOC 및 FR-001~003 대조 결과 남은 필수 구현 없음. 사용자 직접 최종 미술·조작감 평가는 미확인이다. 전체 회귀는 요청 범위가 아니므로 실행하지 않았다. 원본 제작 검증은 재제작하지 않았으므로 전달된 결과를 재사용한다.
