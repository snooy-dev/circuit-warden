# Tasks: 경로와 낭떠러지

**Input**: spec.md·plan.md
**Implementation authorization**: 사용자 요청 범위 경로·갭 구현. 새 트랩은 시안 검토 전 런타임 보류.

## Phase 1: Design & Documentation Readiness

- [x] T001 기준 docs·물리·레퍼런스 조사와 specs/042-level-paths/spec.md·plan.md 준비
- [x] T002 docs/progress.md 활성 범위와 docs/research/level-path-design.md 근거 기록

## Phase 2: User Story 1 - 경로 공간

- [x] T003 [P] [US1] scripts/bake-power-supply-art/case_layout.py와 assets/levels/power-supply/map.json의 긴 천장·좁은 길 재설계
- [x] T004 [P] [US1] game/region_rooms.py의 낮은 전투층·무의미한 홈 정리
- [x] T005 [US1] assets/levels/encounters.json의 수정 지형 스폰·전투 공간 조정
- [x] T006 [US1] 변경 방 양방향 통행·교전·SDL 화면 확인 후 specs/042-level-paths/verification.md 기록

## Phase 3: User Story 2 - 낭떠러지

- [x] T007 [P] [US2] game/level_pits.py에 영역·안전 지점과 낙하 복귀, game/scene.py·region_scene.py 통합
- [x] T008 [US2] game/region_rooms.py의 S04·C04에 폭이 다른 갭과 안전 착지면 배치
- [x] T009 [US2] tests의 낙하·무적·사망·재시작 표적 검사와 모든 새 갭 양방향 입력 검사
- [x] T010 [US2] docs/architecture.md·level-room-layouts.md·verification.md 갱신 후 검증된 증분 커밋

## Phase 4: User Story 3 - 트랩 검토

- [x] T011 [P] [US3] art/level-design/에 지역별 6종 이상 예상 디자인 제작·관찰
- [x] T012 [US3] 사용자에게 시안·기믹·배치 의도를 제시하고 docs/art-direction.md·progress.md에 미채택 상태 기록

## Phase 5: Documentation & Completion

- [x] T013 docs/game-design.md·progress.md와 spec/plan/tasks/verification 대응·링크·공백 검사
- [x] T014 specs/042-level-paths/verification.md의 남은 문제를 검토하고 관련 변경만 커밋

## Dependencies & Execution Order

T001→T003/T004/T007/T011 병렬 가능. T005/T008은 지형·복귀 계약 후 통합. T006/T009→T010→T013/T014. 시안 제작 T011은 런타임과 독립, 승인 후의 새 트랩 구현은 다음 증분이다. 전체 회귀는 실행하지 않는다.

경로 증분과 최초 시안 제시까지의 작업이다. 사용자가 요청한 트랩 시안 수정은 구체 의견을 기다리며, 새 트랩 제작·런타임 적용은 검토 후 이어간다.

## Phase 6: 첨부 화면의 지형 경계 수정

- [x] T015 공통 지형 렌더의 얇은 띠·재질 단절 원인을 수정한다.
- [x] T016 core·crown·S06·C04 동일 시점의 전후 화면과 영향 렌더 검사를 확인한다.
- [x] T017 기믹 별도 검토 자료를 정리하고 docs·검증 근거와 수정 증분을 커밋한다.

## Phase 7: 승인 시안의 구조·재질로 지형 통합

- [x] T018 판금 원화의 구조·밀도와 연결된 지형 프레임을 복원하고 깊은 그림자로 연결한다.
- [x] T019 동일 비네팅의 대표5시점 전후 화면·승인 시안 대조와 직접 영향 렌더 검사를 수행한다.
- [x] T020 현재 아트 기준·검증 근거·미채택 기믹 상태를 동기화하고 검증된 증분을 커밋한다.
