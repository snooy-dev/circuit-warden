# Tasks: 적 전투 품질 개선

**Input**: [spec.md](spec.md), [plan.md](plan.md)
**Implementation authorization**: 모든 적 평가·개선·난도 재설정 요청. PR 별도 승인.

## Phase 1: Design & Documentation Readiness

- [x] T001 기준 docs와 현행6종 코드·자산·실제 SDL 화면을 확인한다.
- [x] T002 참고 작품의 관련 전투 전반을 분석해 docs/research/enemy-combat-quality.md에 출처·평가 지표·한계를 정리한다.
- [x] T003 spec/plan/tasks의 요구사항·문서 영향·경계 조건을 대조한다.

## Phase 2: User Story 1 - 지역 전투

- [x] T004 [US1] game/enemy.py와 assets/enemies의 일반5종 난도·공격 표현을 개선한다.
- [x] T005 [US1] scripts/bake-effects와 적 FX 자산에 종류별 예고·발동·소멸을 제작한다.
- [x] T006 [US1] 일반5종의 실제 SDL 전후·양방향·지역 배경과 표적 검사를 수행한다.
- [x] T007 [US1] docs/systems/basic-enemy.md·art-direction·verification을 갱신하고 검증된 증분을 커밋한다.

## Phase 3: User Story 2 - 보스 전개

- [x] T008 [US2] game/enemy.py에 보스 선택·4공격·과부하·회복과 취소를 구현한다.
- [x] T009 [US2] game/enemy_effects.py·scene.py와 자산에 보스 고유 예고·충격·과부하·처치 효과를 연결한다.
- [x] T010 [US2] 표적 상태·시간 경계·취소 검사를 작성하고 실제 SDL 전 패턴 회피·반격·처치·출구를 확인한다.
- [x] T011 [US2] docs/systems/basic-enemy.md·art-direction·architecture·verification을 결과에 맞추고 증분 커밋한다.

## Phase 4: Documentation & Completion

- [x] T012 game-design·progress와 전 종 평가를 실제 결과에 맞춘다.
- [x] T013 spec/plan/tasks/docs/코드/증거를 대조하고 남은 필수 실패를 해결한다.

- [x] T014 [US1] 전 종 2×2 hibit 표시와 동작을 통합하고 실제 화면·마스크·효과 격자·크기 보존을 확인한다.

## Dependencies & Execution Order

T001~003 후 US1·US2의 공통 런타임을 한 담당자가 순차 구현한다. FX 제작은 별도 파일로 병행하며 주 에이전트가 통합한다. 화면·검사 결과 없이 완료 표시하지 않는다. 사용자 직접 재미·난도 평가는 별도 미확인으로 둔다.
