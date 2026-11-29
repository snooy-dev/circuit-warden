# Implementation Plan: PC 점등과 전원 인렛에서 시작하는 오프닝

**Date**: 2026-11-29 | **Spec**: [명세](spec.md) | **Status**: Ready

## Summary

기존 `PowerOpening`에 PC 내부의 점등·팬 회전 구간을 추가하고 PSU 첫 방으로 연결한다. 새 인렛을 기존 방전 원점에 두고 스파크와 아래 바닥의 워든 등장을 연속해서 보여 준다.

## Technical Context

- **Language/Dependencies**: Python, Pico2D 1.5.1, 기존 dependencies.
- **Runtime**: 게임은 프로젝트 `.venv/`. 이미지 생성과 후처리는 별도 도구 환경.
- **Platform/Performance**: 기본 1280×720과 축소 1024×720의 기존 월드 픽셀 격자와 창 좌표 UI를 사용한다.
- **Testing**: [실행 확인](quickstart.md)의 실제 창 검사와 건너뛰기 후 같은 입력 묶음, 자동 인계·R 전이를 확인하는 개별 검사를 선택한다.

## Constitution Check

- [x] 사용자의 승인된 연출과 조작 보존, 가변 타이밍, 미리보기 범위를 구분했다.
- [x] 게임 설계·아트·장면 계약·진행 상태를 읽고 새 연출과의 차이를 정리했다.
- [x] 기준 docs 갱신과 실행 검증을 계획했다.
- [x] 기존 Python + Pico2D 장면과 에셋 로더를 사용한다.

## Decisions & Alternatives

- 기존 연출 객체와 장면의 Skip·조작 인계 경로를 재사용한다. PC 내부 원화를 중앙에 맞추고 원화 중앙의 팬 날개만 회전시킨다. 점등과 팬 회전 후 첫 방 화면으로 전환한다.
- PSU 내부 인렛의 가시 단자에서 방전이 시작하도록 기존 `layout.power_entry`에 아트를 맞춘다. 워든 등장 효과와 재시작은 기존 시작 좌표와 경로를 공유한다.
- 가속하는 팬과 점등으로 전원 인가를 표현하고 인렛 장면에서 전원이 이어진다. 화면 정리와 카메라 인계까지 전체 길이는 설계의 목표에 맞춘다.
- 현재 엔진의 오디오 비활성 설정을 유지한다. [조사 근거](research.md)

## Project Structure & Interfaces

| 경로 | 책임 |
|---|---|
| `game/story_intro.py` | 점등·PSU 단자·워든 등장 큐, 카메라와 Skip |
| `game/scene.py`, `main.py` | 오프닝 생성·그리기, 조작 인계, R·훈련장의 기존 진입 경로 재사용 |
| `game/power_supply_map.py` | 기존 `power_entry` 좌표와 첫 방의 부품 그리기 |
| `assets/levels/power-supply/` | `computer-power-on.png`, `power-inlet.png`, 이미지 출처·생성 근거 `opening-art.json` |
| `tests/integration/test_power_supply_flow.py` | 건너뛰기 직후 입력, 자연 인계와 R의 상태 전이 |

[상태와 좌표](data-model.md)를 기준으로 기존 내부 호출을 이어간다.

## Documentation Impact (mandatory)

`feature/power-inlet-opening`의 별도 워크트리에서 작업한다. 주 에이전트가 아트·구현·실행 검증을, 문서 에이전트가 명세·계획·작업 순서와 기준 docs를 담당한다. 기본 흐름을 검증한 뒤 미리보기 증분의 검증·docs·스펙을 함께 묶는 커밋 지점을 둔다.

| 요구사항/결정 | 기준 docs | 바뀌는 내용 | 갱신 시점 | 검증 방법 |
|---|---|---|---|---|
| FR-001~005 | [게임 설계](../../docs/game-design.md#오프닝-스토리-컷신) | 점등부터 조작 인계까지의 순서와 기존 조작 계약 | 설계·구현 후 | 실제 창에서 New Game, 건너뛰기, R, 훈련장 |
| FR-001~002 | [아트 기준](../../docs/art-direction.md#오프닝-스토리-컷신) | PC 내부와 PSU 인렛 후면의 시각 기준 | 설계·구현 후 | 기본·축소 창에서 화면 관찰 |
| FR-003~005 | [기술 구조](../../docs/architecture.md#실행과-장면-계약) | 오프닝 출력과 기존 장면 인계 | 구현 후 | 실제 장면과 코드 대조 |
| SC-DOC | [진행 상태](../../docs/progress.md) | 미리보기 상태와 실제 확인 근거 | 설계·구현 후 | 필수 항목 및 누락 대조 |

전투·지형·방 연결의 기준 문서는 현재 규칙을 그대로 적용하므로 별도 갱신 영향이 없다. 검증 명령과 실제 결과는 verification.md에 연결한다.

## Verification & Risks

PC와 인렛이 다른 위치에서 보이는 각 화면에서 Skip UI가 남아 있어야 한다. 인렛을 가까이 볼 때에도 단자가 잘리지 않고 스파크가 단자에 붙어 보여야 하며 워든은 기존 바닥에 접지한다. 월드 이미지와 창 좌표 클릭 변환은 두 창 크기로 확인한다. 건너뛰기 뒤 입력 누락과 자동 인계·재시작의 상태 전이는 개별 자동 검사로 확인한다. 지형·출입구 데이터의 유지 여부는 변경 내역과 기존 경로를 대조한다.
