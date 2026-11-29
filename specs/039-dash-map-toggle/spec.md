# Feature Specification: 대시 속도와 지도 토글

**Created**: 2026-11-29
**Status**: Ready
**Implementation authorization**: 사용자의 대시 약 50% 가속·Tab 지도 토글 요청 및 대시 이동거리 유지 정정.

## User Scenarios & Testing

### User Story 1 - 빠른 대시 (Priority: P1)
거리·준비·복귀 시간은 유지하고 지상·공중 대시 이동 시간을 1/1.5로 줄여 속도를 1.5배로 시험한다. 좌우·벽 충돌·공중 체공을 확인한다.

### User Story 2 - 지도 토글 (Priority: P1)
Tab을 눌렀다 놓으면 지도가 유지되고 다음 Tab에 닫힌다. 키 자동 반복은 재토글하지 않는다. 기존 포커스 상실·최소화·재시작 닫기를 유지한다.

## Functional Requirements

- **FR-001** 기존 거리 166을 약133ms 동안 이동해 기존 대비 1.5배 속도를 적용한다. 준비·복귀·전투·공중 횟수 규칙은 유지한다.
- **FR-002** 기존 전원 구역 지도를 Tab 새 입력으로 토글하고 KEYUP에서는 유지한다.
- **FR-003** 기존 입력 정리와 재시작 동작을 유지한다.

## Documentation Contract

기준은 docs/systems/basic-gameplay.md, docs/game-design.md, docs/architecture.md이며 현재 규칙과 docs/progress.md를 갱신한다. README와 아트 자산은 변경 대상이 아니다.

## Success Criteria

- **SC-001** 좌우 대시 거리 166과 공중 이동 시간 약133ms를 확인한다.
- **SC-002** 실제 SDL 입력으로 지도 열림·유지·닫힘과 반복 억제를 확인한다.
- **SC-DOC** 코드·현재 문서·검증 기록을 일치시킨다.
