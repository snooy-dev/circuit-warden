# Feature Specification: 통로 가독성과 전투 공간

**Created**: 2026-11-29
**Status**: Implemented and verified
**Input**: 통로 발광, 점프력을 고려한 발판 여유, 지역별 적 구성·밀도 조사와 새 적 제작·배치.
**Design approval**: 사용자 요청 범위로 진행하며 세부 수치는 구현 제안이다.
**Implementation authorization**: 해당 레벨·적 제작 및 런타임 적용 요청. PR 게시·병합은 별도.

## Intent & Scope

39실·구간에서 통로와 착지면을 쉽게 읽고, 적과 교전할 공간을 확보한다. 지역 규모에 맞는 전투와 휴식 구간을 배치한다. 이동 능력·진행 잠금·보스 규칙·회복 시스템은 바꾸지 않는다.

## Documentation Contract (mandatory)

| 기준 | 변경 | 갱신 문서 |
|---|---|---|
| 게임 설계·방별 배치 | 통로 빛, 점프·전투 공간 | docs/game-design.md, docs/level-room-layouts.md |
| 기본 적 전투 | 다이오드 도약형·코일 원거리형, 지역 배치 | docs/systems/basic-enemy.md |
| 아트 기준 | 신규 적의 재질·크기·색·모션 | docs/art-direction.md |
| 기술 구조 | 후반 구역의 적 생성·재방문 상태 | docs/architecture.md |
| 진행 상태 | 활성 범위·실제 결과·미확인 | docs/progress.md |

## User Scenarios & Testing (mandatory)

### User Story 1 - 통로와 다음 착지면 인식 (Priority: P1)

**Independent Test**: 각 구역의 실제 SDL 화면과 양방향 통행.

1. **Given** 열린 출구, **When** 접근, **Then** 출구 안쪽의 빛과 바닥을 함께 볼 수 있다.
2. **Given** 보행·점프 경로, **When** 정상 점프, **Then** 겹친 선반 때문에 머리가 끼거나 착지가 불가능하지 않다.

### User Story 2 - 지역별 전투 (Priority: P1)

**Independent Test**: 새 적의 예고·공격·피격과 방 왕복·재시작.

1. **Given** 지역 진입, **When** 안전한 입구를 벗어남, **Then** 지역에 맞는 서로 다른 적을 만난다.
2. **Given** 처치한 적, **When** 방 왕복, **Then** 처치 상태가 유지되며 재시작 시 초기화된다.

### Edge Cases

잠긴 출구, 수직 통로, 발판 끝, 천장·벽에 막힌 도약·탄환, 공격 예고 중 방 이탈, 다른 좌표계를 가진 방 왕복, 장면 왕복을 검사한다.

## Requirements (mandatory)

- **FR-001**: 통로 빛은 열린 방향과 착지면을 읽게 하며 벽 전체·배우를 덮지 않는다. 잠긴 통로는 구별한다.
- **FR-002**: 현행 점프와 충돌 크기를 유지하고 통과 여유·상단 착지를 확보한다.
- **FR-003**: 참고 게임의 지역별 종류와 실제 방 표본의 배치 간격을 조사하고 관측과 본 게임 제안을 구분한다.
- **FR-004**: 기존 세 종류와 다른 도약형·원거리형을 픽셀 아트로 제작하고 예고·공격·회복을 연결한다.
- **FR-005**: 구역별로 적을 배치하며 입구·보상·이동 학습 구간의 여유를 유지한다.
- **FR-006**: 방 재방문·장면 왕복에서 적 체력을 유지하며 Esc 메뉴 재시작은 해당 구역의 초기 전투 상태를 복구한다.

## Success Criteria (mandatory)

- **SC-001**: 수정 경로의 통과·점프, 실제 표시, 새 적 전투와 재방문 상태를 확인한다.
- **SC-DOC**: 기준 문서와 구현·검증이 일치한다. 사람의 플레이 평가는 자동 검사와 구분한다.

## Assumptions & Open Decisions

일반 점프 단차는 최대치보다 낮게, 통과할 선반 아래는 최소 160을 목표로 설계한다. 한 방 전체의 균일 밀도 대신 교전 구간과 빈 구간을 나눈다. 최종 난이도와 미술 선호는 사용자 직접 플레이 평가가 필요하다.
