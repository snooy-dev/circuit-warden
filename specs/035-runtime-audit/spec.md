# Feature Specification: 플레이와 제작 도구의 경계 동작

## Functional Requirements

- **FR-001** 워든의 조작, 전하 이동, 적의 예고와 방 전환이 해당 시스템의 확정 규칙을 지켜야 한다. 습득한 능력은 왕복 통로를 지나도 적용한다.
- **FR-002** 지원하는 SDL 렌더러에서 실제 플레이 장면을 그릴 수 있어야 한다. 반복되는 렌더 자원은 장면 종료 시 해제한다.
- **FR-003** 영상 저장이 중단돼도 재제출 없이 완료 상태를 복구한다. 전원 장치 원화 검증이 실패하면 기존 자산을 보존하며, 레벨 조사 모듈을 불러와도 호출자의 SDL 드라이버와 명령행 인수를 보존한다.

수용 기준은 [기본 조작](../../docs/systems/basic-gameplay.md), [전하 시스템](../../docs/systems/charge-teleport.md), [적 전투](../../docs/systems/basic-enemy.md)와 각 결함을 재현하는 검사다.
