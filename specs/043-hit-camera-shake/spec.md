# Feature Specification: 적중 카메라 흔들림

**Created**: 2026-11-30
**Status**: Ready
**Input**: 헛스윙 대신 실제 적중 시 카메라 쉐이크로 타격감 개선.
**Implementation authorization**: 사용자 개발 요청.

## Requirements

- **FR-001**: 공격 시작·헛스윙에는 흔들림을 생성하지 않는다.
- **FR-002**: 피해가 확정된 좌우·공중·아래 베기에 짧은 흔들림을 적용한다. 같은 공격의 같은 적에 중복 발동하지 않는다.
- **FR-003**: 처치·피격의 강한 반응과 기존 피해·반동·시간 규칙을 유지한다. UI·입력 변환은 흔들지 않는다.

## Documentation Contract

현재 수치는 docs/systems/basic-enemy.md, 연결 구조는 docs/architecture.md, 상태는 docs/progress.md에 반영한다. 042의 공격 시작 흔들림 요구를 이번 요청으로 대체한다.

## Success Criteria

헛스윙 무반응·적중 반응·강한 반응 보존의 표적 검사와 실제 SDL 실행을 확인한다. 강도·시간은 기술 조정값이며 사용자 체감 평가는 별도다.
