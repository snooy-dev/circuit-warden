# Tasks: PC 점등과 전원 인렛에서 시작하는 오프닝

**Input**: [명세](spec.md), [계획](plan.md), [실행 확인](quickstart.md), 관련 docs
**Implementation authorization**: 사용자가 별도 워크트리에서 구현 미리보기를 요청했다.

## Phase 1: Design & Documentation Readiness

- [x] T001 `specs/036-power-inlet-opening/spec.md`, `plan.md`와 기준 docs에서 연출·기존 조작·음향 범위를 대조한다.
- [x] T002 `docs/game-design.md`, `docs/art-direction.md`, `docs/progress.md`에 승인된 연출과 구현 상태를 기록한다.

## Phase 2: User Story 1 - PC 점등부터 워든 조작까지

**Independent Test**: New Game에서 점등, 인렛 단자, 등장 순서를 보고 같은 첫 방에서 움직인다.

- [x] T003 [P] [US1] `assets/levels/power-supply/`의 `computer-power-on.png`에 PC 내부 점등과 팬 표현에 쓰는 원화를 준비한다. FR-001
- [x] T004 [P] [US1] `assets/levels/power-supply/`의 `power-inlet.png`에 PSU 내부에 보이는 인렛 후면을 준비하고 두 자산의 출처를 `opening-art.json`에 기록한다. FR-002
- [x] T005 [US1] `game/story_intro.py`와 `game/power_supply_map.py`에서 `game/scene.py`의 기존 오프닝 경로를 사용해 PC 점등과 회전, 기존 `power_entry`에 맞춘 단자 스파크, 기존 시작 바닥 워든 등장, 카메라 인계를 연결한다. FR-001~003
- [x] T006 [US1] `quickstart.md`의 기본·축소 창에서 화면 순서, 길이, 인렛·스파크의 위치, 워든 접지와 첫 이동을 확인한다. 결과를 `verification.md`에 기록한다. SC-001, SC-003

## Phase 3: User Story 2 - 건너뛰기와 재시작

**Independent Test**: PC 내부와 인렛에서 건너뛰고, 첫 방에서 R을 누르고, 별도 훈련장으로 진입한다.

- [x] T007 [US2] `game/story_intro.py`, `game/scene.py`, `main.py`에서 두 화면의 Skip·Escape, 조작 인계 뒤 후속 입력, 기존 R과 훈련장 흐름을 확인하고 필요한 연결을 보완한다. FR-004~005
- [x] T008 [US2] `quickstart.md`에 따라 실제 창에서 Escape, Skip, R, 훈련장을 확인하고 `tests/integration/test_power_supply_flow.py`의 `test_cutscene_skip_accepts_following_movement_before_update`와 `test_cutscene_hands_off_naturally_and_restart_only_plays_short_entry`를 실행한다. 결과를 `verification.md`에 기록한다. SC-002, SC-003

## Phase 4: Documentation & Completion (mandatory)

- [x] T009 `docs/game-design.md`, `docs/art-direction.md`, `docs/architecture.md`를 실제 구현과 대조해 갱신한다. SC-DOC
- [x] T010 `specs/036-power-inlet-opening/verification.md`에 실제 명령, 개별 검사·창 관찰·사용자 확인 상태, 미실행과 문서 영향을 정리한다. `docs/progress.md`를 갱신한다. SC-DOC
- [x] T011 spec.md, plan.md, 	asks.md, 구현·docs·증거를 대조해 converge의 남은 기능 작업을 확인한다. SC-DOC
- [x] T012 검증된 미리보기 증분을 관련 코드·아트·docs·증거와 함께 커밋한다. SC-DOC

## Dependencies & Execution Order

T001~002 이후 T003과 T004를 각각 제작할 수 있다. 두 자산과 기존 오프닝에 대한 확인을 바탕으로 T005를 연결한다. T006과 T007~008은 화면 인계가 준비되면 확인한다. 구현·실행 근거가 확보되면 T009~012를 마무리한다. 커밋 범위는 별도 워크트리의 검증된 미리보기 증분이다.
