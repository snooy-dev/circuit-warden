# Tasks: 일반 적 AI

**Input**: [명세](spec.md), [계획](plan.md), [기본 적 전투](../../docs/systems/basic-enemy.md)

**Implementation authorization**: 요청 범위의 일반 적 5종 동작과 직접 영향 경로를 구현·검증한다.

## Phase 1: Design & Documentation Readiness

- [x] T001 게임 규칙·기술 가정·미확인 범위를 `specs/041-enemy-ai/spec.md`, `specs/041-enemy-ai/plan.md`와 작업 목록에서 연결한다.
- [x] T002 설계 상태를 `docs/systems/basic-enemy.md`, `docs/architecture.md`, `docs/progress.md`에 기록한다 (SC-DOC).

## Phase 2: User Story 1 - 지형을 이용해 감지를 피하고 예고에 대응

- [x] T003 [US1] `tests/unit/test_enemy_ai.py`에서 다섯 종류의 시야, 코일 수평 차폐, 팬의 목표 방향 여유, 예고 방향 잠금을 재현한다 (FR-001, FR-002, FR-003, SC-001).
- [x] T004 [US1] `game/enemy.py`의 기존 타입별 거리·높이 판단에 몸 중심 시야를 연결하고 코일 발사 높이와 팬 몸폭 조건을 적용한다. 예고 후 방향·시간·피해를 유지한다 (FR-001, FR-002, FR-003).
- [x] T005 [US1] 새 표적 검사와 `tests/integration/test_power_supply_enemies.py`, `tests/unit/test_field_enemy_behaviors.py`의 관련 개별 검사를 수행한다. 검증된 감지 증분의 규칙과 실제 결과를 `docs/systems/basic-enemy.md`, `specs/041-enemy-ai/verification.md`에 반영하고 관련 변경을 커밋한다 (SC-001, SC-DOC).

## Phase 3: User Story 2 - 먼지의 순찰과 전환을 이용해 지나가기

- [x] T006 [US2] `tests/unit/test_enemy_ai.py`에서 유한 순찰 끝·벽 반전, 추적 중 정지 전환, 종료 시 현재 목표 재평가, 시야 상실 후 귀환, 훈련 적 대기를 재현한다 (FR-004, FR-005, SC-002).
- [x] T007 [US2] `game/enemy.py`에 먼지의 순찰·전환·귀환을 추가한다. 유한 배치 한계와 원점 높이의 연결 바닥을 적용하며 훈련 적은 감지·귀환·대기를 사용한다 (FR-004, FR-005).
- [x] T008 [US2] `tests/unit/test_enemy_ai.py`와 `tests/integration/test_power_supply_enemies.py`의 표적 검사 후 `docs/systems/basic-enemy.md`, `docs/architecture.md`, `specs/041-enemy-ai/verification.md`에 결과를 반영하고 관련 증분을 커밋한다 (SC-002, SC-DOC).

## Phase 4: User Story 3 - 개체와 전투 상태의 수명 보존

- [x] T009 [US3] `tests/unit/test_enemy_ai.py`에 방 이탈, 긴 갱신 분할, 피격·처치 회귀를 추가한다. `tests/unit/test_basic_enemy.py`의 합성 픽스처에 테스트 배치를 고정한다 (FR-006, FR-007, SC-003).
- [x] T010 [US3] `game/enemy.py`의 방 이탈 정리와 단계별 갱신을 기존 피해, 다이오드 도약·귀환과 보스의 공격 흐름에 연결한다 (FR-006, FR-007).
- [ ] T011 [US3] `tests/unit/test_basic_enemy.py`, `tests/unit/test_field_enemy_behaviors.py`, `tests/integration/test_power_supply_enemies.py`, `tests/integration/test_region_encounters.py`, `tests/integration/test_power_supply_boss.py`의 영향을 받는 개별 검사로 전투·방 왕복을 확인한다. `tests/smoke/enemy_ai_smoke.py`의 실제 SDL 장면에서 `specs/041-enemy-ai/quickstart.md`의 5종 시나리오를 관찰한다 (SC-001, SC-002, SC-003).

## Phase 5: Documentation & Completion (mandatory)

- [ ] T012 `docs/systems/basic-enemy.md`, `docs/architecture.md`를 구현 결과와 대조하고 `specs/041-enemy-ai/verification.md`에 실제 명령·결과·미실행·문서 영향 및 사용자 평가를 기록한다 (SC-DOC).
- [ ] T013 `docs/progress.md`의 활성 범위와 미확인 사항을 갱신한다. `specs/041-enemy-ai/`의 명세·계획·작업과 코드·실행 증거를 대조한 뒤 검증된 변경을 함께 커밋한다 (SC-DOC).

## Dependencies & Execution Order

T001~T002는 설계 준비다. US1은 독립적으로 차폐와 예고를 확인하며 이후 순찰과 방 수명에 같은 감지 결과를 사용한다. US2·US3의 런타임 작성은 `game/enemy.py`를 공유하므로 순서대로 통합한다. 새 테스트 작성과 검증 준비는 런타임 작성과 파일을 분리하고 실행 시 기능 동작을 연결한다. 워크트리 통합과 실행 증거 검토는 각 검증 증분에서 수행한다.
