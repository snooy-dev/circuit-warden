# Implementation Plan: 공중 전하 생성

**Date**: 2026-11-30 | **Status**: Ready | **Spec**: [spec.md](spec.md)

## Summary

기존 GameplayLevel 후보 검색에 공중 상단 우선순위를 더하고 회당 한도를 3으로 줄인다. 기존 전하를 점유 공간에 포함하고 개별 남은 수명을 레벨에서 관리한다. 기존 제거 함수·입력·HUD를 재사용한다. 새 의존성 없음.

## Constitution Check

- [x] R당 3개·한 칸 소비는 사용자 선택이다.
- [x] 누적 보존과 상단 우선순위는 요청을 구현하는 기술 선택으로 공개했다.
- [x] 효과는 제안만 작성한다.
- [x] 현재 체크아웃의 새 feature/aerial-charge-generation 브랜치를 사용한다.

## Verification & Risks

개별 수명·예약·부분 생성·충돌 간격은 표적 자동 검사한다. 실제 SDL 창에서 생성·입력·전하 이동·HUD를 확인한다. 전체 회귀는 범위 밖이다. 현재 워크트리에 .venv가 없어 기존 게임 환경 D:/GitHub/circuit-warden/.venv/Scripts/python.exe를 명시적으로 사용한다. 게임 환경을 변경하지 않는다.

주 에이전트가 코드·문서·검사를 작성한다. gpt-6.2-sol/high 서브에이전트는 독립 읽기 검토만 맡는다. 모델은 상태 전이·후보 검색의 일상적인 코드 검토에 맞춰 선택했다.

## Documentation Impact

spec의 문서 계약과 검증 근거를 함께 갱신·커밋한다. 최종 공중 높이와 연출 미술은 사용자 직접 평가 전이다.
