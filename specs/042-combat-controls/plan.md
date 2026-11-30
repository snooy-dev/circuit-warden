# Implementation Plan: 전투 조작과 교전 크기 보정

**Date**: 2026-11-30 | **Spec**: [spec.md](spec.md) | **Status**: Ready

## Summary

기존 Character 입력 예약에 클릭 방향을 보관하고 GameplayMode에서 월드 좌표를 전달한다. GameplayLevel의 단일 기술 전하를 집합으로 바꾸고 기존 유효 도착·소비·초기화 경로를 공유한다. ImpactShake에 약한 공격 반응을 추가한다.

## Technical Context

Python + Pico2D 1.5.1 + transitions 0.9.3 유지. 현재 워크트리에 .venv가 없어 기존 게임 환경 D:/GitHub/circuit-warden/.venv/Scripts/python.exe 사용. 새 의존성 없음.

## Constitution Check

- [x] 사용자 요청과 시험 수치를 구분했다.
- [x] 조작·전하·적·구조·진행 기준을 확인했다.
- [x] 표적 자동 검사·실제 창·문서 갱신을 계획했다.
- [x] 기존 엔진과 자산을 재사용한다.

## Project Structure & Interfaces

feature/combat-controls 브랜치. 주 에이전트: game/mode.py, character.py, combat_feedback.py, 조준 검사와 문서. 전하 담당: scene.py, region_scene.py, 전하 검사. 조사 담당은 읽기 전용. 조사·전하 담당은 독립 비교/상태 전이 구현에 gpt-6.2-sol high 사용. 파일 담당을 분리하며 주 에이전트가 최종 통합한다.

## Documentation Impact (mandatory)

spec의 문서 계약에 따라 입력·수명·크기·밀도·카메라 규칙을 갱신한다. 조작·전하를 검증·기록하고 적 크기·밀도 비교와 보정을 확인한다. 같은 전투 판정·실제 SDL 경로를 공유하므로 최종 통합된 증분을 함께 커밋한다.

## Verification & Risks

좌우 입력과 예약 방향, 공중 아래 베기·전하 우선, 반복 키, 다중 전하 소비와 만료·정지·초기화를 표적 검사한다. 실제 SDL에서 양쪽 클릭·아래 베기·R과 화면을 확인한다. 적 크기 변경은 접지·판정과 좁은 통로 배치를 확인한다. 전체 회귀는 실행하지 않는다. 사용자 직접 조작감은 별도다.
