# Implementation Plan: 에셋 정리

**Date**: 2026-11-29 | **Spec**: [spec.md](spec.md) | **Status**: Ready

## Summary

기존 브랜치의 통합 준비 정리로 진행한다. 실사용 추적과 정적 조사로 미사용 출력을 제거한다. 버전 폴더는 역할별 경로로 옮기고 Python·제작 스크립트·메타데이터·문서 참조를 동기화한다.

## Technical Context

- **Language/Dependencies**: 기존 Python + Pico2D, 의존성 변경 없음.
- **Runtime**: 게임 `.venv/`, 도구 환경 유지.
- **Platform/Performance**: Windows, 현재 화면·속도 유지.
- **Testing**: SDL dummy에서 타이틀·오프닝·네 구역 자산 로딩/그리기, 이동 해시, 경로 참조, 공백 검사. 전체 회귀 제외.

## Constitution Check

- [x] 사용자 요청의 정리 범위와 과거 자료 보존 구분.
- [x] 기준 docs 확인, README 수정 제외.
- [x] 문서 영향·검증 계획 포함.
- [x] 의존성·새 서비스 추가 없음.

## Decisions & Alternatives

`assets/levels/environment/` 아래 components·structure·backgrounds·provenance로 현재 환경 자산을 분류한다. 버전 이름은 출처 기록에만 남긴다. 단순 텍스트 미검색을 삭제 근거로 삼지 않고 동적 경로와 제작 입력을 확인한다.

## Project Structure & Interfaces

assets/levels, game/environment_assemblies.py, game/region_scene.py, game/service_passage.py, game/power_supply_map.py, scripts/pack-level-audit.py 및 해당 텍스트 참조. JSON 자료는 기존 구조 유지. 외부 API 계약은 없다.

## Documentation Impact (mandatory)

| 요구사항 | 기준 docs | 변경 | 시점 | 검증 |
|---|---|---|---|---|
| FR-001/003 | art-direction.md | 보존 기준 | 구현 | 삭제 목록 대조 |
| FR-002 | architecture.md, level-audit.md, level-environments.md | 경로 | 구현 | 링크·해시 |
| FR-004 | progress.md | 결과·한계 | 검증 후 | verification.md |

현재 feature/warden-dash-fx에서 PR 선행 정리. 주 에이전트만 수정한다. 독립 자산 조사만 gpt-6.2-sol/high 읽기 전용 위임. 사용자 미커밋 변경은 tmp/asset-cleanup/original에 복사하고 커밋에서 분리한다.

## Verification & Risks

표본 추적으로 동적 모든 분기를 보장하지 않으므로 정적 로딩과 JSON·제작 참조도 대조한다. 원화·검증 화면·라이선스를 남긴다. 이름 변경은 바이트 해시로 증명하고 화면 미술 재평가는 하지 않는다.

## 후속 정리 계획 (2026-11-30)

feature/art-git-cleanup에서 사용자 파일 315개 해시를 먼저 보존한다. 게임용 20개 파일은 assets/warden/로 복사하고 원래 로컬 파일도 유지한다. 런타임 1곳과 제작 스크립트의 현재 경로를 치환한다. git rm --cached로 art 전체를 제외하며 .gitignore와 AGENTS·아트 기준·도구 구성·기술 구조·progress를 동기화한다. 기존 18종 클립 로딩 검사와 해시·추적·ignore·공백 검사를 선택하고 전체 회귀와 화면 미술 평가는 생략한다. 과거 specs의 당시 경로는 역사적 근거로 보존한다.
