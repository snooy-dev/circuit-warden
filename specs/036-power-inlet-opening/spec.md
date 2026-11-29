# Feature Specification: PC 점등과 전원 인렛에서 시작하는 오프닝

**Created**: 2026-11-29
**Status**: Ready
**Input**: PC 점등 → 파워서플라이 입력 단자 스파크 → 바닥의 워든 등장 → 플레이를 약 5초의 새 오프닝으로 제작한다.
**Design approval**: 사용자가 제시하고 승인한 연출 순서와 기존 입력·시작 위치 보존을 반영했다.
**Implementation authorization**: 사용자가 별도 워크트리의 구현 미리보기를 요청했다.

## Intent & Scope

New Game에서 PC 내부가 켜지고 냉각 팬이 도는 모습을 짧게 보여준다. 파워서플라이 안쪽에서 바라본 전원 플러그 인렛의 뒷단자에서 스파크가 튀고, 카메라가 아래 바닥의 워든을 보여준 뒤 조작을 넘긴다. PC는 계속 켜진 상태다. 현재 첫 방과 기존 캐릭터 시작 위치에서 플레이를 이어간다.

## Documentation Contract (mandatory)

| 기준 docs 문서·항목 | 현재 규칙/결정 | 제안 변경 | 승인·구현 상태 | 갱신할 문서 |
|---|---|---|---|---|
| [게임 설계 — 오프닝 스토리 컷신](../../docs/game-design.md#오프닝-스토리-컷신) | 팬 기동과 전선 스파크에서 시작 | PC 점등과 인렛 방전으로 교체 | 설계 승인, 구현 준비 | [game-design.md](../../docs/game-design.md) |
| [아트 기준 — 오프닝 스토리 컷신](../../docs/art-direction.md#오프닝-스토리-컷신) | 전원 구역 케이블 중심 | PC 내부 조명과 팬, PSU 안쪽의 인렛 뒤 단자 | 설계 승인, 결과 관찰 대기 | [art-direction.md](../../docs/art-direction.md) |
| [기술 구조](../../docs/architecture.md#실행과-장면-계약) | 같은 레벨에서 조작 인계 | PC 내부 장면과 기존 레벨 카메라를 연결 | 구현 후 확정 | [architecture.md](../../docs/architecture.md) |
| [진행 상태](../../docs/progress.md) | 기존 오프닝의 구현 근거 기록 | 미리보기와 검증 상태 추적 | 구현 준비 | [progress.md](../../docs/progress.md) |

## User Scenarios & Testing (mandatory)

### User Story 1 - PC 점등부터 워든 조작까지 (Priority: P1)

**Why this priority**: PC 안으로 들어왔다는 공간 정보와 워든의 시작 위치를 한 흐름에서 전달한다.
**Independent Test**: 기본 실행에서 New Game을 선택하고 자동 인계까지 관찰한다.

**Acceptance Scenarios**

1. **Given** 타이틀에서 시작할 수 있을 때, **When** New Game을 선택하면, **Then** PC 내부의 조명이 켜지고 냉각 팬이 회전하기 시작한다.
2. **Given** PC가 켜졌을 때, **When** 장면이 PSU 안쪽으로 이어지면, **Then** 인렛 뒤쪽 단자에서 스파크가 튀고 아래 바닥에 워든이 등장한다.
3. **Given** 오프닝을 끝까지 재생할 때, **When** 카메라가 플레이 구도에 도달하면, **Then** 기존 위치에 접지한 워든을 첫 방에서 바로 움직일 수 있다.

### User Story 2 - 기존 건너뛰기와 재시작 (Priority: P2)

**Why this priority**: 첫 진입 이후의 조작 흐름과 별도 훈련장 실행을 보존한다.
**Independent Test**: 오프닝 중 Escape와 Skip을 각각 사용하고 플레이 중 R과 별도 훈련장 실행을 확인한다.

**Acceptance Scenarios**

1. **Given** PC 내부 또는 인렛 장면이 재생 중일 때, **When** Escape 또는 Skip을 사용하면, **Then** 같은 레벨에서 조작이 즉시 시작된다.
2. **Given** 조작을 넘긴 직후, **When** 같은 입력 묶음에 후속 이동 입력이 들어오면, **Then** 워든이 그 입력을 받는다.
3. **Given** 전원 구역을 조작하는 중이거나 훈련장을 따로 실행할 때, **When** R을 누르거나 훈련장을 시작하면, **Then** R은 짧은 레벨 등장 효과만 재생하고 훈련장은 컷신 없이 시작한다.

### Edge Cases

- PC 내부 화면과 인렛 화면 양쪽에서 Skip을 사용할 수 있다. 건너뛰기 뒤의 화면에는 워든과 조작 가능한 첫 방이 표시된다.
- 창 크기가 달라져도 PC 내부 화면의 점등·회전, 인렛 스파크 발원점, Skip의 표시·클릭이 유효하다.

## Requirements (mandatory)

### Functional Requirements

- **FR-001**: New Game은 PC 내부의 점등과 냉각 팬 회전으로 시작하고, 이후에도 PC가 켜진 상태를 보여준다.
- **FR-002**: PSU 내부에서 보이는 AC 전원 인렛의 후면 단자에서 스파크가 튀고, 그 아래 기존 시작 바닥에서 워든이 등장한다.
- **FR-003**: New Game에서 플레이 제어권 인계까지 약 5초이며 기존 첫 방, 시작 위치, 바닥 충돌, 방 연결이 이어진다.
- **FR-004**: Escape와 Skip을 오프닝 중 사용할 수 있으며 조작을 인계한 뒤 들어온 같은 입력 묶음의 이벤트도 워든에게 연결된다.
- **FR-005**: 전원 구역의 R은 기존 짧은 등장을 사용하고 훈련장에는 오프닝을 표시하지 않는다.

### Constraints

- Python + Pico2D와 기존 장면·입력 구조를 사용한다.
- PC 내부 화면과 인렛에는 새 이미지 자산을 사용한다.
- 시각 연출을 제공한다. 현재 오디오 설정은 유지한다.

## Success Criteria (mandatory)

- **SC-001**: 실제 게임에서 PC 점등·팬 회전 → 인렛 뒷단자 스파크 → 바닥의 워든 등장 → 조작 가능 순서가 보이며 목표 재생 길이는 약 5초다.
- **SC-002**: Escape와 Skip으로 건너뛴 뒤 기존 시작 바닥에서 움직일 수 있고, R은 짧은 등장만 재생하며 훈련장은 바로 열린다.
- **SC-003**: 기본 창과 좁은 창에서 인렛 단자, 스파크 발원점, 워든 위치와 Skip을 확인할 수 있다.
- **SC-DOC**: 기준 docs, spec/plan/tasks, 검증 근거에서 설계 결정과 실제 구현을 추적할 수 있다.

## Assumptions & Open Decisions

약 5초는 장면별 길이가 아닌 전체 재생 목표다. 세부 타이밍과 화면 전환은 미리보기에서 조정할 수 있다. 현재 실행 환경에서 오디오가 비활성이므로 이번 시각 미리보기에서 해당 설정을 유지한다.
