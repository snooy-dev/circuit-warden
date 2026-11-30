# Implementation Plan: 적 전투 품질 개선

**Date**: 2026-11-30 | **Spec**: [spec.md](spec.md) | **Status**: Implemented

## Summary

현행6종을 화면 평가한 뒤 일반 적 역할을 선명하게 하고 보스를 최소4패턴·과부하 전개로 확장한다. 배포 자료·웹 사례 분석에서 예고→행동 확정→회복, 반복 억제, 강공격의 안전 경로를 도출한다. 원작 자산은 복제하지 않는다.

## Technical Context

- **Language/Dependencies**: Python + Pico2D 1.5.1, 추가 런타임 의존성 없음.
- **Runtime**: .venv/ 게임, .local-tools/python/ 제작. 기존 설치 환경을 junction으로 재사용.
- **Platform/Performance**: Windows, 1280×720·1024×720. 기존 고정 시간 전투 스윕 유지.
- **Testing**: 상태 전이·공격 취소·시간 분할의 표적 단위 검사, 실제 SDL 전 종과 보스 입력 회피·처치. 전체 회귀 제외.

## Constitution Check

- [x] 사용자 요청과 수치 제안을 구분하고 PR 전 승인 대기를 만들지 않는다.
- [x] 아트·규칙·구조·진행 문서를 확인했다.
- [x] 실제 화면·입력과 문서 대응 검증을 계획했다.
- [x] 기존 엔진·충돌·자산 시스템을 사용한다.

## Decisions & Alternatives

몸체의 PSU 실루엣은 유지하되 상태별 자세와 파티클·전류·케이블 궤적을 강화한다. 보스 체력은 여러 패턴을 겪을 수 있도록 재조정하며 과부하는 이미 예고한 공격이 끝난 뒤 전환한다. 새 공격은 낮은 진행파로 기존 정지 범위 공격과 대응을 구별한다. 강공격 후 안전 반격을 보장한다. 신호 없는 무작위 연타와 화면 전체를 가리는 지속 섬광은 사용하지 않는다.

## Project Structure & Interfaces

- game/enemy.py: 일반5종과 보스 상태·선택·피해 궤적. 기존 motion/extra_attacks 계약 유지.
- game/enemy_effects.py: 기존 RenderItem·SpriteFrame으로 상태 시계에 맞는 효과 출력.
- game/scene.py, game/combat_feedback.py: 보스 이벤트·카메라·처치 연출 연결.
- assets/enemies/: 시간 메타데이터·독립 보스 FX 시트. 공용 작은 탄을 보스용으로 덮어쓰지 않는다.
- scripts/bake-effects/: pixelfx 기반 재현 가능한 시트 제작, 기존 제작기 시간 동기화.
- tests/unit/test_enemy_combat_quality.py, tests/smoke/enemy_combat_quality_smoke.py: 복잡한 전이·취소·시간 경계와 실제 전투 검증.

## Documentation Impact (mandatory)

feature/enemy-combat-quality 브랜치. 주 에이전트가 화면·통합·docs·검증을 담당한다. 독립 연구는 sol/high, 배포 자료·런타임은 astra/high에 위임한다. 동시 쓰기는 파일 단위 소유를 분리한다.

| 요구사항 | 기준 docs | 변경 | 시점 | 검증 |
|---|---|---|---|---|
| FR-001~002 | docs/research/enemy-combat-quality.md | 전 종 평가·참조 지표 | 연구 후 | 화면·출처 |
| FR-003~007 | docs/systems/basic-enemy.md | 동작·난도·보스 전개 | 구현 후 | 코드·실제 입력 |
| FR-005~006 | docs/art-direction.md | 신호·효과 미술 기준 | 제작 후 | 전후 화면 |
| FR-008 | docs/art-direction.md, architecture.md, systems/basic-enemy.md | 전 종 고정2배 표시·피벗과 마스크 공유·무외곽선 자세 | 후속 통합 | 실제 SDL·격자·접지 |
| SC-DOC | docs/architecture.md, game-design.md, progress.md | 구현 경계·의도·미확인 | 각 증분 | 링크·대응 |

## Verification & Risks

클립 시간과 TIMINGS 불일치, 여러 탄의 중복 피해, 전환 중 판정 변경, 방 이탈 후 잔여 피해, 화면 가림을 우선 검사한다. 자동 조작 성공은 사람의 재미 평가를 대신하지 않는다. 일반 적과 보스 증분별로 검증·docs·verification을 함께 커밋한다.
