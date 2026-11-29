# Implementation Plan: 영역 기반 카메라

**Date**: 2026-11-29 | **Spec**: [spec.md](spec.md) | **Status**: Ready

## Summary

별도 카메라 영역과 상태를 도입한다. 먼저 순수 추적 계산과 벽 점프 회귀를 확인하고 장면 전환을 연결한다. 실제 SDL 입력·렌더 결과를 확인한 뒤 현재 문서와 검증을 묶어 커밋한다.

## Technical Context

Python + Pico2D를 유지하며 의존성을 추가하지 않는다. 현재 작업트리에 .venv가 없어 같은 저장소의 게임 환경 `D:/GitHub/circuit-warden/.venv/Scripts/python.exe`를 명시한다.

## Constitution Check

- [x] 사용자 요청 범위 안에서 구현한다.
- [x] 관련 구조·현재 레벨 명세·최신 검증을 확인했다.
- [x] 영역 제한과 기존 즉시 벽 재고정 규칙의 충돌은 이번 재작성에서 교체한다.
- [x] 문서·실제 창 검사·수치 검사와 로컬 커밋을 계획한다.

## Project Structure & Interfaces

`game/room_camera.py`와 카메라 영역 데이터가 상태·허용 범위를 소유한다. `game/scene.py`·`game/region_scene.py`는 입력 후 추적과 좌표계 인계를 연결한다. 카메라 전용 단위·통합 검사와 `tests/smoke/camera_smoke.py`에서 문제 위치의 점프·대표 전환을 재현한다.

`power_supply_map.py`·`layered_environment.py`에서 공유 통로의 화면 패널을 구성하고, 적·전하의 렌더 콜백을 해당 패널로 제한한다. 현재 방의 행동·활성 조건은 그대로 유지한다. `assets/levels/power-supply/camera-zones.json`은 생성 맵과 분리해 재생성 때 카메라 구역을 잃지 않는다.

`feature/camera-zones`에서 파일 담당을 분리한다. 여러 장면의 구현은 gpt-6.2-astra/high, 독립 검사 스크립트는 gpt-6.2-sol/high가 담당하고 주 에이전트가 통합·검증·문서·커밋을 수행한다.

## Documentation Impact

구조 문서의 방 범위·연속 월드·벽 정지 설명, 레벨 문서의 추적·출구 설명을 갱신한다. 기존 034 명세의 카메라 알고리즘은 이 기능으로 대체하고 레벨 배치 근거는 유지한다. 게임 규칙·아트·도구 구성·루트 README에는 영향이 없다.

## Verification & Risks

- 축별 추적·영역 변경·낙하·재설정의 수치 회귀.
- 실맵 문제 위치 점프와 주 변환부·후반 방 전환의 좌표·시야·착지 검사.
- 두 창 크기에서 SDL 키 이벤트와 실제 렌더링을 사용하고 연속 캡처를 관찰한다.
- 위험: 전환 도중 이전 방의 원경이 사라짐, 좌표계 인계에 의한 수직 도약, 화면비 변경 후 오래된 카메라 상태. 실패 시 해당 경로만 보완·재검사한다.
