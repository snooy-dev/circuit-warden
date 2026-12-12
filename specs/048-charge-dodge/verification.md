# Verification: 전하 회피와 방향 생성

2026-12-12 · [명세](spec.md) · [계획](plan.md) · [작업](tasks.md) · [분석](analysis.md)

## 자동 검사

FR-001~003 표적 40개 통과. 예약 보호 잔량 단언 추가 후 해당 검사와 관련 단위 검사 7개도 통과했다. 중복을 제외하면 47개다. 첫 프레임 150ms 이후 전류 99ms까지 지속 접촉을 막고 만료 후 피해를 확인했다. 조준 네 방향·편차·세 점 연속 클릭·간격·차단·배터리·셔터를 검사했다. 아홉 개 누적의 재고 검사는 공간 제약을 모의했고 실제 창에서는 구역별 공간에 따라 생성 수가 달랐다.

~~~powershell
.\.venv\Scripts\python.exe -m unittest tests.integration.test_charge_scene tests.integration.test_region_scene.RegionSceneTests.test_charge_cannot_cross_a_closed_service_shutter tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_residual_charge_is_clickable_once_per_recovery_and_cleared_on_exit tests.integration.test_basic_enemy.BasicEnemySceneTests.test_queued_teleport_runs_after_combat_and_cannot_rescue_dead_player tests.integration.test_basic_enemy.BasicEnemySceneTests.test_low_charge_enables_an_air_hit_and_immediate_cancel_to_next_charge tests.unit.test_teleport_link tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_contacts_warn_then_damage_once_and_grounding_disables_arc
.\.venv\Scripts\python.exe -m unittest tests.integration.test_charge_scene.ChargeSceneTests.test_buffered_link_expires_on_time_without_draw tests.unit.test_charge_teleport tests.unit.test_basic_enemy.EnemyChargeTests.test_charge_body_can_damage_after_teleport_guard_expires_during_contact tests.unit.test_basic_enemy.EnemyChargeTests.test_charge_contact_ending_before_protection_expires_is_not_hit
~~~

초기 탐색에서 tests.integration.test_charge_scene과 tests.integration.test_basic_enemy를 함께 실행했다. 이전 배치 규칙에 의존한 전하 검사는 새 요구에 맞춰 갱신했다. 관련 없는 test_real_sprite_draws_both_directions_and_releases_texture는 160×112 기대와 실제 64×46 차이로 실패했다. 변경 전 7ff24f25의 game 모듈을 git show로 불러와 같은 실패를 재현했다. 적 자산·해당 검사는 변경하지 않았다. 전체 회귀는 요청 범위 밖이다.

## 실제 창

~~~powershell
.\.venv\Scripts\python.exe -m tests.smoke.aerial_charge_smoke --width 1280 --output-dir .venv/charge-smoke-1280
.\.venv\Scripts\python.exe -m tests.smoke.aerial_charge_smoke --width 1024 --output-dir .venv/charge-smoke-1024
.\.venv\Scripts\python.exe -m tests.smoke.charge_controls_smoke --output-dir .venv/charge_controls_smoke
.\.venv\Scripts\python.exe -m tests.smoke.mouse_combat_smoke --output-dir .venv/mouse_combat_smoke
.\.venv\Scripts\python.exe -m tests.smoke.charge_smoke --output-dir "$env:TEMP/cw-charge-048"
~~~

냉각 구역에서 창 밖을 가리키던 검사 좌표를 창 안으로 제한한 뒤 720 높이 두 창에서 네 구역 지상·공중 16사례 통과. SDL 입력으로 R 방향·구간 거리·전하 간격·소비를 확인했다. 1024 전원 지상 캡처에서 전하 분리와 활성 밝기 차이를 관찰했다. 메뉴·마우스 전투 검사 통과. 마지막 검사는 프로젝트 내부 출력 폴더를 거부해 외부 임시 폴더로 재실행했고 순간이동 9회·예약 3회와 정리를 통과했다.

[게임 설계](../../docs/game-design.md), [조작](../../docs/systems/basic-gameplay.md), [전하](../../docs/systems/charge-teleport.md), [구조](../../docs/architecture.md), [진행 상태](../../docs/progress.md)에 반영했다. 사용자 직접 조작감과 난도 평가는 미확인이다.

## FR-004 연속 이동 중 적 접촉

수정 전 체력 1에서 첫 전류 만료 1ms 뒤 예약 실행 전에 사망했다. 수정 후 좌클릭·우클릭으로 3개를 이으며 전류 종료를 1ms·34ms 넘긴 두 프레임 모두 체력을 유지했다. 최종 만료 후 지속 접촉으로 사망하고 소모된 전하 예약도 보호를 연장하지 않았다. [전하 규칙](../../docs/systems/charge-teleport.md)·구조·진행 상태에 반영했다.

~~~powershell
.\.venv\Scripts\python.exe -m unittest tests.integration.test_charge_scene.ChargeSceneTests.test_chain_protects_enemy_contact_until_buffered_teleport tests.integration.test_charge_scene.ChargeSceneTests.test_invalid_buffer_does_not_extend_enemy_protection
.\.venv\Scripts\python.exe -m unittest tests.integration.test_charge_scene tests.integration.test_basic_enemy.BasicEnemySceneTests.test_queued_teleport_runs_after_combat_and_cannot_rescue_dead_player tests.integration.test_basic_enemy.BasicEnemySceneTests.test_low_charge_enables_an_air_hit_and_immediate_cancel_to_next_charge tests.unit.test_basic_enemy.EnemyChargeTests.test_charge_body_can_damage_after_teleport_guard_expires_during_contact tests.unit.test_basic_enemy.EnemyChargeTests.test_charge_contact_ending_before_protection_expires_is_not_hit
.\.venv\Scripts\python.exe -m tests.smoke.charge_smoke --output-dir "$env:TEMP/cw-charge-048"
~~~

재현 검사 2개는 수정 전 1개 실패에서 수정 후 모두 통과했다. 우클릭을 포함한 최종 표적 검사 37개 통과. 실제 SDL 검사는 첫 실행에서 마지막 완료·횟수 복합 단언에 실패했고 동일 명령 재실행에서 순간이동 9회·예약 3회로 통과했다. 첫 실패의 세부 원인은 미확인이다. 프레임 경계의 체력은 자동 장면 검사로 확인했고 사용자 직접 플레이와 전체 회귀는 실행하지 않았다.
