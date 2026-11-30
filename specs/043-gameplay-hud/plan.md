# Implementation Plan: 전하 재고와 인게임 HUD

**Date**: 2026-11-30 | **Spec**: [spec.md](spec.md) | **Status**: Ready

## Summary

기존 ChargeArt 활성/비활성 프레임을 재사용하고 코어는 정수 픽셀 원화로 그린다. 공통 CharacterScene 출력에서 HUD를 그려 RegionScene에도 적용한다. 단일 타이머에 3회 재고를 추가하고 ServiceRun이 전달한다.

## Technical Context

- Python 3.14 + Pico2D, 추가 의존성 없음.
- 이 워크트리에 .venv가 없어 원본 checkout의 게임 환경 `D:/GitHub/circuit-warden/.venv/Scripts/python.exe`를 명시해 실행한다. 전역/도구 환경은 변경하지 않는다.
- 표적 충전 상태 전이 자동 검사와 실제 SDL 두 창 크기·구역별 화면/입력 검사만 수행한다.

## Constitution Check

- [x] 사용자 결정과 회복·묶음 교체 기본값을 구분했다.
- [x] 현재 규칙과 체력 숨김의 변경을 확인했다.
- [x] docs·화면·상태 전이 검증을 포함한다.
- [x] 다른 엔진·서버·새 의존성은 없다.

## Project Structure & Interfaces

- `game/gameplay_hud.py`: 정수 픽셀 코어 원화와 화면 고정 출력.
- `game/scene.py`, `game/region_scene.py`: 출력/충전/장면 보존 통합.
- `game/service_passage.py`, `game/charge.py`: 재고 전달과 상한.
- `tests/integration/`: 연속 사용·회복·정지·왕복의 직접 영향 검사.
- `tests/smoke/gameplay_hud_smoke.py`: 실제 SDL 창·키 입력·캡처.

## Decisions & Alternatives

작은 픽셀 코어는 생성 이미지에서 자르지 않고 코드 원화로 재현해 동일 픽셀 폭·빈 상태를 보장한다. 전하에는 실제 자산을 사용한다. 기존 하단 구역 안내는 유지한다.

## Documentation Impact (mandatory)

spec의 계약 6문서를 갱신한다. 브랜치는 `feature/gameplay-hud`. `gpt-6.2-astra/high` 에이전트가 충전 규칙·검사 파일을 맡고, 주 에이전트가 HUD·문서·화면 검증을 맡는다. 에이전트가 공유 scene 파일 작업을 끝낸 뒤 HUD 연결을 순차 적용한다. 하나의 기능 증분으로 검증·문서·커밋한다.

## Verification & Risks

소모 타이머 재시작으로 회복이 밀리거나 장면 왕복으로 재고가 복제되는 위험을 자동 검사한다. 실제 화면에서 원화 대비·메뉴/지도·오프닝 가림과 재시작을 확인한다. 전체 회귀는 범위 밖이다.
