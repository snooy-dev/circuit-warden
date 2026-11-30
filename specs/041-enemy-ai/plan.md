# Implementation Plan: 일반 적 AI

**Date**: 2026-11-30 | **Spec**: [일반 적 AI 명세](spec.md) | **Status**: Ready

## Summary

일반 적의 공통 상태 머신에서 새 예고를 시작하기 전에 감지 거리·높이와 지형 차폐를 확인한다. 먼지에는 순찰·방향 전환·귀환을 추가하고, 타입별 공격과 전투 판정은 기존 경로로 진행한다.

## Technical Context

- **Language/Dependencies**: Python + Pico2D. `requirements.txt`의 현재 의존성으로 구현한다.
- **Runtime**: 프로젝트 게임 가상환경 `.venv/`를 사용한다.
- **Platform/Performance**: 기존 장면과 지형 차폐 경로를 사용한다. 이동 판단은 1/120초 간격과 프레임 사이 잔여 시간으로 나누며 예고 직전 실제 위치를 재평가한다. 시야 판정은 대상을 판단할 때 실행하며 공격 예고·활성·회복에서 다시 조준하지 않는다.
- **Testing**: 새 상태 전이와 프레임 분할·차폐는 표적 단위 테스트로 고정한다. 출입, 공통 보스 경로, 기존 공격은 연관 개별 테스트를 선택한다. 실제 SDL에서 5종의 예고·이동·공격·회피를 관찰한다. [검증 절차](quickstart.md)

## Constitution Check

- [x] 사용자 요청, 기술적 기본값, 사용자 직접 평가의 미확인을 구분했다.
- [x] 기준 docs, 기존 스폰·전투 경로와 템플릿을 확인했다.
- [x] 실행 검증 및 문서 갱신·증거 기록을 계획했다.
- [x] 기존 엔진과 상태 머신으로 구현할 범위를 정했다.

## Decisions & Alternatives

[기술 선택](research.md)을 따른다. 기존 `Enemy`가 현재 상태·시간과 공격 식별자를 소유하고, 시야와 이동 한계에 기존 지형 충돌을 사용한다. 현재 공격의 방향 고정과 피해 구간은 기존 전투 흐름에서 유지한다.

## Project Structure & Interfaces

| 위치 | 책임 |
|---|---|
| `game/enemy.py` | 일반 적의 대상 판단·시간 소비·시야·이동·모션과 타입별 공격. 훈련 적과 방 배치 적이 같은 전투 진입점을 사용한다. |
| `game_framework/world.py`, `game_framework/collision.py` | 기존 지형 충돌 조회. `game/scene.py`, `game/region_scene.py`의 지형·스폰과 방 체력 수명을 사용한다. |
| `assets/levels/encounters.json`, 적 애니메이션 자산 | 기존 배치 및 클립을 읽는다. |
| `tests/unit/test_enemy_ai.py`, `tests/unit/test_basic_enemy.py` | 일반 적 상태·차폐·프레임 분할과 기존 전투 회귀. 기존 합성 전투 픽스처의 시작 위치와 이동 범위를 검사 의도에 맞춰 고정한다. |
| `tests/unit/test_field_enemy_behaviors.py`, `tests/integration/test_power_supply_enemies.py`, `tests/integration/test_region_encounters.py`, `tests/integration/test_power_supply_boss.py` | 도약·탄환, 일반 적 이동과 새 예고, 체력 보존 및 보스 공격의 표적 검사. |
| `main.py`, `tests/smoke/enemy_ai_smoke.py` | 실제 장면의 5종과 변경된 입력·화면 반응을 확인한다. |

[상태와 데이터](data-model.md)를 참고한다. 변경은 내부 런타임 상태에 한정된다.

## Documentation Impact (mandatory)

`feature/enemy-ai`의 별도 작업트리에서 진행한다. 명세 및 docs, 새 상태 전이의 표적 검사, 런타임 구현의 파일 담당을 분리하고 주 작업에서 코드·검사·문서를 통합한다. 명세·문서 대조와 독립 상태 전이 테스트 설계는 각각 `gpt-6.2-sol`의 높은 추론 수준으로 위임한다.

| 요구사항 | 기준 docs | 변경과 시점 | 검증 |
|---|---|---|---|
| FR-001~003 | [기본 적 전투](../../docs/systems/basic-enemy.md) | 시야·팬의 새 예고 규칙을 설계 시 반영하고 구현 후 대조 | 차폐/개방, 팬·코일 별도 조건, 방향 고정 |
| FR-004~007 | [기본 적 전투](../../docs/systems/basic-enemy.md), [기술 구조](../../docs/architecture.md#기본-적-전투) | 순찰·귀환·전환, 방 이탈 및 시간 소비 계약을 설계 시 반영하고 구현 후 대조 | 순찰 끝, 목표 재평가, 방 왕복, 긴 갱신, 피격·처치 |
| SC-DOC | [진행 상태](../../docs/progress.md), `specs/041-enemy-ai/verification.md` | 구현 상태·실행 증거와 미확인 사항을 검증 후 갱신 | 기준 문서와 코드·검사 결과 대조 |

지형 감지·공격 조건의 최소 동작을 먼저 통합하고 순찰·공통 상태 수명을 이어서 검사한다. 검증된 증분마다 관련 docs·명세 및 검증을 함께 커밋한다.

## Verification & Risks

- 시야가 열려도 코일 발사 높이의 차폐와 팬의 몸폭 조건은 각각 검증한다. 공격 방향 잠금은 워든이 예고 방향 반대편으로 이동해 확인한다.
- 순찰 끝에 정지한 상태로 시간이 소모되는지, 방향 전환을 마칠 때 현재 목표를 평가하는지, 긴 갱신에서도 상태와 공격 횟수가 유지되는지 비교한다.
- 방을 떠난 적의 수명 정리, 다이오드의 착지 후 중력, 피해와 사망, 보스의 예고·공격을 직접 영향을 받는 개별 검사로 확인한다.
- 전체 회귀는 이번 작업 범위 밖이다. 실제 SDL 결과와 사용자 직접 난이도 평가는 검증 기록에서 구분한다.
