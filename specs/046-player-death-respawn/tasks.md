# Tasks: 워든 사망 연출 및 리스폰

**Input**: [명세](spec.md), [계획](plan.md) 및 관련 기준 문서

**Implementation authorization**: 워든 사망 연출과 시작점 리스폰 구현 요청.

## Phase 1: Design & Documentation Readiness

- [x] T001 `spec.md`와 `plan.md`에서 승인된 복귀 지점, 초기화 범위, 구현 선택을 구분하고 `checklists/requirements.md`로 검토한다.
- [x] T002 `docs/game-design.md`와 `docs/progress.md`에 사용자가 결정한 재도전 흐름을 기록한다.

## Phase 2: User Story 1 - 사망 후 시작 지점에서 다시 조작

- [x] T003 [US1] 치명적 피해를 공통 장면에서 감지해 `game/scene.py`·`game/player_death.py`에서 워든의 방전·소멸과 암전으로 이끈다. (FR-001)
- [x] T004 [US1] 새 시작 장면과 진행을 만들고 `game/scene.py`·`game/region_scene.py`에서 사망 중 입력 차단 및 메뉴 동작을 연결한다. (FR-002, FR-003)
- [x] T005 [US1] `tests/`에서 치명적 피해·추락, 진행 초기화·입력 인계와 생존 추락·메뉴 재시작의 경계를 표적 검사한다. 실제 SDL에서 사망부터 조작 복귀까지 확인한다. (FR-001~FR-004, SC-001~SC-003)

## Phase 3: Documentation & Completion (mandatory)

- [x] T006 `docs/architecture.md`, `docs/art-direction.md`, `docs/level-room-layouts.md`, `docs/systems/`의 관련 안내를 구현과 대조한다.
- [x] T007 `verification.md`에 실행 명령·결과·미확인 사항·문서 영향을 기록한다.
- [x] T008 `docs/progress.md` 및 작업 완료 상태를 갱신하고 증거를 대조한다. (SC-DOC)
- [x] T009 확인된 증분을 관련 코드·검증·문서와 함께 커밋한다.

## Dependencies & Execution Order

T001~T002의 설계 범위로 T003~T004를 구현한다. 코드와 기준 문서는 파일 담당을 나눠 진행한다. T005 결과를 반영해 T006~T008을 완료한 뒤 T009를 진행한다.
