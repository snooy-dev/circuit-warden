# Implementation Plan: 기판 상태등과 전원 인렛에서 시작하는 오프닝

**Date**: 2026-11-29 | **Spec**: [명세](spec.md) | **Status**: Ready

## Summary

기존 `PowerOpening`의 첫 화면을 기판 일부의 상태등 점등으로 갱신한다. 인렛 후면의 단자를 가까이 보여준 뒤 아래 바닥까지 물러난다. 워든의 착지부터 대기·조작까지 기존 플레이 구도를 유지한다. [승인된 네 컷](../../docs/figures/power-inlet-opening/storyboard-v2.png)

## Technical Context

- **Language/Dependencies**: Python, Pico2D 1.5.1, 기존 dependencies.
- **Runtime**: 게임은 프로젝트 `.venv/`. 이미지 생성과 후처리는 별도 도구 환경.
- **Platform/Performance**: 기본 1280×720과 축소 1024×720의 기존 월드 픽셀 격자와 창 좌표 UI를 사용한다.
- **Testing**: [실행 확인](quickstart.md)의 SDL dummy/software 캡처와 건너뛰기 후 같은 입력 묶음, 자동 인계·R 전이를 확인하는 개별 검사만 선택한다. 사용자 요청대로 네이티브 창을 띄우지 않고 GIF를 제공한다.

## Constitution Check

- [x] 사용자의 승인된 연출과 조작 보존, 가변 타이밍, 미리보기 범위를 구분했다.
- [x] 게임 설계·아트·장면 계약·진행 상태를 읽고 새 연출과의 차이를 정리했다.
- [x] 기준 docs 갱신과 실행 검증을 계획했다.
- [x] 기존 Python + Pico2D 장면과 에셋 로더를 사용한다.

## Decisions & Alternatives

- 기존 Skip·조작 인계 경로를 재사용한다. 같은 기판 구도의 점등 전후 이미지를 교차 합성한다. PC 전체 화면 전경과 컷신 전용 팬 회전 코드를 제거한다.
- PSU 내부 인렛의 가시 단자에서 방전이 시작하도록 기존 `layout.power_entry`에 아트를 맞춘다. 워든 등장 효과와 재시작은 기존 시작 좌표와 경로를 공유한다.
- 인렛 단자의 근접 스파크 이후 본 방전까지 카메라를 아래 바닥 쪽으로 이동시킨다. 워든 착지 전에 기존 플레이 카메라 위치에 도달해 대기 자세와 조작을 같은 구도로 보여 준다.
- 가시성 보정은 `game/story_intro.py`의 초기 단자 스파크 배율을 0.9에서 2.0, 재생 속도를 0.6배로 조정해 약 330ms 표시하고 전체 화면 플래시 불투명도를 0.22에서 0.08로 낮춘다. `power-entry` 시트의 주선은 5px(중심 3px), 펄스는 60ms와 40ms다. 17프레임·340ms·impact 80ms와 기존 컷 순서, 카메라, 입력 및 5초 인계를 유지한다.
- 후속 보정은 `game/story_intro.py`에서 공용 적중 스파크를 `inlet-spark.png`와 메타데이터의 전용 클립(96×96, 9프레임, 각 22ms)으로 교체한다. 짧고 각진 가지가 방사형으로 퍼졌다가 떨어진 잔류 조각으로 사라지며, 기존 배율과 속도를 사용한다. `power-entry`는 양끝의 접점을 고정하고 매 20ms마다 각진 주선과 가지의 경로를 갱신한다. 바닥 접점에는 퍼졌다 사라지는 짧은 방전을 그린다. 기존 주선 폭과 두 펄스, 등장 시트의 수명 및 조작 인계 타이밍을 이어 쓴다.
- 현재 엔진의 오디오 비활성 설정을 유지한다. [조사 근거](research.md)

## Project Structure & Interfaces

| 경로 | 책임 |
|---|---|
| `game/story_intro.py` | 점등·PSU 단자·워든 등장 큐, 카메라와 Skip |
| `game/scene.py`, `main.py` | 오프닝 생성·그리기, 조작 인계, R·훈련장의 기존 진입 경로 재사용 |
| `game/power_supply_map.py` | 기존 `power_entry` 좌표와 첫 방의 부품 그리기 |
| `assets/levels/power-supply/` | `board-power-off.png`, `board-power-on.png`, `power-inlet-v2.png`, 이미지 출처·생성 근거 `opening-v2-art.json` |
| `tests/integration/test_power_supply_flow.py` | 건너뛰기 직후 입력, 자연 인계와 R의 상태 전이 |

[상태와 좌표](data-model.md)를 기준으로 기존 내부 호출을 이어간다.

## Documentation Impact (mandatory)

`feature/power-inlet-opening`의 별도 워크트리에서 작업한다. 주 에이전트가 아트·구현·실행 검증을, 문서 에이전트가 명세·계획·작업 순서와 기준 docs를 담당한다. 기본 흐름을 검증한 뒤 미리보기 증분의 검증·docs·스펙을 함께 묶는 커밋 지점을 둔다.

| 요구사항/결정 | 기준 docs | 바뀌는 내용 | 갱신 시점 | 검증 방법 |
|---|---|---|---|---|
| FR-001~005 | [게임 설계](../../docs/game-design.md#오프닝-스토리-컷신) | 점등부터 조작 인계까지의 순서와 기존 조작 계약 | 설계·구현 후 | SDL 캡처와 관련 입력·인계 검사 |
| FR-001~002 | [아트 기준](../../docs/art-direction.md#오프닝-스토리-컷신) | 기판 상태등과 인렛 후면의 근접 구도 | 설계·구현 후 | 두 출력 크기의 프레임과 GIF 관찰 |
| FR-003~005 | [기술 구조](../../docs/architecture.md#실행과-장면-계약) | 오프닝 출력과 기존 장면 인계 | 구현 후 | SDL 출력과 코드 대조 |
| SC-DOC | [진행 상태](../../docs/progress.md) | 미리보기 상태와 실제 확인 근거 | 설계·구현 후 | 필수 항목 및 누락 대조 |

전투·지형·방 연결의 기준 문서는 현재 규칙을 그대로 적용하므로 별도 갱신 영향이 없다. 검증 명령과 실제 결과는 verification.md에 연결한다.

## Verification & Risks

기판 점등과 인렛 근접 화면을 포함한 조작 인계 전 구간에서 Skip이 표시돼야 한다. 근접 화면에서 단자와 스파크 발원점을, 넓어진 화면에서 방전 접점과 워든 전신을 확인한다. 월드 이미지와 UI 출력은 두 크기로 캡처한다. 건너뛰기 뒤 입력 누락과 자동 인계·재시작의 상태 전이는 개별 자동 검사로 확인한다. 지형·출입구 데이터의 유지 여부는 변경 내역과 기존 경로를 대조한다.
