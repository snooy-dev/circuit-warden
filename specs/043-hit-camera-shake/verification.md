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


## 검광 범위 일치 증분

2026-11-30, FR-004. `git fetch origin` 후 차이 없음, `git merge --no-commit origin/main`은 Already up to date.

제작 환경 `D:/GitHub/circuit-warden/.local-tools/python/Scripts/python.exe`의 Pillow로 `assets/warden-fx/ground.png`, `air.png`를512×448 셀·피벗(256,272)로 분할하고 알파64 이상 외곽을 측정했다. 주 검광 F3는 지상(0,0,134,90), 공중(-2,-2,128,90). 전방 판정은 몸 중심부터 앞쪽134·높이-2~90의 공통 사각형으로 적용했다. 공중의 뒤쪽2단위는 전방 판정에 넣지 않고 앞쪽에6단위 여유를 둔다. 정밀 곡선 판정이나 매 프레임 외형 변경을 의미하지 않는다. 게임 환경에 Pillow를 추가하지 않았다. 최초 측정은 게임 환경에 Pillow가 없어 실패했고 제작 환경 사용 시 UTF-8을 명시하여 해결했다.

```powershell
PY -B -m unittest tests.integration.test_combat_impact.AttackReachTests -v
PY -B art/verification/hitboxes-expanded/probe.py
PY -B -m tests.smoke.combat_impact_smoke --output-dir art/verification/hitboxes-expanded/combat
```

자동2개 통과: 좌우×지상/공중×3거리의12사례에서 이전 재현 거리120·새 끝 안쪽166은 적중, 끝 바깥170은 빗나감. 적 피격 반동 방향·적중 쉐이크·공격당1회 피해 확인. 추가로 이전 높이 밖인 발+82의 적에게 적중한다.

실제 SDL 진단3장 생성과 기존 combat smoke 통과. 이전 실패 위치에서 HP3→2, 새 경계 안쪽 HP3→2, 바깥 HP3→3. 이전 실패 위치와 바깥 캡처를 직접 열어 노랑 검 판정·빨강 적 피격 판정·검광을 대조했다. 진단 화면·좌표 JSON·스크립트는 `art/verification/hitboxes-expanded/`에 로컬 보존하며 이전 재현 화면은 `art/verification/hitboxes/`에 보존했다. 기존 smoke의 좌우·처치·피격·아래 베기도 통과했다.

basic-enemy와 progress, 명세·계획·tasks를 동기화했다. `git diff --check` 통과. 전체 회귀는 요청하지 않아 미실행이며 사용자 직접 난이도·조작감 평가는 미확인이다. 타이밍·피해량·아래 베기는 변경하지 않았다.


## PR 준비와 최신 main 통합

사용자는 PR 생성·게시·병합을 승인했고 다른 PR과의 충돌을 주의하도록 지시했다. 열린 PR #33은 audit.py만 추가하여 파일 교집합이 없다. 최신 main의 PR #34(4cf85d6)는 전투 몸통 접촉·시간순 판정을 수정해 관련 코드가 겹쳤으므로 origin/main을 먼저 merge했다. 코드·검사는 자동 병합됐고 progress와 basic-enemy의 충돌은 양쪽 진행 항목, 새 적중 흔들림/확대 범위와 새 몸통 피해/무적 통과 규칙을 함께 보존해 해결했다.

```powershell
PY -B -m unittest tests.integration.test_combat_impact tests.unit.test_combat_feedback.ImpactClockTests.test_hit_shake_is_short_and_cannot_replace_stronger_feedback tests.integration.test_mouse_combat.MouseCombatTests.test_click_opposes_movement_and_buffer_keeps_clicked_direction -v
PY -B -m tests.smoke.combat_contact_smoke --output-dir art/verification/hitboxes-expanded/merged-contact
```

통합 표적13개와 실제 SDL smoke 통과. 양쪽 변경이 만나는 검/돌진 시간순 처리·다중 적·처치·반동·보호 통과·공격 범위·헛스윙/적중 흔들림을 확인했다. 충돌 표식 없음과 git diff --check 통과. 변경되지 않은 전체 기능 검사는 반복하지 않았다.
