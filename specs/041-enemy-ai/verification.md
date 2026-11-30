# 일반 적 AI 검증

갱신일: 2026-11-30. 상태: 구현·자동 검사·실제 SDL 창 검증 완료.

## 자동 검사

새 기능 16개와 직접 영향을 받는 기존 22개, 총 38개가 통과했다. 전체 회귀는 요청 범위 밖으로 실행하지 않았다.

| 요구사항 | 검사와 결과 |
|---|---|
| FR-001~003 / SC-001 | 5종의 벽 차폐·개방, 코일 수평 발사선, 팬의 목표 방향 여유, 방향성 공격 잠금을 확인했다. |
| FR-004~005 / SC-002 | 먼지의 연결 바닥·지정 순찰 끝·방향 전환·현재 목표 재평가·원점 귀환, 훈련/미지정 구간의 대기를 확인했다. |
| FR-006~007 / SC-003 | 방 이탈 중 공격·회전·반동 정리와 체력 보존, 피격·치명타 우선순위, 다이오드 착지·귀환, 보스 케이블 방향을 확인했다. |
| FR-007 | 순찰·감지 거리 진입·차폐 대기·이동 중 시야 변화·귀환 벽 접촉의 긴 갱신과 분할 갱신에서 상태·좌표·타이머·공격 ID가 일치했다. |

실행 위치는 새 작업트리 루트다. 사용한 게임 Python과 실제 실행 대상은 다음과 같다. 기존 21개는 한 번의 명령으로, 치명타 1개는 별도로 실행했다.

```powershell
$gamePython = 'D:/GitHub/circuit-warden/.venv/Scripts/python.exe'
& $gamePython -X utf8 -B -m unittest tests.unit.test_enemy_ai -v
& $gamePython -B -m unittest `
  tests.unit.test_basic_enemy.EnemyChargeTests.test_approach_then_locks_charge_direction_during_windup `
  tests.unit.test_basic_enemy.EnemyChargeTests.test_swept_charge_hits_once_and_leaves_recovery `
  tests.unit.test_basic_enemy.EnemyChargeTests.test_animation_starts_new_clip_at_exact_state_boundary `
  tests.unit.test_basic_enemy.EnemyChargeTests.test_long_update_reaches_charge_but_height_can_avoid_it `
  tests.unit.test_basic_enemy.BasicEnemyTests.test_sword_recoil_stops_at_a_wall_and_suspends_a_charge `
  tests.unit.test_field_enemy_behaviors.FieldEnemyBehaviorTests.test_hopper_warns_then_arcs_in_locked_direction_and_lands `
  tests.unit.test_field_enemy_behaviors.FieldEnemyBehaviorTests.test_hopper_sweeps_thin_wall_and_ceiling_without_crossing `
  tests.unit.test_field_enemy_behaviors.FieldEnemyBehaviorTests.test_hopper_stays_on_connected_original_platform_and_returns_home `
  tests.unit.test_field_enemy_behaviors.FieldEnemyBehaviorTests.test_hopper_falls_off_raised_landing_when_returning_home `
  tests.unit.test_field_enemy_behaviors.FieldEnemyBehaviorTests.test_sentry_warns_then_emits_one_horizontal_bolt_with_harmless_body `
  tests.unit.test_field_enemy_behaviors.FieldEnemyBehaviorTests.test_sentry_bolt_sweeps_wall_and_is_not_respawned_during_same_charge `
  tests.unit.test_field_enemy_behaviors.FieldEnemyBehaviorTests.test_leaving_room_clears_attack_and_return_requires_a_new_warning `
  tests.unit.test_field_enemy_behaviors.FieldEnemyBehaviorTests.test_large_update_matches_split_updates_across_multiple_attack_cycles `
  tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_fan_warns_then_crosses_fixed_lane_in_both_directions `
  tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_dust_returns_to_its_spawn_when_player_is_above_detection `
  tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_dust_waits_for_actual_windup_range_at_lane_edge `
  tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_leaving_room_ends_attack_and_return_requires_new_windup `
  tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_capacitor_discharges_outside_its_body_after_windup `
  tests.integration.test_region_encounters.RegionEncounterTests.test_dead_and_wounded_enemies_survive_room_round_trip_and_reset `
  tests.integration.test_region_encounters.RegionEncounterTests.test_scene_return_restores_encounters_without_overwriting_entry_room `
  tests.integration.test_power_supply_boss.PowerSupplyBossTests.test_lash_warns_and_only_damages_its_locked_side
& $gamePython -B -m unittest tests.unit.test_basic_enemy.EnemyChargeTests.test_lethal_sword_hit_prevents_same_frame_charge_damage -q
```

최종 새 검사 16개, 기존 21개, 치명타 1개 모두 종료 코드 0이다. 초기 실패는 수정 후 해당 검사를 다시 확인했다. 기존 main에서도 실패한 시험 배치의 수평 한계와 팬의 이동 거리 기대값은 실제 규칙에 맞게 고쳤다. 도약·탄환의 활성 중 벽 충돌 검사는 예고 이후에 벽을 추가하고, 처음부터 가려진 대상의 공격 보류는 새 시야 검사로 분리했다. 생성한 적의 속도·공격 시간·피해·체력 및 배치 JSON은 바꾸지 않았다.

## 실제 SDL 창

Windows SDL 드라이버와 표시 창을 확인한 뒤 실제 전원 구역의 자산·지형·일반 적 5종을 사용했다. 워든 위치와 검사 벽을 제어하며 차폐, 예고 중 반대편 이동, 방 왕복, 새 예고, 활성, 회복을 확인했다. 먼지는 같은 방의 워든을 감지 범위 밖에 두어 자연스럽게 순찰 구간 끝에서 정지·방향 전환하고 반대쪽으로 이동하는 것을 확인했다. 총 27장 캡처와 모든 단언을 통과했다. [27장 화면 모음](../../docs/figures/enemy-ai/overview.jpg), [순찰 끝 정지](../../docs/figures/enemy-ai/metal_dust-patrol-turn.jpg), [반대 방향 이동](../../docs/figures/enemy-ai/metal_dust-patrol-resumed.jpg)을 직접 열어 적 상태·방향·표시를 관찰했다.

```powershell
$aiSmokeOutput = Join-Path $env:TEMP 'circuit-warden-enemy-ai-patrol'
& $gamePython -X utf8 -B -m tests.smoke.enemy_ai_smoke --output $aiSmokeOutput
```

이 검사는 적을 직접 갱신하는 제어된 실제 창 검사다. 플레이어 수동 입력·피해를 포함한 연속 플레이를 의미하지 않는다. 피해와 몸통 반동은 위 표적 전투 검사에서 확인했다. 실제 단차 이탈 방지는 합성 단위 검사, 표시 창에서는 설정한 순찰 구간 끝의 정지·반전을 구분해 확인했다.

## 문서 영향과 남은 확인

기본 적 전투가 현재 규칙을, 기술 구조가 시야·상태/클립 매핑·1/120초 판단 잔여 시간 처리를 소유한다. 진행 상태와 이 명세·계획·작업을 함께 갱신한다. tests/README.md에는 새 검사의 선택 경로를 추가했다. 루트 README·게임 설계·아트·의존성·배치는 그대로다.

사용자 직접 난이도·조작감, 전체 게임 연속 플레이는 미확인이다. 명세 7개 요구사항·4개 성공 기준·작업 13개와 코드·검증을 대조했고 미구현 필수 작업은 없다. 문서 링크와 Git 공백 검사도 통과했다. 게임 입력·자산이 바뀌지 않은 기존 검사는 위 표적 범위 이외에 반복 실행하지 않았다.
