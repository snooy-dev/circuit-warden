# Verification: 전투 조작과 교전 크기 보정

검증일: 2026-11-30. 게임 Python은 `D:/GitHub/circuit-warden/.venv/Scripts/python.exe`다. 현재 워크트리에 .venv가 없어 기존 환경을 사용했으며 의존성은 바꾸지 않았다.

## FR-002~004: 조준·흔들림·전하

다음 표적 자동 검사를 통과했다. `PY`는 위 절대 경로의 약칭이며 명령은 프로젝트 루트에서 실행했다.

```powershell
PY -B -m unittest tests.integration.test_mouse_combat tests.unit.test_combat_feedback.ImpactClockTests.test_attack_shake_is_short_and_cannot_replace_stronger_feedback -v
PY -B -m unittest tests.unit.test_input_buffer.InputBufferTests.test_focus_loss_clears_buffer tests.unit.test_input_buffer.InputBufferTests.test_expired_input_cannot_fire_after_large_update -v
```

4개+2개: 이동 반대쪽 클릭·예약 방향 보존·지상/공중 아래쪽 클릭·전하 우선·J·강한 흔들림 보존·입력 취소/만료. 포커스 검사에 남아 있던 150ms 종료 기대를 현행 350ms 공격 길이로 수정했다. 첫 실행의 실패를 숨기지 않으며 현재 표적은 통과했다.

전하 담당의 아래 10개 개별 선택 검사도 통과했다.

```powershell
PY -m unittest tests.integration.test_charge_scene.ChargeSceneTests.test_capacitor_extends_cast_and_selection_and_travels_to_standby tests.integration.test_charge_scene.ChargeSceneTests.test_skill_cast_preserves_air_action_and_each_charge_is_spent_once tests.integration.test_charge_scene.ChargeSceneTests.test_skill_lifetime_cooldown_repeated_input_pause_and_restart tests.integration.test_charge_scene.ChargeSceneTests.test_skill_skips_blocked_or_invalid_output_and_ignores_cursor tests.integration.test_charge_scene.ChargeSceneTests.test_skill_finds_two_clear_positions_when_near_candidate_would_block_both tests.integration.test_charge_scene.ChargeSceneTests.test_death_discards_skill_charges_and_blocks_casting tests.integration.test_charge_scene.ChargeSceneTests.test_power_room_change_discards_skill_charges_and_keeps_cooldown tests.integration.test_charge_scene.ChargeSceneTests.test_environment_replaces_consumed_charge_after_delay_even_after_enemy_defeat tests.integration.test_charge_scene.ChargeSceneTests.test_selection_priority_overlap_and_inactive_fallback tests.integration.test_region_scene.RegionSceneTests.test_charge_cannot_cross_a_closed_service_shutter -v
```

수명·쿨타임·정지·R 반복·SDL repeat·소비·거리 강화·무효 출력·막힌 공간·장면/방 이동·사망·셔터를 확인했다. 전하 자체의80×80 외곽도 지형·적과 겹치지 않게 검사하며 전하끼리는96 이상 떨어진다. 24단위 후보 표본 안에서 선택하므로 연속 좌표 전체에서 가능한 최대 개수를 증명하는 알고리즘은 아니다.

후보 선택25회 측정: 훈련장 중앙 중앙값1.36ms/최대1.54ms, 전원 시작3.25/3.44ms, 강화 거리5.79/6.14ms, 각6개. 장면 로딩·그리기를 제외한 이 환경의 CPU 측정이며 모든 하드웨어 성능 보장은 아니다.

## FR-001: 크기·배치

[크기와 밀도 비교](../../docs/research/encounter-density.md#현재-크기밀도-대조-2026-11-30)에 원작 저장 프레임·본 게임 PNG 가시 크기·39실 배치 분포·높이에 따른 교전 분리를 기록했다. 먼지 외형0.8배와 몸통68×62만 변경했으며 배치 수77·좌표·처치 상태 보존은 유지한다.

아래8개 표적을 통과했다. 여러 실행에서 확인한 개별 대상을 한 명령으로 모아 기재했으며 유효 결과는 재사용했다. 크기가 줄어든 발판 여유에 맞춰 순찰 끝 기대를63→71, 몸폭과 같은 발판을84→68로 갱신했다. 적중·재시작 검사는 좌표 없는 가짜 클릭 대신 기존 J 입력을 사용하고 커서 방향은 새 조준 검사에서 담당한다.

```powershell
PY -B -m unittest tests.integration.test_basic_enemy.BasicEnemySceneTests.test_real_sprite_draws_both_directions_and_releases_texture tests.integration.test_basic_enemy.BasicEnemySceneTests.test_real_attack_sheet_hits_three_times_in_both_directions tests.integration.test_basic_enemy.BasicEnemySceneTests.test_air_attack_misses_at_apex_but_hits_once_on_descent tests.integration.test_basic_enemy.BasicEnemySceneTests.test_restart_during_attack_or_dash_clears_animation_and_keeps_textures tests.unit.test_basic_enemy.BasicEnemyTests.test_body_contact_rebounds_from_either_side_without_damage_or_crossing tests.unit.test_basic_enemy.BasicEnemyTests.test_enemy_body_blocks_teleport_but_can_be_passed_above tests.unit.test_enemy_ai.EnemyAITests.test_dust_patrol_turns_at_supported_edge_and_stays_on_floor tests.unit.test_enemy_ai.EnemyAITests.test_dust_does_not_patrol_without_space_on_its_support -v
```

기존 배치 데이터에 `scripts/build-field-encounters.py`의 `geometry(physical=False)`→`physical_geometry(rooms, data)`→`validate(...)`를 직접 실행해 축소 몸통·순찰·접지·안전거리·탄 발사 공간 검사를 통과했다. 별도 `--check`는 재생성 결과와 저장 좌표의 불일치를 반환했다. 옛 몸통으로도 S08 콘덴서·C06 콘덴서·훈련 다이오드3개 불일치가 재현되며, 축소 몸통에서는 먼지6개도 후보 순위가 바뀐다. 현재 좌표의 기하 검사는 통과했으므로 S05의 상하 경로까지 바꾸는 재생성은 하지 않았다. 생성기와 저장 좌표의 완전한 재현 동기화는 이번 크기 변경의 완료 근거로 삼지 않는다.

축소한 먼지의 아래 베기 적중·공중 추가 점프 회복도 `PY -B -m unittest tests.integration.test_downstrike.DownstrikeTests.test_strike_restores_one_use_of_the_winding_core -v`로 통과했다. 최초 고정 절대 높이의 실패는 같은 적 상단 거리97에서 시작하도록 검사 배치를 고쳐 해결했다.

## 실제 SDL 창과 직접 화면 관찰

```powershell
PY -B -m tests.smoke.mouse_combat_smoke --output-dir docs/figures/combat-controls
PY -B -m tests.smoke.enemy_scale_smoke --output-dir docs/figures/combat-controls
PY -m tests.smoke.charge_controls_smoke --output-dir <OS 임시 폴더>/circuit-warden-042-charge-controls
PY -m tests.smoke.charge_smoke --output-dir <OS 임시 폴더>/circuit-warden-042-charge
```

모두 통과. 실제 SDL 입력으로 좌우 이동 반대쪽 검격·공중 아래 베기·R 다중 생성·개별 소비, 전하/메뉴의 정지·창 크기 변경·재시작·타이틀, 전하 연결9회·예약3회를 확인했다. 기존 전하 smoke의 회피 시작 위치는 먼지의 실제 접근 범위에 닿도록 보정했다. 먼지 크기 smoke는 고정 원점의 순찰 범위를 임의 교전 위치에 맞춰 넓혔다.

직접 관찰: [좌측 검격](../../docs/figures/combat-controls/character-mouse-left.png), [공중 아래 베기](../../docs/figures/combat-controls/character-mouse-down.png), [다중 전하](../../docs/figures/combat-controls/character-ability-charges.png), [먼지 이전 배율](../../docs/figures/combat-controls/character-enemy-size-before.png), [현재 배율](../../docs/figures/combat-controls/character-enemy-size-after.png), [흰 섬광](../../docs/figures/combat-controls/character-enemy-size-hit-left.png). 발 접지·워든과의 상대 크기·전하 구분·검광 방향을 확인했다. 이전 배율 화면은 같은 장면에서 표시 배율만1로 되돌린 비교이며 이전 충돌 판정의 재연은 아니다.

## FR-005: 문서 대응과 한계

조작·전하·적 시스템, 아트·설계·기술 구조·밀도 연구·progress·검사 안내를 현재 구현과 맞췄다. README·원본 PNG·원작 자료·배치 JSON은 수정하지 않았다. 전체 회귀는 실행하지 않았다.

전하 모듈을 처음 넓게 선택했을 때 기존 연결 표시 보간과 소프트웨어 안개 업로드 mock 검사2개가 실패했으며 HEAD에서도 같은 실패를 재현했다. 이번 전하 생성/조준과 무관한 기존 검사이므로 통과로 집계하지 않았다. 비활성 전하 클릭 검사의 기존 쿨타임 미대기는 해당 입력 변경과 직접 관련되어 수정 후 통과했다.

사용자 직접 조작감·최종 난이도, 실제 경로 통과시간·동시 공격 수는 미확인이다. 공격 조준은 기존 안정 카메라 좌표를 유지하므로 흔들림 중 중심/45도 경계 바로 근처에서 그림과 최대 흔들림 폭만큼 차이가 날 수 있다. 크기·전하 수명·쿨타임·약한 흔들림은 플레이 조정값이다.

정적 확인: 변경 Python19개 AST 분석, 새 로컬 Markdown 링크14개 존재 확인과 `git diff --check` 통과. FR-001~005는 tasks·코드·위 검증에 대응하며 새 의존성·아트 추적 추가는 없다.
