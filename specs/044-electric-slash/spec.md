# Feature Specification: 전기 베기 v8 통합

**Created**: 2026-11-30
**Status**: Ready
**Input**: 제작 완료 electric-crescent/down v8을 실제 게임에 적용한다.
**Design approval**: 사용자 제작본 지정. 기술 배치·재생 방식은 구현 제안이다.
**Implementation authorization**: 새 채팅에 전달된 게임 통합 요청.

## Intent & Scope

지상·공중 앞 베기와 아래 베기에 지정된 v8을 표시한다. 원본 형태·청록/청색/흰색 검광과 짧은 라벤더 방전의 동기화를 보존한다. 공격 판정·피해·모션·입력·쿨타임 변경과 효과 재제작은 제외한다.

## Documentation Contract (mandatory)

| 기준 docs 문서·항목 | 현재 규칙/결정 | 제안 변경 | 승인·구현 상태 | 갱신할 문서 |
|---|---|---|---|---|
| docs/art-direction.md 전투 FX | 기존 포즈 연동 시트 | v8 두 원본 및 소켓·시계 적용 | 구현·검증 완료 | 동일 문서 |
| docs/architecture.md 캐릭터 | 포즈 대응 오버레이 | 기존 공격 시계에서 효과 구간 샘플링 | 구현·검증 완료 | 동일 문서 |
| docs/progress.md | 기존 검광 | 통합·검증 상태 | 구현·검증 완료 | 동일 문서 |

게임 설계와 systems의 실제 공격 규칙은 변경하지 않는다. basic-enemy의 이전 검광 외곽 설명만 현재 자산 기준으로 정정한다.

## User Scenarios & Testing (mandatory)

### User Story 1 - 방향에 맞는 전기 베기 (Priority: P1)

**Why this priority**: 제작 완료한 외형을 실제 공격에서 볼 수 있어야 한다.
**Independent Test**: 실제 SDL에서 지상·공중 좌우와 아래 베기를 실행·관찰한다.

**Acceptance Scenarios**:
1. **Given** 지상 또는 공중, **When** 좌우 앞 베기, **Then** 검 앞에 가로 v8이 한 번 재생된다.
2. **Given** 공중, **When** 아래 베기, **Then** 발밑에 전용 v8이 재생된다.
3. **Given** 효과 재생 중, **When** 공격 회복·아래 적중·재공격·피격·대시·순간이동, **Then** 효과는 기존 공격 시간 안에서 끝나고 취소 또는 새 공격에는 오래된 효과가 남거나 겹치지 않는다.

### Edge Cases

큰 dt, 연속 공격, 좌우 전환, 적중 시간 정지, 착지, 장면 자원 해제.

## Requirements (mandatory)

### Functional Requirements

- **FR-001**: 두 지정 PNG의 픽셀과 JSON 프레임 순서와 검광·방전의 상대 동기화를 보존하고 재생 시간은 기존 공격에 맞춘다.
- **FR-002**: 좌우 반전과 방향별 위치·배율을 맞추고 첫 가시 프레임을 유효타 시작에 맞춘다.
- **FR-003**: 공격 상태에 묶인 한 번 재생·정상 종료·새 공격 대체·취소를 처리하며 기존 공격 규칙을 유지한다.

### Constraints

Python + Pico2D 및 기존 자산 저장소를 사용한다. art 원본은 삭제·Git 추가하지 않는다.

## Success Criteria (mandatory)

- **SC-001**: 원본 네 파일의 해시 일치와 프레임별 좌표·duration 일치를 확인한다.
- **SC-002**: 세 공격의 양방향 SDL 화면과 재생/취소 표적 검사를 통과한다.
- **SC-DOC**: docs·명세·검증 기록을 동기화한다.

## Assumptions & Open Decisions

사용자 후속 정정: 게임을 효과에 맞추지 않고 효과를 게임에 맞춘다. 원본 JSON은 33ms×19이지만 기존 준비·타격·복귀 시간에 효과만 재매핑한다. 모션·타격·쿨타임·판정은 보존한다. 최종 사용자 미술 선호는 직접 확인 전까지 미확인이다.
