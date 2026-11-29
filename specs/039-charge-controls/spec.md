# Feature Specification: 전하 활성 복구와 일시정지 메뉴

**Created**: 2026-11-29
**Status**: Ready
**Input**: 전하 활성 거리 복구, R 전하 생성, Esc 일시정지 메뉴의 재시작·설정·메인화면.
**Design approval**: 위 동작은 이번 사용자 요청이다. 메뉴 배치와 복귀 항목은 기술 선택이다.
**Implementation authorization**: 요청 범위 구현·검증·로컬 커밋. PR은 별도다.

## Intent & Scope

일반 발판 너머 전하에 접근할 수 있도록 기존 사거리를 복구하고, R로 생성하며 Esc 메뉴에서 플레이를 관리한다. 거리 수치 확대·새 아트·보상·저장 기능은 추가하지 않는다.

## Documentation Contract (mandatory)

| 기준 | 변경 | 갱신 |
|---|---|---|
| [전하](../../docs/systems/charge-teleport.md) | 일반 발판 경로 허용·R 생성 | 동일 문서 |
| [기본 조작](../../docs/systems/basic-gameplay.md), [기본 적](../../docs/systems/basic-enemy.md) | Esc 메뉴 재시작 | 동일 문서 |
| [기술 구조](../../docs/architecture.md), [진행](../../docs/progress.md) | 정지·입력·설정 공유·검증 | 동일 문서 |

## User Scenarios & Testing (mandatory)

### User Story 1 - 전하에 도달하기 (Priority: P1)

**Independent Test**: FAN INTAKE 발판 위 전하를 바닥에서 활성화하고 사용한다. 커서에 R로 생성한다.
1. **Given** 같은 방의 사거리 안 전하, **When** 중간 일반 발판이 있을 때, **Then** 유효한 도착점이면 활성화하고 이동한다.
2. **Given** 생성 가능한 커서 위치, **When** R을 새로 누르면, **Then** 기존 행동을 유지하며 전하 하나를 생성한다.

### User Story 2 - 잠시 멈추고 플레이 관리 (Priority: P1)

**Independent Test**: Esc 메뉴에서 정지·재개·재시작·설정·메인화면을 선택한다.
1. **Given** 게임 또는 오프닝 진행 중, **When** Esc를 누르면, **Then** 시간이 멈추고 메뉴가 나타난다.
2. **Given** 일시정지 메뉴, **When** 재시작을 고르면, **Then** 기존 전투 재시작 규칙으로 복귀한다.
3. **Given** 메뉴, **When** 설정 또는 메인화면을 고르면, **Then** 화면 설정을 변경하거나 타이틀로 돌아간다.

### Edge Cases

사망 중 메뉴, 키 유지·선입력 정리, 반복 키, 화면 크기 변경, 공중·연결 효과 진행 중 정지, 방·격벽·닫힌 셔터 및 도착점 지형·적 겹침을 구분한다.

## Requirements (mandatory)

- **FR-001**: 기본/강화 사거리는 전하 문서 값을 유지하며 일반 내부 발판은 경로를 막지 않는다. 방 경계·격벽·잠금 및 도착점 충돌은 유지한다.
- **FR-002**: R로 커서 위치에 기존 생성 제한을 적용한다. R은 전투를 재시작하지 않는다.
- **FR-003**: Esc 메뉴 동안 월드·전투·오프닝·재사용 시간이 진행되지 않으며 재개 시 입력이 남지 않는다.
- **FR-004**: 메뉴에 재개·재시작·설정·메인화면을 제공하고 키보드와 마우스로 선택한다. 사망과 후반 구역에도 적용한다.
- **FR-005**: 기존 화면 설정을 공유하고 창 크기·전체화면 변경 및 타이틀 복귀 시 자원을 정리한다.

### Constraints

Python + Pico2D와 기존 UI·아트를 재사용한다. 전체 회귀는 요청 범위가 아니다.

## Success Criteria (mandatory)

- **SC-001**: FAN INTAKE의 120~299 거리 접근·소비, R 생성과 반복 억제가 확인된다.
- **SC-002**: Esc 정지/복귀·메뉴의 세 기능이 실제 창 입력과 표적 검사에서 동작한다.
- **SC-DOC**: docs·명세·계획·작업·검증이 일치한다.

## Assumptions & Open Decisions

재개 항목을 추가하고 메뉴 순서를 Resume, Restart, Settings, Main Menu로 둔다. 기존 영문 UI 표현을 따른다. 최종 조작감은 사용자 플레이로 확인한다.
