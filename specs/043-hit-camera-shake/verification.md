# Verification: 적중 카메라 흔들림

검증일: 2026-11-30. `PY`는 `D:/GitHub/circuit-warden/.venv/Scripts/python.exe`다. 현재 워크트리에 .venv가 없어 기존 게임 환경을 사용했다.

## 자동 검사

아래 개별 검사 6개 통과. 실패 후 수정한 항목만 재실행하고 나머지 유효 결과는 재사용했다.

```powershell
PY -B -m unittest tests.integration.test_combat_impact.CombatImpactTests.test_survivor_has_feedback_without_global_freeze tests.integration.test_combat_impact.CombatImpactTests.test_whiff_never_shakes_camera tests.integration.test_combat_impact.CombatImpactTests.test_kill_is_immediate_but_visuals_remain_and_reset_clears_them tests.integration.test_combat_impact.CombatCameraTests.test_shake_restores_camera_and_input_transform tests.unit.test_combat_feedback.ImpactClockTests.test_hit_shake_is_short_and_cannot_replace_stronger_feedback tests.integration.test_mouse_combat.MouseCombatTests.test_click_opposes_movement_and_buffer_keeps_clicked_direction -v
```

FR-001: 헛스윙 전체400ms·커서 공격의 무반응. FR-002: 일반 적중 흔들림·같은 스윙 중 재시작 없음·반동·전역 정지 없음. FR-003: 처치 반응·재시작 정리·강한 반응 우선·그리기 후 카메라/입력 좌표 보존.

첫 실행에서 기존 전투 fixture의 좌표 없는 마우스 이벤트가 현재 공격을 시작하지 못해 적중·처치2개가 실패했다. 이 검사 클래스만 J 누름/해제로 갱신했다. 첫 수정에서는 J를 떼지 않아 다음 입력 예약 검사가 실패했으며 해제 후 통과했다. 실제 게임 입력 코드는 이 문제로 수정하지 않았다.

## 실제 SDL 실행과 화면

```powershell
PY -B -m tests.smoke.combat_impact_smoke --output-dir art/verification/hit-shake
PY -B -m tests.smoke.mouse_combat_smoke --output-dir art/verification/hit-shake-whiff
```

두 실행 통과. 실제 창·SDL 입력에서 좌우 적중의160ms 프로필 및 비영점 오프셋, 아래 베기 적중 프로필, 처치·피격·좌우 헛스윙 무반응을 확인했다. 기존 smoke의 전하 확인도 함께 실행됐다. 적중 오른쪽 캡처에서 배우·지형·피격 섬광의 정상 출력을 직접 관찰했다. 정지 캡처는 흔들림의 체감 품질을 증명하지 않으며 움직임은 런타임 오프셋 검사로 구분한다. 화면은 Git 제외 로컬 art에 보존한다.

## 문서와 한계

basic-enemy·architecture·progress와042 FR-002의 후속 적용 범위를 동기화했다. 관련 문서 링크 대상 존재·git diff --check를 확인했다. 전체 회귀는 요청 범위 밖으로 실행하지 않았다. 사용자 직접 플레이에 따른 흔들림 강도·시간 선호는 미확인이다.
