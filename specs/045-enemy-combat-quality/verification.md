# Verification: 적 전투 품질 개선

**상태**: 전투 구현·회피 검증 완료, 후속 모션 제작과 최신 main 통합 진행 중. 최종 완료 아님.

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

## 문서 대응·남은 확인

FR-001/002는 전 종 전후 평가·참고 분석, FR-003~006은 종류별 준비·효과·난도와 보스4공격·과부하·붕괴, FR-007은 취소·출구·기존 규칙 보존으로 대응한다. 현재 규칙은 basic-enemy, 미술 기준은 art-direction, 구조는 architecture, 의도는 game-design에 반영했다.

사용자가 추가 요청한 자연스러운 모션의 생성·실제 재생 확인, 최신 origin/main의 HUD 통합과 관련 화면 확인, 최종 문서·코드 대조가 남았다. 사용자 직접 미술 선호·조작감·지속 난도 평가는 별도 미확인이다.

### 연사 모션 후속 검사

- 실제 발사 수와 상태 시계로 코일·보스의 반동 클립을 다시 시작한다. 첫 탄에 맞아 취소되어도 반동은 정착까지 이어지고 후속 반동을 만들지 않는다.
- `EnemyCombatQualityTests.test_each_fired_round_restarts_body_pose_and_settles_between_shots` 및 취소 후 정착 표적 검사: 2개 통과. 실제 manifest의 코일2→3→0, 보스7→6→0 자세를 1회/7회 분할 시간에서 대조했다.
- `-m tests.smoke.enemy_combat_quality_smoke --width 1024 --output art/combat-quality/after-play/1024-volley-motion --case coil_sentry --case shot`: 좌우4상황 모두 체력5/5·회복 반격 통과. 실발사별 시작·중간·정착30 PNG를 직접 확인했다.

### 최신 main 통합

- 2026-11-30 `git fetch origin main`으로 `a00713d`의 회로형 HUD·전하 재고 개선을 확인하고 `git merge --no-commit origin/main`으로 통합했다. progress의 두 진행 항목을 모두 보존했다. 전투 코드의 자동 병합 후 보스 이벤트·처치·HUD 시계가 함께 유지됨을 확인했다.
- `-m unittest tests.integration.test_power_supply_boss tests.unit.test_enemy_combat_quality`: 18개 통과.
- `-m tests.smoke.enemy_combat_quality_smoke --width 1024 --case battle --output art/combat-quality/after-main`: 최신 HUD와 보스4공격·과부하·처치·출구2440프레임, 체력5/5 통과.
