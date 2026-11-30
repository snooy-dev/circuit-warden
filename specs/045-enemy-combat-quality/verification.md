# Verification: 적 전투 품질 개선

**상태**: 전투·전 종 2×2 hibit·무외곽선 동작 및 최신 main 통합 검증 완료. 사용자 직접 체감은 미확인.

## 평가·연구

- `.\.venv\Scripts\python.exe -m tests.smoke.enemy_sizes_smoke --output art/combat-quality/before`: 실제 Windows SDL 일반5종·보스4상황, 총9상황의 상태·지형 검사 통과. [수정 전](../../docs/figures/enemy-combat-quality/before.jpg)을 직접 확인했다.
- 설치된 Hollow Knight의 일반 적7종 이상·주요 보스10계열과 웹 고유48개 원문을 대조했다. [전 종 평가·출처·개선 지표](../../docs/research/enemy-combat-quality.md). 정적 타이머와 실제 실행 시간은 구분하며 원작 전 보스를 직접 조작한 검증은 아니다.

## 자동 규칙 검사

- `.\.venv\Scripts\python.exe -m unittest tests.unit.test_enemy_effects tests.unit.test_combat_feedback tests.unit.test_enemy_combat_quality`: 18개 통과. 방향·고정 목표·발사 순서·시간 경계·파동 벽 정리·취소·과부하·카메라 감쇠·공중 처치 위치를 확인했다.
- `.\.venv\Scripts\python.exe -m tests.integration.test_power_supply_boss`: 8개 통과.
- 일반 배치71개·보스1개의 몸통과 지지면 기하 검사 통과.
- 변경에 영향받는 기존 묶음117개 중114개 통과. 기존3개 기대값 불일치는 동일 main 작업 사본에서도 각각 재현했다: `BasicEnemyTests.test_direction_and_strict_contact_edges`(몸통 상단70/90), `EnemyChargeTests.test_enemy_entering_after_sword_active_window_is_not_hit`(기존 검격 경계), `EnemyFeedbackTests.test_white_flash_preserves_frame_position_size_flip_and_sprite_opacity`(팬 표시2/3배). 해당 범위를 고치는 회귀 작업은 이번에 선택하지 않았으며 새 실패로 숨기지 않는다. 전체 회귀는 실행하지 않았다.
- 효과30종의 베이크 경계·파일 해시 일치, 같은 입력으로 재베이크한 SHA 일치를 확인했다. 제작 경로는 pixelfx 기반이며 라이선스와 출처를 자산에 보존했다.

## 실제 SDL 화면·입력

게임 Python과 SDL 창에서 자동 키 입력 후 렌더러의 실제 화면을 저장했다. 합성 프리뷰와 구분한다.

- `-m tests.smoke.enemy_combat_quality_smoke --output art/combat-quality/after-play/1280`: 일반5종×좌우10, 보스4공격×좌우8, 자연 선택 통합1, 총19상황 통과. 첫 실행의 일부 결과를 보완 실행했으며 최종 JSON에는11행, PNG90장이 남는다. 합산 근거는 실행 stdout와 각 캡처다.
- 같은 명령의 `--width 1024 --output art/combat-quality/after-play/1024`: 최종19행과 PNG99장 보존. 일반 적은 훈련·전원·냉각·저장 지역에서 확인했다.
- 격리된18상황은 시작 위치·공격을 지정하고 실제 이동·점프·검 키를 입력했다. 모두 체력5/5로 회피하고 회복/경직 중 반격에 성공했다. 통합 보스전은 실제 패턴 선택으로 HP24→0, 과부하·경직·처치·출구를2440프레임에 완료했다. 두 크기 모두 체력5/5다. 자동 입력의 성공이 초보 난도나 재미를 확정하지 않는다.
- `-m tests.smoke.power_supply_smoke --encounters-only`와 `--boss-only`: 기존 전원 구역 만남·보스 처치·출력 도달 통과. 검 예약 입력은 피격 회복보다 예약 수명이 짧은 조건에 맞춰 후반으로 조정했다.
- `-m tests.smoke.enemy_sizes_smoke --output art/combat-quality/fx-sdl`: 기존240프레임에서는 늘어난 사격의 회복이 시간 밖이었다. 360프레임 보완 실행에서 사격 준비·발사·회복까지 확인했다. 타이밍 실패와 화면 결함을 혼동하지 않는다.
- `-m tests.smoke.enemy_combat_quality_smoke --width 1024 --case surge --output art/combat-quality/after-play/1024-warden-layer`: 좌우152프레임·체력5/5·반격 통과. 보스 본체를 워든 뒤에 그려 팔에 가리던 얼굴·몸통·발이 보이고 앞쪽 전하·파동은 유지됨을 직접 확인했다. 사체의 후면 먼지→본체→앞 방전 순서는 자동 확인했고, 수정 후 사체 겹침은 별도 재촬영하지 않았다.

## 문서 대응·검증 범위

FR-001/002는 전 종 전후 평가·참고 분석, FR-003~006은 종류별 준비·효과·난도와 보스4공격·과부하·붕괴, FR-007은 취소·출구·기존 규칙 보존으로 대응한다. 현재 규칙은 basic-enemy, 미술 기준은 art-direction, 구조는 architecture, 의도는 game-design에 반영했다.

후속 모션의 런타임 연결과 최신 origin/main의 HUD 통합을 아래와 같이 확인했다. 사용자 직접 미술 선호·조작감·지속 난도 평가는 별도 미확인이다.

### 연사 모션 후속 검사

- 실제 발사 수와 상태 시계로 코일·보스의 반동 클립을 다시 시작한다. 첫 탄에 맞아 취소되어도 반동은 정착까지 이어지고 후속 반동을 만들지 않는다.
- `EnemyCombatQualityTests.test_each_fired_round_restarts_body_pose_and_settles_between_shots` 및 취소 후 정착 표적 검사: 2개 통과. 실제 manifest의 코일2→3→0, 보스7→6→0 자세를 1회/7회 분할 시간에서 대조했다.
- `-m tests.smoke.enemy_combat_quality_smoke --width 1024 --output art/combat-quality/after-play/1024-volley-motion --case coil_sentry --case shot`: 좌우4상황 모두 체력5/5·회복 반격 통과. 실발사별 시작·중간·정착30 PNG를 직접 확인했다.

### 최신 main 통합

- 2026-11-30 `git fetch origin main`으로 `a00713d`의 회로형 HUD·전하 재고 개선을 확인하고 `git merge --no-commit origin/main`으로 통합했다. progress의 두 진행 항목을 모두 보존했다. 전투 코드의 자동 병합 후 보스 이벤트·처치·HUD 시계가 함께 유지됨을 확인했다.
- `-m unittest tests.integration.test_power_supply_boss tests.unit.test_enemy_combat_quality`: 18개 통과.
- `-m tests.smoke.enemy_combat_quality_smoke --width 1024 --case battle --output art/combat-quality/after-main`: 최신 HUD와 보스4공격·과부하·처치·출구2440프레임, 체력5/5 통과.

### 모션의 런타임 연결

- 새 시트도 기존 표시 크기·공통 피벗·공격 시간을 유지한다. `CLIP_STATES`는 보스 케이블/사격 전용 회복 그림을 기존 recover 규칙에 대응시킨다. 다이오드는 조기 착지부터 회복 프레임을 읽고 charge→recover 경계에서 재시작하지 않는다. 생성 자체의 반복 기록은 이 문서에 추가하지 않는다.
- 실제 1024 SDL 케이블 좌우 각97프레임: 워든5/5, 회복 반격으로 보스24→23. 총38개 동작 표본과 무반격 회수9표본을 직접 확인해 발·몸체가 고정되고 팔이 아래 호선을 따라 복귀함을 확인했다. 케이블의 활성 두 자세는 원본과 같아 효과 소켓을 유지한다.
- 보스 케이블/사격/착지 종료가 각각 지정한 회복 클립으로 이어지는 표적1개(내부3사례)를 통과했다.

- 다이오드 실제 1024 SDL 좌우 각108프레임: 워든5/5·적3→2 반격 통과. 별도 좌우·낮은 천장 각129 업데이트와43화면으로 전체 모션을 확인했다. 상승 중 천장 충돌은 압축 자세로 바꾸며 지형과 외형이 겹치던 컷을 해결했다. 수정 전후129개 좌표·상태·시계·체력·착지 기록은 동일하다. 실제58프레임에 접지하며,82→83프레임 charge→recover에서 회복 자세가 되감기지 않는다. [실제 SDL 재생](../../docs/figures/enemy-combat-quality/diode-sdl.gif).
- 최종 선택 자동 검사: `-m unittest tests.unit.test_enemy_combat_quality tests.unit.test_enemy_effects tests.unit.test_combat_feedback tests.integration.test_power_supply_boss` 29개, `-m unittest tests.unit.test_diode_motion tests.unit.test_field_enemy_behaviors` 13개 통과. 각 실행 후 관련 동작에 변화가 없는 결과는 재사용했다.
- 새 모션 두 PNG는 이진 알파·셀 여백·피격 마스크 알파의 완전 일치를 검사했다. [전 종 실제 화면](../../docs/figures/enemy-combat-quality/after.jpg)과 [보스 회수](../../docs/figures/enemy-combat-quality/boss-recovery.jpg)를 직접 확인했다.
- `git diff --check`와 추가 문서 링크를 확인했다. 과거 문서의 추적 제외 art/ 링크는 다른 작업 사본의 로컬 자료이며 이번 변경 링크 검사에서 구분했다. README는 수정하지 않았다.


### 전 종 2×2 표시와 무외곽선 동작 통합

- FR-008에 대응해 전 종 `DRAW_SCALE=2`, 몸체·피격 마스크의 공통 피벗과 정확한 크기를 적용했다. 비정수 몸체 신축·회전과 사체 회전을 제거하고 자세 프레임으로 움직임을 표현한다. 효과30종은 기존 월드 범위에 2단위 픽셀로 다시 그렸다. 기존 공격·충돌·도약·난도 수치는 유지한다.
- 정적 자산 검사: 6종131셀, 6개 흰 피격 마스크의 알파 일치·이진 알파·승인 팔레트·클립 인덱스·피벗·파일 해시를 확인했다. 경계 잘림0. 이전 적용 크기에 가까운 정수 픽셀로 등록했으며 먼지 idle90×62, 팬96×60, 콘덴서72×102, 다이오드108×72, 코일48×76, 보스408×272 월드 단위다.
- `-m tests.smoke.enemy_combat_quality_smoke --width 1024 --case metal_dust --case cooling_fan --case leaking_capacitor --case diode_hopper --case coil_sentry --output art/combat-quality/grid2/sdl-final-field`: 일반5종 좌우10상황 회피·반격, 체력5/5. 실제 화면34표본의 2×2 블록 내부 색 불일치0. 팬 축·후류, 콘덴서 접지·방전, 다이오드 공중·착지, 코일 발사별 반동을 직접 확인했다.
- 먼지는 반격을 보류한 좌우 추가91프레임에서 예고6·돌진3·회복7·대기1자세의 연결을 확인했다. 전신 수평 떨림과 복귀 순간의 큰 튐은 관찰하지 않았다. 17자세 중3개의 가는 발끝은1논리 픽셀 떠 보이며, 해당 국소 변화와 생성 원본의 QA 경고를 구분한다.
- 보스 최종 시트의 첫 SDL9상황(4공격 좌우·자연 선택 실전)은 체력5/5, 처치·출구2440프레임으로 통과했다. 좌우 도약 최고점의 천장 여백11~12화면 픽셀, 착지·워든 전면 표시를 확인했다. 화면 관찰로 찾은 케이블 회수 첫 자세와 높은 탄의 손 위치는 아래 최종 보정 검사로 대체한다.
- 제작 반복 과정의 기록은 추가하지 않는다. 채택 자산의 제작 경로·경고는 `assets/enemies/*grid2.provenance.json`에, 검사 상세와 원본은 로컬 `art/combat-quality/grid2/`에 보존한다. 정적·자동 검사와 실제 화면 관찰은 사용자 직접 미술 선호·재미·지속 난도 평가를 대신하지 않는다.

- 최종 런타임 표적 검사: `.\.venv\Scripts\python.exe -m unittest tests.unit.test_enemy_pixel_grid tests.unit.test_enemy_effects tests.unit.test_enemy_combat_quality tests.unit.test_diode_motion tests.integration.test_power_supply_boss tests.integration.test_combat_impact tests.unit.test_field_enemy_behaviors` 54개 통과. 새 고탄/저탄 자세 선택과 연사 취소·회수 경계도 포함한다.
- `node scripts/bake-effects/enemy-quality.mjs`: 효과30종 전 프레임 경계 통과, 재실행 PNG·메타데이터 해시 동일. 보스 대체 탄의 하위 경로가 자산 로더의 basename 제약에 걸렸던 통합 실패는 동일 PNG의 별도 basename으로 수정한 뒤 위 검사와 SDL 로딩으로 재확인했다.
- 최종 보스 `--case lash --case shot` 좌우4상황은 `art/combat-quality/grid2/sdl-final-boss-refined/`에 기록했다. 회수 첫45ms는 마지막 발동 자세를 유지하며 손이 뒤로 튀지 않는다. 고탄은 팔을 들어 실제152 높이 소켓에서, 저탄은88 높이 소켓에서 발사한다. 4상황 모두 체력5/5. QA 스크립트는 허용한 합성 키만 SDL 큐에 넣었고 최종 실행에서 거른 외부 입력은0건이다. 처음 예고 중 뜻밖의 검 입력으로 중단된 실행의 원인은 확정하지 않았으며 통과 근거에 포함하지 않는다.
- 먼지의 원본 검은 외곽 잉크만 인접 재질색으로 정리한 최종본을 `--case metal_dust --width 1024 --output art/combat-quality/grid2/sdl-dust-clean`에서 재확인했다. 양방향76프레임·체력5/5, 기존 알파·내부 음영·팔레트·포즈는 동일하다.


### 최종 main 통합과 완료 확인

- 2026-11-30 최신 main `a033451`을 merge했다. 공중 전하 생성·우클릭 대상 표시·하단 구역 안내 제거를 유지했다. progress 충돌은 두 작업의 항목을 모두 보존해 해결했으며 전투와 전하 코드가 자동 병합됐다.
- `.\.venv\Scripts\python.exe -m unittest tests.integration.test_power_supply_boss tests.integration.test_charge_scene tests.unit.test_enemy_combat_quality`: 통합 영향 표적50개 통과. 변경되지 않은 다른 검사 결과는 재사용하며 전체 회귀는 실행하지 않았다.
- `.\.venv\Scripts\python.exe -m tests.smoke.enemy_combat_quality_smoke --width 1024 --case battle --output art/combat-quality/grid2/after-main`: 최신 전하·HUD와 함께 전4공격·과부하·처치·출구2440프레임, 체력5/5 통과. 실제 사격·처치 화면을 직접 확인했다.
- 마지막 먼지 외곽색과 고탄 클립을 포함한 최종6종43몸체클립의 PNG 경계·피벗·이진 알파·흰 마스크 알파·SHA를 다시 대조했다. 검사 요약은 로컬 `art/combat-quality/grid2/final-runtime-qa.json`에 보존한다.
- FR-008의 2×2 표시·외곽선 제거·생성 자세 통합은 art-direction·architecture·basic-enemy와 대응한다. 전 종 평가·진행 상태·동작 미리보기를 현행 자산으로 갱신했다. 변경된 문서의 로컬 링크와 `git diff --check`를 확인했다. 루트 README는 수정하지 않았고 기존 로컬 제작 자료는 삭제하지 않았다.


### PR 게시 전 사망·리스폰 통합

- 사용자 PR 생성·병합 승인 후 최신 main `173dceb`을 merge했다. 사망·리스폰 기능을 보존하고 progress 충돌은 두 항목을 모두 유지했다.
- `.\.venv\Scripts\python.exe -m unittest tests.integration.test_player_death tests.integration.test_power_supply_boss tests.unit.test_enemy_combat_quality`: 24개 통과.
- `.\.venv\Scripts\python.exe -m tests.smoke.enemy_combat_quality_smoke --width 1024 --case battle --output art/combat-quality/grid2/pr-final`: 전 패턴·과부하·처치·출구2441프레임, 체력5/5 통과. `git diff --check` 통과. 기존 무변경 자산·화면 검사는 재사용했다.

- PR 게시 중 추가된 main `4b4d530`의 레벨 기믹·보스 테스트·Shift 입력을 통합했다. progress는 양쪽 변경과 일반72마리 현황을 보존했고 encounter-density의 과거 배치 표현을 맞췄다. `-m unittest tests.integration.test_power_supply_boss tests.unit.test_enemy_combat_quality` 20개 통과, 같은 보스 SDL 명령의 `--output art/combat-quality/grid2/pr-level-final`은2441프레임·체력5/5·처치·출구 통과. `git diff --check` 통과.
