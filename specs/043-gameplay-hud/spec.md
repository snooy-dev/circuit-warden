# Feature Specification: 전하 재고와 인게임 HUD

**Created**: 2026-11-30
**Status**: Ready
**Input**: “4번으로 실제 ui를 제작해 적용하라”
**Design approval**: 이번 대화 마지막 5안 중 4번 선택. 이전 사용자 지시의 HP 5칸·전하 3구·문자/초/게이지 제거와 전하 하나당 연속 스킬 1회가 포함된다.
**Implementation authorization**: 선택 시안을 실제 제작·적용하는 요청. 로컬 구현·검증·커밋 범위, PR은 제외.

## Intent & Scope

왼쪽 삼각 전하 3구와 오른쪽 소켓의 밝은 코어 5칸으로 남은 스킬과 체력을 즉시 읽는다. 초·키·HP 문자·쿨타임 막대와 적 체력바는 추가하지 않는다. 네 플레이 구역에 공통 적용하며 오프닝·지도에서는 숨긴다.

## Documentation Contract (mandatory)

| 기준 | 현재 | 변경 |
|---|---|---|
| docs/systems/basic-enemy.md | 체력 표시 숨김 | 플레이어 코어 표시, 적 숨김 유지 |
| docs/systems/charge-teleport.md | 단일 대기 시전 | 3회 저장·순차 회복 |
| docs/art-direction.md | HUD 미채택 | 4번 소켓형 채택 |
| docs/architecture.md | 장면별 안내 | 공통 화면 고정 HUD |
| docs/game-design.md, docs/progress.md | 이전 규칙·상태 | 채택·현재 구현 범위 |

## User Scenarios & Testing (mandatory)

### User Story 1 - 상태를 읽고 연속 사용 (Priority: P1)

**Why this priority**: UI 표시와 실제 사용 가능 횟수가 일치해야 한다.
**Independent Test**: R 연속 3회·4회 거부·한 칸 회복·피격·일시정지·장면 이동·재시작 및 두 창 크기 캡처.

**Acceptance Scenarios**:
1. **Given** 새 게임, **When** 플레이 시작, **Then** 전하 3구·체력 5칸을 표시한다.
2. **Given** 사용 가능한 전하, **When** 생성 성공, **Then** 한 구가 꺼지고 연속 재시전할 수 있다.
3. **Given** 소모 상태, **When** 회복 시간 경과, **Then** 한 구씩 켜진다.
4. **Given** 피격, **When** 체력 감소, **Then** 해당 코어가 빈 소켓으로 표시된다.

### Edge Cases

배치 불가·키 반복은 소비하지 않는다. 방/장면 이동은 재고·남은 회복 시간을 유지한다. 일시정지는 회복도 멈춘다. 사망은 임시 전하를 정리하고 재시작은 재고3·기존 장면의 초기 체력을 복원한다. 출력/냉각 장면의 초기 체력은 기존 규칙대로 진입 체력이며 이번 변경으로 회복 규칙을 바꾸지 않는다.

## Requirements (mandatory)

- **FR-001**: 채택 4번의 삼각 전하와 U형 받침·코어 5칸을 화면 좌상단에 표시한다.
- **FR-002**: 밝은 전하 하나는 사용 가능 횟수 하나이며 최대 3회다.
- **FR-003**: 체력·재고 변화, 정지·이동·재시작을 실제 상태와 일치시킨다.
- **FR-004**: 두 창 크기에서 픽셀 선명도·가독성·안내/메뉴 비가림을 확인한다.

### Constraints

Python + Pico2D 유지. 런타임 추가 의존성 없음. 사용자 변경·README·art 보존.

## Success Criteria (mandatory)

- **SC-001**: 3회 연속 사용 후 거부하고 한 회복 구간마다 정확히 1회가 돌아온다.
- **SC-002**: 네 플레이 구역·1280×720/1024×720에서 체력과 재고를 동일하게 표시한다.
- **SC-DOC**: 현재 docs·구현·검증 근거가 일치한다.

## Assumptions & Open Decisions

기술 기본값은 기존 8초를 한 칸 순차 회복에 재사용한다. 성공한 재시전은 직전 임시 전하 묶음을 교체하며 회당 최대6개·수명6초를 유지한다. 최종 밸런스와 사용자 직접 미술 평가는 미확정이다.
