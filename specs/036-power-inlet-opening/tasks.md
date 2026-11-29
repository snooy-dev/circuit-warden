# Tasks: 기판 상태등과 전원 인렛에서 시작하는 오프닝

**Input**: [명세](spec.md), [계획](plan.md), [실행 확인](quickstart.md), 관련 docs
**Implementation authorization**: 사용자가 별도 워크트리에서 구현 미리보기를 요청했다.

T001~T012는 이전 PC 전경 미리보기의 확인 기록이다. 현재 승인된 네 컷 재구현은 T013부터 추적한다.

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
- [x] T011 spec.md, plan.md, `tasks.md`, 구현·docs·증거를 대조해 converge의 남은 기능 작업을 확인한다. SC-DOC
- [x] T012 검증된 미리보기 증분을 관련 코드·아트·docs·증거와 함께 커밋한다. SC-DOC

## Dependencies & Execution Order

T001~002 이후 T003과 T004를 각각 제작할 수 있다. 두 자산과 기존 오프닝에 대한 확인을 바탕으로 T005를 연결한다. T006과 T007~008은 화면 인계가 준비되면 확인한다. 구현·실행 근거가 확보되면 T009~012를 마무리한다. 커밋 범위는 별도 워크트리의 검증된 미리보기 증분이다.

## Phase 5: User Story 1 - 승인된 네 컷 재구현

- [x] T013 `spec.md`, `plan.md`, `docs/game-design.md`, `docs/art-direction.md`, `docs/progress.md`에 사용자가 승인한 구도와 GIF 확인 방식을 기록한다. FR-001~003, SC-DOC
- [x] T014 [P] [US1] `assets/levels/power-supply/`에 `board-power-off.png`, `board-power-on.png`, `power-inlet-terminals.png`와 출처 기록을 준비한다. FR-001~002
- [x] T015 [US1] `game/story_intro.py`에서 같은 기판 구도의 점등 전후를 합성하고 이전 전체 PC·팬 오버뷰의 전용 출력을 제거한다. FR-001
- [x] T016 [US1] `game/story_intro.py`, `game/power_supply_map.py`에서 기존 `power_entry`를 인렛 단자에 맞춘다. 인렛 근접 스파크에서 아래 바닥으로 시야를 넓혀 방전, 착지, 같은 구도의 대기·조작을 연결한다. FR-002~003

## Phase 6: User Story 2 - 기존 인계와 두 해상도 검증

- [x] T017 [US2] `tests/integration/test_power_supply_flow.py`의 건너뛰기·자연 인계·R 관련 개별 검사를 실행한다. `main.py`에서 호출하는 `game/scene.py`의 훈련장 진입 경로와 기존 시작 위치·충돌·방 연결을 대조한다. FR-003~005, SC-002
- [x] T018 [US1] `quickstart.md`의 SDL dummy/software 캡처에서 두 출력 크기의 네 컷과 Skip 표시를 확인한다. `docs/figures/power-inlet-opening/preview-v2.gif`와 `contact-v2.jpg`를 작성한다. SC-001, SC-003

## Phase 7: Documentation & Completion (mandatory)

- [x] T019 `verification.md`, `docs/progress.md`, `docs/game-design.md`, `docs/art-direction.md`, `docs/architecture.md`를 구현과 대조하고 실제 결과와 확인 범위를 기록한다. SC-DOC
- [x] T020 명세·계획·작업·구현·영상·기준 문서를 converge로 대조한다. SC-DOC
- [x] T021 이 증분을 검증 근거 및 관련 파일과 함께 커밋한다. SC-DOC

T013 이후 T014를 바탕으로 T015~016을 연결한다. 연결된 버전에서 T017~018을 완료하고 T019~021에서 문서 및 근거를 마무리한다.

## Phase 8: 오프닝 효과 가시성 보정

- [x] T022 사용자 피드백에 따른 스파크·바닥 방전·플래시 보정 범위와 기존 연출 보존 기준을 `spec.md`, `plan.md`, `docs/art-direction.md`, `docs/progress.md`에 기록한다. FR-002~005
- [x] T023 `game/story_intro.py`의 표시 배율·속도·플래시 강도와 `assets/levels/power-supply/`의 방전 시트를 보정한다. FR-002
- [x] T024 두 출력 크기에서 창 없이 보정 전후 효과와 접점·조작 인계를 확인한다. 변경된 런타임의 직접 영향 검사를 실행하고 `verification.md`와 기준 docs에 실제 결과를 반영한다. SC-001~003, SC-DOC
- [x] T025 구현·영상·문서의 대응을 확인하고 검증한 증분을 관련 파일과 함께 커밋한다. SC-DOC

## Phase 9: 단자 스파크와 바닥 방전의 움직임

- [x] T026 사용자 피드백을 `spec.md`와 `plan.md`에 반영하고 유지할 굵기와 타이밍을 구분한다. FR-002~005
- [x] T027 `assets/levels/power-supply/`에 전용 단자 스파크를 만들고 `game/story_intro.py`에서 해당 클립을 사용한다. 기존 `power-entry` 시트의 각진 가지·경로와 바닥 접점의 잔류 효과를 보정한다. FR-002
- [x] T028 관련 검사와 두 출력 크기의 SDL 캡처에서 전용 스파크, 경로 변화, 접점, 두 펄스와 조작 인계를 확인한다. `verification.md`와 관련 docs에 실제 결과를 남긴다. SC-001~003, SC-DOC
- [x] T029 구현·영상·문서의 대응을 확인하고 검증한 증분을 관련 파일과 함께 커밋한다. SC-DOC

## Phase 10: 카메라 이동과 방전 접촉 시점

- [x] T030 사용자 피드백을 `spec.md`, `plan.md`, `docs/progress.md`에 반영한다. FR-002~003
- [x] T031 `game/story_intro.py`에서 인렛 컷 동시 카메라 이동, 두 번째 스파크와 방전 간격, 접촉 섬광을 조정한다. `scripts/bake-effects/power-entry.mjs`에서 접촉 전 네 프레임을 완전히 비운다. FR-002
- [x] T032 관련 자동 검사와 두 크기의 SDL 캡처에서 접촉 직전 표시, 카메라 이동, 두 펄스와 조작 인계를 확인한다. `verification.md`와 기준 docs에 실제 결과를 기록한다. SC-001~003, SC-DOC
- [x] T033 구현·영상·문서의 대응을 확인하고 검증한 증분을 커밋한다. SC-DOC
