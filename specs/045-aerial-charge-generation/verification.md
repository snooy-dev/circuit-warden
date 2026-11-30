# Verification: 공중 전하 생성

2026-11-30. 구현과 선택한 필수 검사를 완료했다. 영역 이펙트는 [제안](effect-proposal.md)만 작성했으며 게임 미적용이다.

## 자동 검사

현재 워크트리에 .venv가 없어 기존 게임 환경을 명시적으로 사용했다. 엔진·의존성 변경 없음. 아래 두 명령의 서로 다른 표적 **11개 통과**. 8개는 후보 탐색 최종 수정 후 실행했고 나머지 3개의 정리·장면 인계 검사는 해당 경로 변경이 없어 앞선 통과 결과를 재사용했다.

```powershell
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest -v tests.integration.test_charge_scene.ChargeSceneTests.test_cast_prefers_upper_air_and_falls_back_below_low_ceiling tests.integration.test_charge_scene.ChargeSceneTests.test_cast_finds_three_when_preferred_candidates_block_other_slots tests.integration.test_charge_scene.ChargeSceneTests.test_skill_finds_two_clear_positions_when_near_candidate_would_block_both tests.integration.test_charge_scene.ChargeSceneTests.test_three_casts_accumulate_nine_and_recover_one_by_one tests.integration.test_charge_scene.ChargeSceneTests.test_skill_cast_preserves_air_action_and_each_charge_is_spent_once tests.integration.test_charge_scene.ChargeSceneTests.test_capacitor_extends_cast_and_selection_and_travels_to_standby tests.integration.test_charge_scene.ChargeSceneTests.test_skill_skips_blocked_or_invalid_output_and_ignores_cursor tests.integration.test_charge_scene.ChargeSceneTests.test_skill_lifetime_pause_and_restart
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest -v tests.integration.test_charge_scene.ChargeSceneTests.test_cast_prefers_upper_air_and_falls_back_below_low_ceiling tests.integration.test_charge_scene.ChargeSceneTests.test_cast_finds_three_when_preferred_candidates_block_other_slots tests.integration.test_charge_scene.ChargeSceneTests.test_skill_finds_two_clear_positions_when_near_candidate_would_block_both tests.integration.test_charge_scene.ChargeSceneTests.test_death_discards_skill_charges_and_blocks_casting tests.integration.test_charge_scene.ChargeSceneTests.test_power_room_change_discards_skill_charges_and_keeps_cooldown tests.integration.test_charge_scene.ChargeSceneTests.test_stock_and_recharge_progress_survive_region_round_trip
```

- FR-001: 좌우 전방·상단 우선, 발밑 여유, 상단 후보 제한 시 낮은 후보 사용, 두 후보/세 후보 재탐색, 콘덴서 범위 확장.
- FR-002~004: 3→6→9개·재고2→1→0·네 번째 거부·유지 키 거부, 환경/기술 전하 간격, 공중 행동 보존과 개별 소비, 실패 무소비·기존 예약/수명 유지, 시차 생성의 첫 묶음만 만료, 나중 묶음과 예약 보존, 순차 회복, 정지·재시작·사망·방 이탈·장면 인계.
- 읽기 전용 독립 검토에서 탐욕 후보 선택이 가능한 세 점을 두 점으로 줄이는 반례 2개를 확인했다. 유효 세 점 조합의 재탐색으로 수정하고 해당 회귀 검사를 추가했다. 미해결 상태 결함은 발견하지 못했다.

## 실제 SDL 창과 화면

```powershell
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m tests.smoke.aerial_charge_smoke --output-dir art/charge/aerial-runtime --width 1280
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m tests.smoke.aerial_charge_smoke --output-dir art/charge/aerial-runtime-1024 --width 1024
```

1280×720·1024×720 × 대기전원부/주 변환부/출력부/냉각부 × 지상/공중의 **16사례 통과**. 지상은 오른쪽·공중은 왼쪽 시선에서 실제 SDL R 이벤트를 사용했다. 각 사례에서 3회 생성 후 9개·배터리0, 네 번째 거부, 유효 도착·간격·이전 전하 보존, 좌클릭 1개 소비와 공중 도착을 확인했다. 각 사례의 생성 전·생성 후·도착 화면을 로컬 art에 저장했다.

최초 SDL 실행은 냉각부 진입 전 기존 layered_environment_smoke.prepare의 오래된 C03 좌표 접지 단언에서 실패했다. 해당 검사 도구를 재사용하지 않고 냉각부의 현재 정상 진입 위치 C01로 검사하도록 바꾼 뒤 두 크기의 16사례를 통과했다. 런타임 실패로 분류하지 않았다.

실제 정지 화면에서 위쪽 분산·몸통/지형 분리·빈 배터리3칸과 공중 도착을 관찰했다. [주 변환부 공중](../../docs/figures/aerial-charge-generation/power-air.png) · [좁은 창 대기전원부](../../docs/figures/aerial-charge-generation/standby-1024.png). 이 화면에는 기존 환경 전하도 포함된다.

## 문서·범위·한계

전하 시스템, architecture, progress, tests 안내와 spec/plan/tasks/analysis를 동기화했다. 기존 smoke의 수명 참조와 생성 상한도 수정했다. 루트 README·HUD 외형·아트 채택 기준은 변경하지 않았다. `git diff --check`와 추가·변경한 Markdown 링크 검사를 통과했다. 기존 progress의 로컬 art·과거 영상 링크는 이 워크트리에 원본이 없으며 이번 변경으로 생긴 누락이 아니다.

영역 연출은 FR-005의 제안 단계까지만 수행했다. 실제 사용자 조작감·장시간 연계 밸런스·모든 방의 배치 품질은 미확인이다. 표적 외 전체 회귀와 기존 종합 smoke는 범위 밖이므로 실행하지 않았다. 좁거나 막힌 화면에서는 3개 미만 생성 또는 무소비가 정상이다. 72단위 상단 우선·24단위 발밑 여유는 조정 가능한 기술값이다.
