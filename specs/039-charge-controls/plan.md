# Implementation Plan: 전하 활성 복구와 일시정지 메뉴

**Date**: 2026-11-29 | **Spec**: [명세](spec.md) | **Status**: Ready

## Summary

전하 경로 차단은 현재 방의 rim과 닫힌 셔터만 사용한다. 전체 이동 충돌과 도착점 검사는 유지한다. R 생성은 기존 GameplayMode에 연결하고 Esc 메뉴는 CharacterScene과 후반 RegionScene에 적용한다.

## Technical Context

Python + Pico2D, 기존 MenuItem·ButtonInput·Canvas를 재사용한다. 작업트리의 .venv가 없어 기존 게임 환경 D:/GitHub/circuit-warden/.venv/Scripts/python.exe로 실행하며 새 의존성을 추가하지 않는다. 전하 거리·입력·메뉴 상태와 설정의 직접 영향만 검사한다.

## Constitution Check

- [x] 사용자 결정과 메뉴 배치 기술 선택을 구분했다.
- [x] 기준 docs와 실제 사거리·차단 코드 및 Git 이력을 대조했다.
- [x] docs와 검증 갱신을 포함했다.
- [x] 기존 엔진·아트를 재사용한다.

## Decisions & Alternatives

기본 반경을 임의로 늘리는 대신 모든 지형을 경로 차단에 사용한 원인을 수정한다. 일반 발판을 제외해도 도착점 충돌은 유지한다. 별도 F5 재시작 가정은 사용자 Esc 메뉴 요청으로 대체한다. 정지 시 월드 update를 건너뛰고 입력 유지·예약을 정리한다. 설정 UI는 타이틀과 공유한다.

## Project Structure & Interfaces

주 에이전트: game/mode.py, game/power_supply_map.py, 기존 관련 tests, docs/specs. 메뉴 담당: game/scene.py, region_scene.py, title.py, pause_menu.py, character.py 입력 정리, story_intro.py 안내, engine/display.py 설정 조회 및 test_pause_menu.py. 파일 담당을 분리했다. feature/charge-controls에서 작업한다.

독립 원인 분석은 gpt-6.2-astra/high(이력·충돌 분석), 메뉴 구현은 gpt-6.2-sol/high(UI 상태·공유 코드)을 사용한다. 주 에이전트가 최종 통합·실제 창 확인을 맡는다.

## Documentation Impact (mandatory)

전하·기본 조작·기본 적·기술 구조를 현재 입력/정지 규칙과 일치시키고 progress에 결과를 기록한다. 기존 018/022 명세는 당시 근거이며 이번 변경은 039가 소유한다. 아트·README·레벨 배치 데이터는 변경하지 않는다.

## Verification & Risks

기존 생성·소비·키 반복·좌표·강화 사거리의 개별 검사, FAN INTAKE 발판 회귀·격벽·시야 유지 검사, 메뉴 정지·재개·재시작·설정·타이틀 전환 표적 검사와 실제 SDL 입력을 수행한다. 유효한 검사 결과를 재사용하며 전체 회귀는 실행하지 않는다. 사람의 조작감은 별도다.
