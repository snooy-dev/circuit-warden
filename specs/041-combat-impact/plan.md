# Implementation Plan: 전투 타격감

**Date**: 2026-11-30 | **Spec**: [spec.md](spec.md) | **Status**: Ready

## Summary

설치된 기준 작품의 동작을 확인하고 기존 GameplayLevel 전투 확정 지점에 공통 피드백을 연결한다. 시간 변화는 게임 전투 계층에서 처리하며 엔진 전체 시계를 변경하지 않는다. 처치는 논리적으로 즉시 확정하고 별도 시각 객체를 남긴다.

## Technical Context

Python + Pico2D. 기존 게임 가상환경을 사용한다. 이미지 마스크 제작은 도구 환경에서만 수행한다. 일반/아래 검격·다중 타격·피격·리셋·방 전환에 영향을 주는 개별 검사와 실제 창 캡처를 선택한다.

## Constitution Check

- [x] 사용자 범위와 환산 판단을 구분한다.
- [x] 기존 규칙과 공통 호출부를 확인했다.
- [x] 문서와 실제 검증을 함께 수행한다.
- [x] 새 엔진·서버·런타임 의존성을 추가하지 않는다.

## Project Structure & Interfaces

game/scene.py·region_scene.py의 전투·렌더 연결, game/character.py·enemy.py의 반동·몸체 반응, game/effects.py 및 전투 전용 효과를 사용한다. 화면 흔들림은 그리기 중에만 적용하고 원래 변환을 복원한다. 메인 에이전트가 통합을 담당하고 독립 조사·검증은 파일 수정 없이 위임한다.

## Documentation Impact (mandatory)

spec의 문서 계약에 따라 갱신한다. 검증된 증분을 feature/combat-impact에 커밋한다. 원작 고유 시스템은 추가하지 않으며 기존 검사 중 변경한 시간 계약만 근거에 맞춰 수정한다.
