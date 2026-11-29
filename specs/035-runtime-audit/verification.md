# Verification: 플레이와 제작 도구의 경계 동작

## 플레이와 렌더링

- 아래 베기 준비 중 적 상단에 먼저 닿으면 적의 체력과 워든의 소모 자원이 유지된다. 40ms 한 번과 16ms + 24ms에서 같은 결과를 확인했다. 옆면·상단·다른 공격이 한 갱신에 겹치는 경우도 검사했다. 검이 먼저 적중하면 피해 1과 공중 행동 회복이 발생한다.
- 필터 콘덴서 획득 전에는 거리 420에서 E 생성이 거절되고, 획득 후에는 420에서 생성·선택·도착, 421에서 거절된다. 대기전원부로 건너간 뒤에도 같은 활성 경계를 확인했다. 금속 먼지가 발판 끝에서 워든과 73만큼 떨어져 있을 때는 돌진을 예고하지 않는다.
- 관련 게임 검사 136개 통과. 아래 명령은 공중·지상 검격, 대시, 피해, 전하, 방 왕복과 SDL 소프트웨어 합성을 함께 검사한다. 제작 도구 검사 3개는 별도로 실행했다. 전체 회귀는 실행하지 않았다.

```powershell
.\.venv\Scripts\python.exe -B -m unittest -q `
    tests.integration.test_downstrike tests.integration.test_basic_enemy `
    tests.integration.test_power_supply_boss tests.integration.test_power_supply_enemies `
    tests.unit.test_basic_enemy tests.unit.test_character `
    tests.unit.test_input_buffer tests.integration.test_jump_animation `
    tests.integration.test_dash_animation tests.integration.test_charge_scene.ChargeSceneTests.test_capacitor_extends_cast_and_selection_and_travels_to_standby `
    tests.integration.test_charge_scene.ChargeSceneTests.test_skill_rejects_unusable_aim_without_charging_cooldown tests.unit.test_charge_teleport.ChargeTeleportTests.test_distance_boundary_and_transition_reversal_partition `
    tests.integration.test_charge_scene.ChargeSceneTests.test_skill_cast_preserves_air_action_and_is_spent_once tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_charge_activation_requires_open_path_and_visible_destination `
    tests.integration.test_character_scene.CharacterSceneTests.test_real_asset_draw_and_fresh_scene_lifetime tests.integration.test_character_scene.CharacterSceneTests.test_software_atmosphere_preserves_mask_and_reuses_its_target `
    tests.integration.test_region_scene.RegionSceneTests.test_walk_secondary_and_standby_round_trips tests.unit.test_collision
```

- 실제 SDL 창에서 `-m tests.smoke.power_supply_smoke --visible --capacitor`로 추가 점프·귀환·콘덴서 습득을 확인했다. 별도 창에 S+J·Space 이벤트를 주입해 검 선적중 시 적 체력 3→2, 반동 속도 550과 추가 점프 재사용을 확인했다. 몸통이 먼저 닿은 경우 체력은 3이었고 공중 행동은 소모 상태였다. 첫 시도는 적이 40ms 안에 검에 닿지 않아, 적 상단과 발의 간격을 각각 60과 1로 고정해 재검사했다.
- `-m tests.smoke.layered_environment_smoke` 실제 창 검사 통과. 주 변환부·출력부·냉각부는 카메라 100단위 이동에서 층별로 42·64·88·96·100·112px 이동했다. 훈련장의 빈 전경도 확인했다. 초점 처리 전후 배우 색상 표본 6,752개가 모두 일치했다.
- `scripts/survey-levels.py tmp/runtime-audit-software --size 320 180 --areas training` 기본 SDL 소프트웨어 출력에서 14화면을 생성했다. 이전에는 첫 화면의 혼합 모드 설정이 실패했다. 훈련장 시작점의 640×360 월드 격자에서 빈 배경 합성을 건너뛰면 소프트웨어 경로의 합성 횟수는 7→3, 그리기 시간 중앙값은 66.15→58.58ms였다(준비 1프레임, 측정 7프레임). 카메라 다섯 위치의 출력 RGBA 해시가 최적화 전후 일치했다. 이 소프트웨어 환경에서 60fps에는 미달한다.

현재 규칙은 [기본 조작](../../docs/systems/basic-gameplay.md), [적 전투](../../docs/systems/basic-enemy.md), [전하 시스템](../../docs/systems/charge-teleport.md), [렌더 구조](../../docs/architecture.md#환경-레이어-출력)에 반영했다. 실제 조작감과 모든 적·보스의 수치 평가는 사용자 플레이 확인 대상이다.

## 제작 도구

- 도구 Python으로 `-m unittest`에 `tests.test_comfy_media.ComfyMediaTests`의 `test_failed_video_validation_and_crash_recovery_keep_only_verified_output`, `test_cached_result_integrity_and_existing_sprite_caller`, `test_timeout_then_resume_uses_only_existing_prompt_id`를 지정해 3개 통과. 실제 FFmpeg 9프레임 영상을 사용했다. 작업 상태 쓰기 실패, 이전 저장 순서의 완료 파일, 손상 파일과 시간초과를 검사했다. 새 GPU 생성은 실행하지 않았다.
- 도구 Python으로 `scripts/bake-power-supply-art/build.py`의 출력을 임시 디렉터리에 지정해 투명 릴레이와 PCB 원본 누락을 각각 주입했다. 두 실패에서 기존 출력 바이트가 보존됐다. 정상 입력으로 생성한 PNG 8개와 제작 정보 1개의 SHA-256은 기존 자산과 일치했다. 최종 파일 교체 도중의 OS 강제 종료는 검사하지 않았다.
- 게임 Python 별도 프로세스에서 `scripts/survey-levels.py`, `scripts/check-level-art.py`, `tests/smoke/environment_opacity_smoke.py`를 불러오기 전후의 SDL 드라이버 환경 변수와 명령행 인수가 일치했다.
