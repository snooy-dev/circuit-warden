# Feature Specification: 전투 타격감

**Created**: 2026-11-30
**Status**: Ready
**Input**: 할로우 나이트와 동일한 전투 타격감, 소리 제외 가능한 모든 요소. 새 워크트리 작업.
**Design approval**: 기준 작품은 사용자 확인. 수치 환산과 본 게임 외형 적용은 기술 판단.
**Implementation authorization**: 사용자 구현 요청. PR은 별도 승인.

## Intent & Scope

일반 검격·아래 베기·피격·처치의 시간, 반동, 시각 반응을 기준 작품과 비교하고 구현한다. 소리, 새 무기·주문·부적·재화 시스템은 범위 밖이다. 기존 워든·금속 적 외형과 전하 이동 규칙을 유지한다. 개체별로 다른 원작 값을 공통 상수라고 단정하지 않는다.

## Documentation Contract (mandatory)

적중·피격 규칙은 docs/systems/basic-enemy.md, 조작은 basic-gameplay.md, 시각은 docs/art-direction.md, 구현 책임은 docs/architecture.md, 현재 미결은 docs/progress.md에 반영한다. 루트 README는 변경하지 않는다.

## User Scenarios & Testing (mandatory)

### User Story 1 - 적중을 읽고 다음 행동 연결 (Priority: P1)

**Independent Test**: 좌우·공중·아래 베기, 다중 타격, 헛스윙, 벽 근처 반동.

1. **Given** 유효 검격, **When** 적에게 맞으면, **Then** 시간 변화·몸체 섬광·방향성 충격·반동이 함께 발생한다.
2. **Given** 피격 또는 치명타, **When** 결과가 확정되면, **Then** 일반 적중과 다른 강도의 반응을 표시한다.

### Edge Cases

동일 스윙 다중 적·동시 피격, 지형에 막힌 아래 베기, 사망·방 이동·재시작·메뉴 중 효과 수명, 정지 중 입력과 화면 크기 변화.

## Requirements (mandatory)

- **FR-001**: 관측 가능한 비음향 요소를 목록화하고 확인값·환산값·미확인값을 구분한다.
- **FR-002**: 적중의 시간 변화·공격자/대상 반동·몸체 섬광·접점 충격·방향성 입자를 연결한다.
- **FR-003**: 피격 및 처치를 별도 반응으로 처리하고 카메라 효과가 UI·입력 좌표를 바꾸지 않는다.
- **FR-004**: 기존 피해·장면 영속·전하·아래 베기 판정 우선순위를 보존한다.
- **FR-005**: 변경 동작의 자동 검사와 실제 SDL 화면을 확인한다. 동일성 미확인은 완료로 표현하지 않는다.

## Success Criteria (mandatory)

- **SC-001**: 모든 목록 항목에 구현·검증 결과 또는 명시적 미확인 사유가 있다.
- **SC-DOC**: 기준 문서·코드·검증 기록이 일치한다.

## Assumptions & Open Decisions

원작 월드 단위는 워든 크기에 맞춰 환산한다. 원작 개체별 반동·카메라 직렬화 설정과 실제 연출 비교는 조사 중이다.
