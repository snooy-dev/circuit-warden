# Feature Specification: 미사용 에셋과 임시 이름 정리

**Created**: 2026-11-29
**Status**: Ready
**Input**: main PR·병합 전 미사용 에셋 제거 및 `*-fix.*` 같은 임시 이름 정리.
**Design approval**: 정리 목적은 사용자 요청. 구체적인 경로 분류는 기술 판단.
**Implementation authorization**: 위 요청 범위의 정리와 기존 PR·main 병합 요청.

## Intent & Scope

현재 게임과 제작에 필요 없는 배포 에셋을 제거하고 수정 차수 대신 역할로 이름을 붙인다. 외형·게임 규칙은 유지한다. 승인 원본, 검증 화면, 미커밋 사용자 변경과 라이선스는 보존한다.

## Documentation Contract (mandatory)

| 기준 docs | 현재 규칙 | 변경 | 상태 | 갱신 문서 |
|---|---|---|---|---|
| docs/art-direction.md | 승인 원화·게임용 자산 구분 | 현재 배포 경로 정리 | 요청됨 | art-direction.md |
| docs/architecture.md | Python + Pico2D 경로 로딩 | 역할별 경로와 보존 기준 | 요청됨 | architecture.md |
| docs/progress.md | main 통합 준비 | 정리·검증 결과 | 진행 | progress.md |

## User Scenarios & Testing (mandatory)

### User Story 1 - 필요한 에셋만 유지 (Priority: P1)

**Why this priority**: 삭제로 게임·제작이 깨지지 않아야 한다.
**Independent Test**: 정적 참조 및 네 구역의 실제 자산 로딩·그리기.
**Acceptance Scenarios**:
1. **Given** 교체된 배포 파일, **When** 참조를 조사해 정리하면, **Then** 게임·현재 제작에 필요한 파일이 남는다.
2. **Given** 승인 원본과 미커밋 작업, **When** 정리하면, **Then** 내용이 보존된다.

### User Story 2 - 역할로 자산 찾기 (Priority: P2)

**Why this priority**: 버전명보다 용도로 현재 파일을 식별한다.
**Independent Test**: 이름 매핑 전후 해시와 모든 호출부 대조.
**Acceptance Scenarios**:
1. **Given** 버전·수정 이름의 배포 자산, **When** 이름을 정리하면, **Then** 내용 변화 없이 새 경로로 로딩한다.

### Edge Cases

동적 이름, JSON 간접 참조, 재생성 입력, 과거 검증 링크, 같은 이름의 다른 버전, 미커밋 작업을 구별한다.

## Requirements (mandatory)

### Functional Requirements

- **FR-001**: 사용 여부는 런타임·제작 입력·문서 참조를 조사해 판단한다. 불명확한 원본은 보존한다.
- **FR-002**: 현재 배포 자산의 수정·버전 이름을 역할 이름으로 바꾸고 호출부를 함께 갱신한다.
- **FR-003**: 이동한 파일 내용과 미커밋 사용자 변경, 승인·검증 자료를 보존한다.
- **FR-004**: 삭제·이동 뒤 실제 게임 에셋을 로드하고 정리 근거·미확인 범위를 기록한다.

### Constraints

Python + Pico2D 유지. README·게임 규칙·이미지 픽셀 변경 없음. 과거 제작·검증 자료의 버전 이름은 비교 식별자로 보존한다.

## Success Criteria (mandatory)

- **SC-001**: 확정된 미사용 파일이 제거되고 이동한 파일의 해시가 모두 동일하다.
- **SC-002**: 네 구역과 시작 연출에서 변경 경로의 에셋 누락이 없다.
- **SC-DOC**: 경로·정리 근거·검증 결과가 코드와 문서에서 일치한다.

## Assumptions & Open Decisions

보관용 art/와 과거 검증 화면은 배포 에셋과 구별한다. 전체 회귀·새 이미지 제작은 범위 밖이다.

## 후속 요청: art 전체 추적 제외 (2026-11-30)

사용자는 게임용 파일을 assets/로 이동하고 art/ 전체를 Git 추적에서 제외하도록 명시했다.
- **FR-005**: art/의 모든 로컬 파일을 보존하고 Git 인덱스에서 제외한다. 공유 .gitignore로 신규 checkout에도 제외 정책을 적용한다.
- **FR-006**: 게임용 워든 20개 파일을 assets/warden/로 바이트 변경 없이 이전하고 런타임·제작 스크립트·현재 docs의 참조를 갱신한다.
- **SC-003**: art 추적 파일 0개, 기존 로컬 파일 해시 일치, 새 경로의 18종 클립 실제 로딩 성공.
과거 Git 이력 재작성은 범위 밖이다. 후속 사용자 요청으로 PR 게시·병합과 이번 작업 브랜치 정리를 승인받았다.
