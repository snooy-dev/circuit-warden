# Tasks: 전기 베기 v8

**Input**: spec.md·plan.md
**Implementation authorization**: 사용자 게임 통합 요청과 효과를 기존 게임에 맞추라는 후속 정정.

## Phase 1: Design & Documentation Readiness

- [x] T001 docs·소스·원본과 specs/044-electric-slash/spec.md·plan.md의 범위를 대조한다.
- [x] T002 docs/art-direction.md·architecture.md·progress.md에 결정과 작업 상태를 반영한다.

## Phase 2: User Story 1 - 게임 공격에 맞는 v8

- [x] T003 [US1] assets/warden-fx에 원본 두 쌍을 복사하고 game/character.py의 로더·시간 매핑·그리기를 교체한다. FR-001~003.
- [x] T004 [US1] tests/integration/test_electric_slash.py와 기존 관련 검사에서 타격 시작·양방향·종료·취소·반동을 검증한다.
- [x] T005 [US1] tests/smoke/electric_slash_smoke.py로 양방향3종 실제 SDL 화면을 검증한다.

## Phase 3: Documentation & Completion

- [x] T006 docs·specs/044-electric-slash/verification.md에 실제 결과·한계를 반영한다.
- [x] T007 spec/plan/tasks와 구현을 대조하고 관련 변경만 한국어 메시지로 커밋한다.

## Dependencies & Execution Order

T001→T002→T003→T004→T005→T006→T007. 단일 작은 구현이므로 동시 쓰기는 하지 않는다. 읽기 전용 조사는 구현과 병렬 가능하다. 한 증분에서 원본 적용·동작·검증을 완결한다.
