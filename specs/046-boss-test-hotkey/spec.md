# Feature Specification: 보스전 테스트와 Shift 팝업 차단

**Created**: 2026-11-30 | **Status**: Ready
**Input**: 테스트 보스전 방 이동 핫키와 Shift 연타 팝업 차단. 컴퓨터·Windows 설정 변경은 금지한다.
**Implementation authorization**: 사용자 개발 요청. F8 선택과 새 테스트 전투 초기화는 구현 선택이다.

## User Scenarios & Testing

### User Story 1 - 보스전 즉시 반복 (Priority: P1)
플레이 중 F8로 기존 보스가 있는 방에 진입한다. 오프닝·일시정지·사망에서도 동작하고 반복 KEYDOWN은 무시한다. 새 전투로 초기화하며 Esc 재시작도 같은 보스 앞에서 시작한다.

### User Story 2 - Shift 대시 연속 사용 (Priority: P1)
게임 창에서 Shift를 연속 눌러도 고정 키 팝업이 게임을 방해하지 않는다. 다른 앱의 입력이나 Windows 설정은 바꾸지 않는다.

## Requirements

- **FR-001**: F8은 네 플레이 구역에서 새 보스 테스트 장면으로 이동한다. 체력·전하 재고·보스 체력은 새 게임 상태이며 접지와 추가 공중 점프를 준비한다.
- **FR-002**: 보스 몸통·지형 밖 바닥에서 시작하고 카메라를 즉시 맞춘다. 테스트 재시작도 같은 위치로 복귀한다. 기존 플레이 진행은 새 테스트로 대체한다.
- **FR-003**: 게임 전경에서 Shift를 처리하되 Windows 설정·레지스트리는 쓰지 않는다. 포커스 밖 입력과 종료 후 입력을 가로채지 않는다. 기존 활성 고정 키 기능을 방해하지 않는다.
- **FR-004**: 키 반복·중복 장면 예약·입력 잔류와 자원 정리를 검증한다.

## Documentation Contract

현재 조작은 docs/systems/basic-gameplay.md, 입력 수명은 docs/architecture.md, 상태는 docs/progress.md에 반영한다. 게임 규칙·아트·README는 변경하지 않는다.

## Success Criteria

- **SC-001**: 네 구역의 F8과 테스트 재시작을 표적 검사하고 실제 SDL 창에서 진입·화면·반복 진입을 확인한다.
- **SC-002**: Windows 입력 전달·포커스 밖 통과·해제를 검사한다. 팝업 재현 환경이 없으면 미확인 범위를 기록한다.
