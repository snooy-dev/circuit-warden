# 전투 타격감 검증

검증일: 2026-11-30. 브랜치 `feature/combat-impact`. 소리 변경 없음.

## 결과

- FR-001: [비교 기준](reference.md)에 배포본 확인값·키 환산·미확인을 구분했다.
- FR-002: 검격20~100ms·재공격410ms, 자기/대상 반동, 흰 윤곽, 방향성 충격·파편을 연결했다.
- FR-003: 일반 적중은 전역 정지 없음. 처치·피격의 서로 다른 시간 곡선, 사체 분리, UI·입력에 영향을 주지 않는 흔들림을 확인했다.
- FR-004: 같은 스윙 중복·지형 차단·아래 베기 우선순위·보스 셔터·방 왕복·전하 취소·메뉴를 표적 검사했다. 긴 프레임에서 먼저 맞은 돌진보다 나중 검을 먼저 확정하던 문제를 접촉 시각 비교로 수정했다.
- FR-005: 자동 검사와 실제 SDL 창의 결과를 아래에 구분한다.

## 자동 검사

실행 위치는 새 워크트리 루트. 게임 Python은 기존 `D:/GitHub/circuit-warden/.venv/Scripts/python.exe`다. 새 런타임 의존성은 없다. 아래의 `python` 표기는 이 절대 경로 실행을 뜻한다.

| 실제 명령 또는 선택 대상 | 결과 |
|---|---|
| `python -m unittest tests.unit.test_combat_feedback -q` | 시간 적분 분할·강한 사건 우선2개 통과 |
| `python -m unittest tests.unit.test_impact_effects -v` | 4방향 입자·사체·소멸4개 통과 |
| `python -m unittest tests.unit.test_enemy_flash -v` | 흰 윤곽·재적중·비행/고정체·하향 지형4개 통과 |
| `python -B -m unittest tests.unit.test_attack_recoil -q` | 자기 반동·피해·상승 유지·예약·정지9개 통과 |
| `python -m unittest tests.integration.test_combat_impact -v` 및 추가된 개별 검사 | 일반/처치/사망·시간 분할·피격 종료·입력 좌표6개 통과 |
| `python -m unittest tests.integration.test_downstrike -q` | 첫 적중·지형·공중 행동 회복9개 통과 |
| `python -m unittest tests.integration.test_power_supply_boss.PowerSupplyBossTests.test_gate_requires_both_relay_and_boss_and_resets tests.integration.test_region_encounters.RegionEncounterTests.test_dead_and_wounded_enemies_survive_room_round_trip_and_reset -q` | 즉시 처치·방 체력 저장·리셋2개 통과 |
| `python -m unittest tests.integration.test_pause_menu.PauseMenuTests.test_pause_freezes_combat_and_discards_held_and_queued_input -q` | 메뉴 정지와 입력 정리 통과 |

기존 기대값을 새 계약에 맞춰 고친 표적 검사도 수행했다. `tests.unit.test_character.CharacterTests`의 공중 공격2개·첫 프레임/방향/대시 연결3개, `tests.integration.test_character_scene.CharacterSceneTests`의 자산 수명·대시 후 예약·이동 검격3개, `tests.integration.test_basic_enemy.BasicEnemySceneTests`의 좌우3타·공중 적중·예약 전하/사망·공격 취소·저위 전하5개가 통과했다. `tests.unit.test_basic_enemy`는 수정한 검격·피격·충돌 경계27개를 명시적으로 선택해 통과했다. 전체 회귀는 요청 범위 밖이라 실행하지 않았다.

초기 실패는 옛125~250ms 판정/45ms 정지/8단위 밀림/750ms 보호 기대와 합성 적의 잘못된 이동 범위에 대응했다. 새 반동에서 재접근 없이3타를 기대하던 검사는 다음 타격 위치를 준비하도록 수정했다. 실제 결함인 시간 경계의 무한 반복과 선후 피격 역전은 코드에서 수정하고 경계 검사를 추가했다. 단순히 실패를 지우기 위해 피해 규칙을 완화하지 않았다.

마스크 제작 명령은 `D:/GitHub/circuit-warden/.local-tools/python/Scripts/python.exe scripts/bake-effects/build-hit-masks.py`다. 적6종·워든 피격의7장 모두 원본 알파 바이트·치수와 일치하며 흰 RGB다. `git diff --check` 통과.

기존 전투 단위 검사는 다음 대상에 `tests.unit.test_basic_enemy.` 접두사를 붙여 `python -m unittest -v <대상...>`로 실행했다.

```text
BasicEnemyTests.test_active_window_once_per_swing_and_removal
BasicEnemyTests.test_sword_hit_advances_simulation_and_accepts_input_during_recoil
BasicEnemyTests.test_miss_does_not_pause_and_restart_clears_left_hit_feedback
BasicEnemyTests.test_sword_recoil_stops_at_a_wall_and_suspends_a_charge
BasicEnemyTests.test_moving_ground_attack_stops_at_wall_without_reaching_beyond_it
BasicEnemyTests.test_sword_hits_target_reached_only_during_active_horizontal_motion
BasicEnemyTests.test_split_long_update_keeps_active_attack_snapshot
BasicEnemyTests.test_inactive_attack_and_trail_cannot_hit
EnemyChargeTests.test_sword_hits_enemy_leaving_during_active_window
EnemyChargeTests.test_buffer_split_preserves_contact_in_first_substep
EnemyChargeTests.test_enemy_entering_at_sword_window_end_is_not_hit
EnemyChargeTests.test_enemy_entering_after_sword_active_window_is_not_hit
EnemyChargeTests.test_swept_charge_hits_once_and_leaves_recovery
EnemyChargeTests.test_ground_damage_interrupts_attack_and_has_a_distinct_recovery
EnemyChargeTests.test_charge_knocks_the_player_clear_with_movement_held
EnemyChargeTests.test_air_damage_replaces_fall_with_recoil_before_resuming_air_control
EnemyChargeTests.test_air_damage_recoil_ends_before_falling_without_drift
EnemyChargeTests.test_falling_onto_a_charging_enemy_ejects_once_with_damage
EnemyChargeTests.test_dash_movement_does_not_prevent_charge_damage
EnemyChargeTests.test_damage_at_wall_lifts_without_crossing_the_wall
EnemyChargeTests.test_long_update_reaches_charge_but_height_can_avoid_it
EnemyChargeTests.test_player_protection_expires_and_dead_player_can_reset
EnemyChargeTests.test_teleport_guard_only_prevents_damage_before_contact_deadline
EnemyChargeTests.test_lethal_sword_hit_prevents_same_frame_charge_damage
EnemyChargeTests.test_approach_then_locks_charge_direction_during_windup
EnemyChargeTests.test_enemy_charge_stops_at_training_low_wall
EnemyChargeTests.test_protected_player_at_wall_clips_the_charging_enemy
```

새로 추가·수정한 로컬 문서 링크18개가 존재했다. 기존 아트 보관 링크 중 이 워크트리에 없는 로컬 제외 파일은 본 변경에서 수정하지 않았다.

## 실제 SDL 창·화면

`python -m tests.smoke.combat_impact_smoke --output-dir docs/figures/combat-impact` 통과. 실제 창에서 SDL 키 입력으로 좌우 검격과 아래 베기를 발동하고, 적 돌진 피격·처치를 확인했다. [화면8장](../../docs/figures/combat-impact/)을 직접 관찰했다. 몸체 윤곽의 섬광, 방향별 검광, 처치 사체의 분리, 피격 자세와 상승, 아래 베기 상승을 확인했다.

추가 독립 SDL 검사에서 적6종×좌우12조합의 흰 섬광이 실루엣 밖 픽셀을 바꾸지 않았고, 섬광 종료 후 원본 화면과 같았다. 일회 효과의4방향·소멸과 이미지 저장소 해제를 확인했다. 이 독립 검사와 전투 연결 검사를 구분한다.

## 문서 영향·미확인

systems/basic-enemy·basic-gameplay, architecture, art-direction, progress를 실제 동작에 맞췄다. README와 음향·레벨 구성은 변경하지 않았다.

원작을 실행해 같은 상황을 프레임별로 대조하거나 사용자가 직접 조작한 검사는 수행하지 않았다. 기존 충돌 크기·입력 예약·전하 우선순위를 유지하며 파편·사체의 모양과 소멸은 파생 표현이다. 따라서 원작과의 완전한 시각·조작감 동일성은 미확인이다. 해당 한계를 구현 완료나 자동 검사 통과로 대체하지 않는다.

## 최신 main 통합

PR 준비 시 원격 main `8e8f751`의 적 AI 변경을 보존해 전투 커밋만 `feature/combat-impact-pr`로 옮겼다. 별도 로컬 아트 커밋은 제외했다. 적 이동 상태의 클립 선택·방 이탈 초기화·피격 시 판단 초기화를 유지하고 흰 섬광과 반동을 결합했다. 지형 없는 효과 단위 fixture는 이동 한계를 명시했다.

`python -m unittest tests.integration.test_combat_impact tests.unit.test_enemy_flash tests.unit.test_field_enemy_behaviors tests.unit.test_enemy_ai -q`의38개와 `python -m tests.smoke.combat_impact_smoke --output-dir docs/figures/combat-impact`를 통과했다.
