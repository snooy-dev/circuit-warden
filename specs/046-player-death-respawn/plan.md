# Implementation Plan: 워든 사망 연출 및 리스폰

**Date**: 2026-11-30 | **Spec**: [명세](spec.md) | **Status**: Ready

## Summary

공통 플레이 장면이 치명적 피해를 받아 죽은 워든을 감지하고 사망 전이를 진행한다. 화면이 완전히 검어지면 전원 초입(FAN INTAKE)을 연 새 장면으로 교체해 새 진행을 시작한다.

## Technical Context

- **Language/Dependencies**: Python + Pico2D, 의존성 추가 없음.
- **Runtime**: 프로젝트 게임 `.venv/Scripts/python.exe`와 기존 SDL 렌더·입력. 현재 작업트리에 별도 `.venv/`가 없어 기존 `D:/GitHub/circuit-warden/.venv/Scripts/python.exe`를 사용한다.
- **Platform/Performance**: 기존 월드 카메라와 효과 그리기를 사용한다. 페이드는 출력 전체를 덮는다.
- **Testing**: 한 번만 전환되는지, 새 진행인지, 사망과 입력·메뉴가 겹치는지 표적 검사한다. 실제 SDL 창에서 치명적 피해부터 재조작까지의 화면과 입력을 확인한다.

## Constitution Check

- [x] 시작점·진행 초기화는 사용자 선택이다. 연출의 구체적 방식은 구현 선택이다.
- [x] 생존 추락·현재 구역 메뉴 재시작·구역 왕복 상태 보존과의 경계를 확인했다.
- [x] 시스템·기술·진행 문서와 표적 검증을 포함한다.
- [x] 현 엔진과 배포 의존성을 사용한다.

## Decisions & Alternatives

- `CharacterScene`에서 사망 전이와 페이드를 처리해 `RegionScene`과 훈련장에 같은 적용 경로를 쓴다. 레벨의 기존 사망·추락 판정과 전하 정리를 이어 받는다.
- `CharacterScene(power_supply=True)`와 새 `ServiceRun`을 사용해 기존 시작 로직이 워든·진행·적·전하를 초기화하게 한다. 사망 중 메뉴 Restart도 같은 시작 로직에 연결한다. 생존 중 메뉴 Restart는 현재 구역의 기존 경로를 쓴다.
- 기존 피격 자세 위에 흰 섬광, 청록·금색 전기 파편과 축소·페이드 소멸을 표시한다. 검정 페이드는 HUD 위에 합성하고 Esc 메뉴는 그 위에 그린다. 정지 메뉴 동안 전이 시간을 고정한다.

## Project Structure & Interfaces

- `game/scene.py`, `game/player_death.py`: 치명 피해 감지, 사망 전이 시간·효과, 장면 교체·입력 제어.
- `game/region_scene.py`: 상속 동작과 구역 전환·메뉴 재시작에 대한 접점.
- `game/character.py`, `game/impact_effects.py`, `game/service_passage.py`: 기존 피격 자세·파편·진행 컨테이너를 재사용한다.
- `tests/`: 사망 전이와 인접 동작 표적 검사, 실제 SDL 선택 시나리오.

## Documentation Impact (mandatory)

`feature/player-death-respawn`에서 공통 전이·진행 초기화·효과를 한 증분으로 연결해 검증하고 문서와 함께 커밋한다. 명세와 기준 문서의 대조·작성은 `gpt-6.2-sol` 서브에이전트에 위임한다. 주 에이전트가 코드·테스트, 실행 증거와 최종 통합을 담당한다.

| 요구사항/결정 | 기준 docs | 바뀌는 내용 | 갱신 시점 | 검증 방법 |
|---|---|---|---|---|
| FR-001, FR-002 | `docs/game-design.md`, `docs/systems/basic-enemy.md`, `docs/level-room-layouts.md` | 시작점·진행 초기화, 치명적 추락 | 결정·구현 후 | 구역별 전환과 상태 비교 |
| FR-002, FR-003, FR-004 | `docs/systems/basic-gameplay.md`, `docs/systems/charge-teleport.md` | 사망 전이 중 입력과 전하 정리, 메뉴 동작의 경계 | 구현 후 | 정지·재개·메뉴 재시작·새 입력 |
| SC-003, SC-DOC | `docs/architecture.md`, `docs/art-direction.md`, `docs/progress.md`, `tests/README.md` | 공통 장면 구조·사망 표현·현재 적용과 검사 | 계획·검증 후 | SDL 화면·입력, 문서 및 링크 대조 |

## Verification & Risks

누른 채 남은 키·예약 전하·보스와 지역 적 저장·잠긴 출구가 새 진행으로 넘어가지 않는지 검증한다. 치명적 추락과 생존 추락을 구분하고, 암전의 장면 교체와 정지·재개의 순서를 확인한다. 실제 결과는 [검증](verification.md)에 기록한다.

`.\.venv\Scripts\python.exe -B -m unittest tests.integration.test_player_death.PlayerDeathTests -v`로 상태 전이와 초기화를 검사한다. `.\.venv\Scripts\python.exe main.py`에서 New Game을 시작한 뒤 마지막 피해를 받으면, 사망 장면·검정 화면·같은 시작점의 순서로 보여야 한다. 새 이동은 화면이 밝아진 뒤 들어온 입력으로 확인한다.
