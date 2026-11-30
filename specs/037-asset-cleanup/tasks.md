# Tasks: 에셋 정리

**Input**: spec.md, plan.md 및 기준 docs
**Implementation authorization**: 사용자 요청으로 main PR 전에 정리한다.

## Phase 1: Design & Documentation Readiness

- [x] T001 기준 docs와 spec/plan, 사용자 미커밋 변경을 확인·보존한다.
- [x] T002 docs/architecture.md와 docs/progress.md에 현재 정리 기준을 반영한다.

## Phase 2: User Story 1 - 필요한 에셋 보존

- [x] T003 [US1] assets/levels의 런타임·동적 로딩·제작 입력을 조사해 FR-001 삭제 목록을 확정한다.
- [x] T004 [US1] 확정된 미사용 출력만 제거하고 출처·검증·사용자 변경을 보존한다(FR-003).

## Phase 3: User Story 2 - 역할별 이름

- [x] T005 [US2] 버전별 환경 에셋을 용도별 경로로 이동하고 호출부·제작·메타데이터 참조를 수정한다(FR-002).
- [x] T006 [US2] 이동 전후 해시, 타이틀·오프닝·네 구역 로딩/그리기와 남은 참조를 확인한다(FR-004).

## Phase 4: Documentation & Completion

- [x] T007 docs의 경로·기준 및 specs/037-asset-cleanup/verification.md를 결과와 맞춘다.
- [x] T008 spec/plan/tasks/docs/코드를 analyze/converge로 대조하고 관련 변경만 커밋한다.

## Dependencies & Execution Order

T001 → T002/T003 → T004/T005 → T006 → T007 → T008. T003의 독립 읽기 조사만 병렬 위임. 삭제와 이름 변경은 같은 통합 증분으로 검증·커밋한다.

## 후속 정리: art 전체 추적 제외

- [x] T009 FR-005/006 사용자 승인·기존 경로·Git 이력을 조사하고 파일 해시를 보존한다.
- [x] T010 게임용 파일과 현재 참조를 assets/warden/로 이전한다.
- [x] T011 art 전체 추적 해제와 공유 제외 규칙·문서 정책을 적용한다.
- [x] T012 원본/이전 파일 해시, 18종 로딩, 추적·ignore·공백을 검사하고 verification에 기록·커밋한다.
