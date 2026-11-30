# Feature Specification: 전투 조작과 교전 크기 보정

**Created**: 2026-11-30
**Status**: Ready
**Input**: 적 크기·밀도 비교, 공격 시 약한 흔들림, 마우스 공격 방향, 다중 임시 전하 기술.
**Design approval**: 좌우·공중 아래 베기는 사용자 답변. 세부 수치는 조정용 기술 가정.
**Implementation authorization**: 사용자 개발 요청. PR은 별도 승인.

## Intent & Scope

이동과 독립된 조준으로 공격하고 R 한 번으로 전투·기믹에 사용할 임시 전하를 여러 개 만든다. 기존 순간이동과 환경 전하를 재사용한다. 새 공격 모션·피해 기술·기믹은 추가하지 않는다.

## Documentation Contract (mandatory)

조작은 docs/systems/basic-gameplay.md, 전하 수명·쿨타임은 charge-teleport.md, 적 크기·밀도와 흔들림은 basic-enemy.md, 외형은 docs/art-direction.md, 구조는 docs/architecture.md에 반영한다. docs/research/encounter-density.md에 비교 결과, docs/progress.md에 현 상태를 기록한다. README는 수정하지 않는다.

## User Scenarios & Testing (mandatory)

### User Story 1 - 커서로 베고 전하로 재배치 (Priority: P1)

**Independent Test**: 이동 반대쪽 클릭, 공중 아래쪽 클릭, 전하 클릭 우선, R 생성·반복·소비·만료·정지·재시작.

1. **Given** 이동 중인 워든, **When** 반대쪽을 클릭, **Then** 이동은 유지하고 커서 쪽으로 벤다.
2. **Given** 공중 워든, **When** 수평보다 아래 방향이 우세한 점을 클릭, **Then** 아래 베기를 한다.
3. **Given** 사용 가능한 화면 공간, **When** R을 누르면, **Then** 여러 전하가 생성되고 소비 또는 수명 만료로 사라지며 쿨타임 중 재생성되지 않는다.

### Edge Cases

입력 예약의 방향 보존, 전하 클릭 우선, 무효 출력, 좁은 방, 지형·적·기존 전하 겹침, 방 이동·일시정지·사망·재시작.

## Requirements (mandatory)

- **FR-001**: 일반 적의 가시 크기와 지역 교전 밀도를 할로우 나이트 근거와 비교하고 조정한다. 측정과 제안을 구분한다.
- **FR-002**: 유효 공격 시작마다 적중 여부와 무관하게 약한 월드 카메라 흔들림을 한 번 준다. 피격·처치의 강한 반응을 덮지 않는다.
- **FR-003**: 왼쪽 클릭은 커서 기준 좌우·공중 아래 베기이며 전하 선택이 우선한다. J와 S+J는 기존 키 조작을 유지한다.
- **FR-004**: R은 커서 위치와 무관하게 현재 화면·방의 유효 위치에 최대 6개를 생성한다. 6초 수명과 8초 쿨타임은 시험값이다. 실패는 쿨타임을 소비하지 않는다.
- **FR-005**: 해당 상태 전이 자동 검사와 실제 SDL 입력·화면을 확인하고 문서·검증·커밋을 보존한다.

## Success Criteria (mandatory)

- **SC-001**: 조준·전하 수명·흔들림·크기·밀도의 관찰 결과가 요구사항에 대응한다.
- **SC-DOC**: docs·구현·검증 기록이 일치한다.

## Assumptions & Open Decisions

크기·밀도 조정은 조사 후 근거에 따라 정한다. 전하 수·수명·쿨타임과 공격 흔들림 강도는 사용자 직접 플레이로 조정할 시험값이다.
