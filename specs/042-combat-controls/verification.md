# Verification: 전투 조작과 교전 크기 보정

검증일: 2026-11-30. 게임 Python은 `D:/GitHub/circuit-warden/.venv/Scripts/python.exe`다. 현재 워크트리에 .venv가 없어 기존 환경을 사용했으며 의존성은 바꾸지 않았다.

앞부분은 최초 조작·먼지 축소 증분의 기록이다. 이후 배치와 전 종 크기의 현재 결과는 마지막 **전 종 크기 적용 증분**을 우선한다.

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

## 전 종 크기 적용 증분

후속 요청 FR-006~007에 따라 일반5종·보스 모두를 유사 역할과 비교해 결정·적용했다. [종별 적용값과 원작 대비](../../docs/research/encounter-density.md#전-종의-적용-크기-결정), [프레임 측정 요약](../../docs/research/enemy-size-reference.json), [현재 몸통·공격 규칙](../../docs/systems/basic-enemy.md)을 대응시켰다. 원작의 전체 스프라이트 경계·idle 범위와 본 게임의 알파 경계를 구별하며 픽셀 크기 자체를 게임 사이에서 등치하지 않는다.

팬·콘덴서·도약형 표시 배율2→3, 보스2→4, 먼지0.8·코일2 확정 유지. 몸통과 방전·보스 케이블·착지·탄환을 함께 확대했다. 보스 탄환의 시작 겹침/지형 스윕 소멸과 실제 착지 상자에서 예고 폭을 가져오도록 했다. 최근접 필터가 새3·4배 표시에도 적용된다. 체력·시간·도약 높이·탄속은 유지한다.

일반 배치18개(팬9·도약형4·콘덴서5)를 보정하고 일반77·보스1, 방별 종류·개수·순서를 보존했다. 콘덴서 pocket·C05는 넓어진 방전을 위해 같은 방의 다른 발판으로 옮겼다. 팬11개의 가시 외곽과 왕복 경로는 지형을 통과하지 않는다. 보스 이동 한계는 런타임 `[-4550,-3300]`이며 encounters·맵과 맵 생성 원본의 좌표 변환을 일치시켰다.

### 표적 자동 검사

아래15개가 통과했다. 여러 실행의 유효 결과를 대상별 한 명령으로 모았으며, 문서 변경 때문에 반복 실행하지 않았다.

```powershell
PY -B -m unittest tests.integration.test_power_supply_boss.PowerSupplyBossTests.test_lash_warns_and_only_damages_its_locked_side tests.integration.test_power_supply_boss.PowerSupplyBossTests.test_bolt_sweeps_player_without_pushing_into_boss_body tests.integration.test_power_supply_boss.PowerSupplyBossTests.test_leap_allows_underpass_then_slam_uses_marked_low_area tests.integration.test_power_supply_boss.PowerSupplyBossTests.test_retreat_clears_projectile_and_keeps_damage tests.integration.test_power_supply_boss.PowerSupplyBossTests.test_enlarged_leap_clears_terrain_at_both_lane_ends tests.integration.test_power_supply_boss.PowerSupplyBossTests.test_enlarged_projectile_stops_at_thin_terrain tests.integration.test_power_supply_boss.PowerSupplyBossTests.test_ground_sword_does_not_hit_boss_above_its_sweep -v
PY -B -m unittest tests.unit.test_enemy_ai.EnemyAITests.test_fan_does_not_attack_away_from_target_at_the_lane_end tests.unit.test_field_enemy_behaviors.FieldEnemyBehaviorTests.test_hopper_sweeps_thin_wall_and_ceiling_without_crossing tests.unit.test_field_enemy_behaviors.FieldEnemyBehaviorTests.test_hopper_warns_then_arcs_in_locked_direction_and_lands tests.unit.test_field_enemy_behaviors.FieldEnemyBehaviorTests.test_hopper_stays_on_connected_original_platform_and_returns_home -v
PY -B -m unittest tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_capacitor_discharges_outside_its_body_after_windup tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_pulse_can_be_jumped_and_protection_consumes_its_contact tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_fan_warns_then_crosses_fixed_lane_in_both_directions tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_spawns_clear_terrain_and_controls_and_reset -v
PY -B scripts/build-field-encounters.py --validate-existing
```

초기 실행의 실패와 수정: 확대된 공격에 맞춰 근접/원거리 검사 배치를230/430으로 이동했다. 탄환 적중 후 반동 검사는 피격 정지 종료를 기다리게 했다. 도약 착지 높이의 약1e-13 부동소수점 차이는 근사 비교로 변경했다. 호퍼의 연결 발판 끝은 새 반폭39에 맞춰(-41,51)로 갱신하고 얇은 벽 검사는 실제 몸통 오른쪽 끝을 검사한다. 공중 보스에 대한 지상 검격 검사는 기존의 활성 구간 이후236ms에서56ms로 고쳐 실제 검격과 보스 하단의 높이 분리를 함께 확인했다. 수정 후 해당 검사는 모두 통과했다.

저장 배치의 기하 검사는 통과했다. 변경 후 다시 계수한39실의0/1/2/3/4마리 분포는4/7/15/12/1실,1280×720 창의 정적 기준점 최대는3, core는2로 유지된다. 생성 결과와 저장 좌표의 완전 일치인 `--check`의 앞선 기존 불일치는 해소를 주장하지 않는다. 원본 PNG와 의존성은 변경하지 않았다.

### 실제 SDL 창과 화면

```powershell
PY -B -m tests.smoke.enemy_sizes_smoke --output art/review/enemy-sizes/applied
```

일반5종, 보스 케이블·전기탄·양쪽 이동 한계의 도약/착지9상황 각180프레임을 실제 SDL 창에서 기록했다. 모든 표본의 몸통/지형 겹침이 없으며 일반 적의 예고·공격·회복과 보스 세 공격 상태가 모두 나타났다. 이후 smoke에 추가한9상황 완료·필수 상태 검사는 이 저장된 summary에 적용해 통과했다. 고정 워든과 적 갱신을 사용하므로 이 검사는 입력이나 피해 처리를 대신하지 않는다.

[전 종 실제 화면](../../docs/figures/enemy-sizes/all-species.jpg), [보스 전후·도약 정점](../../docs/figures/enemy-sizes/boss-comparison.jpg)과 케이블·탄환·착지 화면을 직접 열어 상대 크기·접지·예고·발사점을 관찰했다. 비교 그림은 같은1280×720 출력의1/2 축소 배치이며 개체별 확대를 하지 않았다. 이전 보스 화면은 앞선 검토 시점의 실제2배 표시다.

추가 가시 경계 확인: 기록된 양끝 도약84표본에서 해당 원본 프레임의 알파 경계를 피벗·4배 표시·월드 위치로 변환해 지형과 대조했다. 겹침0, 천장1252와 가시 상단의 최소 간격2월드 단위다. 이는 현재 도약 모션의 확인값으로, 향후 도약 높이·포즈 변경에 여유가 충분하다는 보장은 아니다.

### 보스 처치와 출력까지의 입력 검사

```powershell
PY -B -m tests.smoke.power_supply_smoke --boss-only
```

SDL 더미 드라이버·소프트웨어 렌더에서 종료0으로 통과했다. 전기탄·케이블·도약·착지를 모두 거쳐 검으로 보스를 처치하고 출력 단자에 도달했다. 실제 창 관찰은 위9상황이 담당하며 이 검사는 자동 키 입력·피해·처치·출구 연결을 담당한다.

기존 자동 플레이는 작은 보스 기준92~143 중심거리에서 검을 휘둘러, 새 몸통 반폭128+워든 반폭24=152와 양립하지 않았다. 변경 전 같은 명령은 워든0·보스8로 실패했다. 검사기의 접근 간격을 실제 몸통·검 상자에서, 회피 거리를 케이블·착지·탄 상자에서 계산하도록 고쳤다. 첫 전기탄을 유도하고 케이블은 뒤로 대시하며 회복 중 공격한다. 동일 코드에서 draw만 생략한 추적은17.28초에 보스0·워든2로 처치했다. 이는 무피격이나 사용자 난이도 적합성을 보증하지 않는다. 전체 레벨 경로는 실행하지 않았다.

### 문서 대응과 한계

basic-enemy의 전 종 크기표·공격 수치, art-direction의 표시 기준, encounter-density의 역할별 결정과18개 배치 영향, architecture·tests 안내·spec/plan/tasks·progress를 동기화했다. 최초 증분의 미변경 입력·전하·먼지/코일 검사는 유효 결과를 재사용한다. 전체 회귀·사용자 직접 난이도 평가는 실행하지 않았다. README와 로컬 원작 파일은 변경하지 않았다.

정적 확인: 변경 Python7개 AST, 변경 JSON3개 파싱, 추가·변경 줄의 로컬 문서 링크26개와 `git diff --check` 통과. 아트 기준의 기존 로컬 제작 링크는 이 워크트리에 원본이 없어 경로 표기로 전환하고 추적되는 출처·해시 링크는 유지했다. 필수 작업과 선택한 표적 검사를 완료했으며 FR-006~007의 코드·docs·검증을 함께 보존한다.

## PR 병합 전 최신 main 통합

PR #30 병합 직전에 main에 비네팅 변경 `82810a5`가 추가되어 병합이 거절됐다. 최신 main을 merge하고 progress의 전투·비네팅 상태 항목을 모두 보존했다. `game/scene.py`의 자동 병합은 비네팅 로딩·월드 뒤/UI 앞 합성과 기존 전투 입력·전하 경로를 함께 유지한다.

아래 두 실제 SDL 검사를 통과했다. 마우스 좌우·공중 아래 베기·전하 생성/소비, 다섯 장면의 중앙 보존·주변 감광·UI 순서·이미지 해제를 확인했다. 충돌 해결 후 공백·잔여 충돌 표지도 검사했다. 다른 전투 규칙은 변경되지 않아 앞선 결과를 재사용하고 전체 회귀는 실행하지 않았다.

```powershell
PY -B -m tests.smoke.mouse_combat_smoke --output-dir art/review/merge-vignette/mouse
PY -B -m tests.smoke.vignette_smoke --output-dir art/review/merge-vignette/vignette
```
