# Implementation Plan

**Date**: 2026-11-30 | **Status**: Ready | **Spec**: [spec.md](spec.md)

## Summary

CharacterScene의 공통 입력에서 F8을 처리하고 기존 장면 전환·보스 배치·재시작을 재사용한다. 테스트 진입 옵션으로 접지·권선과 안전한 위치를 준비한다. RegionScene은 공통 입력을 상속한다.

Windows 설정 변경 대신 전경 게임 창의 Shift만 키보드 훅에서 SDL 입력으로 전달한다. 엔진 종료에서 훅을 해제한다. OS 설정을 임시 변경하는 방식도 사용하지 않는다.

## Constitution Check

- [x] 사용자 요청 범위와 Windows 설정 금지 제약 반영.
- [x] Python + Pico2D와 기존 의존성 유지.
- [x] feature/boss-test-hotkey에 관련 변경만 커밋.

## Verification & Documentation

네 구역·일시정지·사망·오프닝·반복 입력의 표적 통합 검사와 실제 SDL F8 smoke를 선택한다. Windows 훅은 콜백·포커스·해제 검사와 실제 입력 전달을 확인한다. 전체 회귀는 범위 밖이다. .venv가 없는 워크트리이므로 D:/GitHub/circuit-warden/.venv/Scripts/python.exe를 명시한다. 명세의 docs 계약과 verification을 갱신한다.

서브에이전트 gpt-6.2-sol/low는 Windows 입력과 관련 검사, 주 에이전트는 게임 장면·문서·통합 검증을 담당한다.
