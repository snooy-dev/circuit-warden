# Tasks: 전투 조작과 교전 크기 보정

**Input**: [spec.md](spec.md), [plan.md](plan.md)
**Implementation authorization**: 사용자 전투 개선 요청.

- [x] T001 기준 문서·명세·계획의 범위와 미정을 대조한다.
- [x] T002 [US1] 커서 공격과 약한 흔들림을 구현한다.
- [x] T003 [US1] 다중 전하 생성·수명·쿨타임과 모든 정리 경로를 구현한다.
- [x] T004 [US1] 조작·전하 표적 검사와 실제 SDL 입력·화면을 확인한다.
- [x] T005 조작·전하 docs와 verification·progress를 갱신한다.
- [x] T006 [US1] 적 크기·밀도 비교와 근거 있는 조정을 수행한다.
- [x] T007 [US1] 적 크기·배치 직접 영향 검사와 대표 화면을 확인한다.
- [x] T008 적·아트·배치 docs와 verification·progress를 동기화한다.
- [x] T009 요구사항·코드·검증·링크·공백을 대조하고 관련 증분을 커밋한다.

## Dependencies & Execution Order

T002와 T003은 파일 담당을 분리한다. T004→T005와 T006→T007→T008을 확인한 뒤 공유 전투 경로의 통합 증분을 T009에서 커밋한다. 비교 조사는 구현과 독립적으로 진행한다.
