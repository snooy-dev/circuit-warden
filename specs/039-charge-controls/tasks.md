# Tasks: 전하 활성 복구와 일시정지 메뉴

**Input**: [명세](spec.md), [계획](plan.md)
**Implementation authorization**: 사용자 요청에 따른 구현·검증·로컬 커밋.

## Phase 1: Design & Documentation Readiness

- [x] T001 Git 이력·docs·충돌 경로를 비교해 FAN INTAKE의 비활성을 재현한다.
- [x] T002 specs/039-charge-controls에 요청·기술 선택·문서 영향·표적 검사를 정리한다.

## Phase 2: User Story 1 - 전하

- [x] T003 [US1] game/power_supply_map.py의 경로 차단과 game/mode.py의 R 입력을 수정한다. FR-001·FR-002.
- [x] T004 [US1] 전하 생성·소비·반복·거리 및 tests/integration/test_power_supply_flow.py의 발판·격벽 회귀를 확인한다.

## Phase 3: User Story 2 - 메뉴

- [x] T005 [US2] game/pause_menu.py와 scene·region_scene·title에 정지·재시작·설정·메인화면을 연결한다. FR-003~005.
- [x] T006 [US2] tests/integration/test_pause_menu.py 및 실제 SDL 창에서 정지·선택·설정·전환을 확인한다.

## Phase 4: Documentation & Completion

- [x] T007 전하·기본 조작·기본 적·기술 구조와 docs/progress.md를 갱신하고 verification.md에 실제 결과·미확인을 기록한다.
- [x] T008 변경과 문서·링크·공백을 대조하고 관련 변경을 커밋한다.

## Dependencies & Execution Order

T001→T002, T003/T005는 담당 파일을 나눠 병행. T004/T006 검증 뒤 T007→T008. R과 메뉴 재시작이 같은 입력 변경에 해당하므로 함께 검증·커밋한다.
