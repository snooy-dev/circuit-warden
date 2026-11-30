# Implementation Plan: 전하 재고와 인게임 HUD

**Date**: 2026-11-30 | **Spec**: [spec.md](spec.md) | **Status**: 회로형 HUD 구현·표적 검증 완료

## Summary

승인된 배터리·권선·배선을 정수 픽셀 원화로 그린다. 공통 `CharacterScene`의 HUD 출력과 플레이 갱신을 사용해 네 구역에 적용한다. 현재 체력·재고·남은 회복 시간을 표시용으로 읽는다.

## Technical Context

- Python 3.14 + Pico2D, 추가 의존성 없음.
- 이 워크트리에 .venv가 없어 원본 checkout의 게임 환경 `D:/GitHub/circuit-warden/.venv/Scripts/python.exe`를 명시해 실행한다. 전역/도구 환경은 변경하지 않는다.
- 직접 영향을 받는 상태 전이 검사와 두 창 크기의 실제 SDL 구역별 화면·입력으로 확인한다.

## Constitution Check

- [x] 사용자 결정과 회복·묶음 교체 기본값을 구분했다.
- [x] 이미 적용한 재고·회복·체력 규칙과 이번 표시 변경의 경계를 확인했다.
- [x] docs·화면·상태 전이 검증을 포함한다.
- [x] 다른 엔진·서버·새 의존성은 없다.

## Project Structure & Interfaces

- `game/gameplay_hud.py`에 회로형 원화와 화면 고정 표시, 실시간 효과를 둔다.
- `game/scene.py`의 공통 출력·갱신·재시작에 연결한다. `RegionScene`은 공통 경로를 상속한다.
- 기존 `ServiceRun`의 재고·회복 시간 인계로 방·장면 이동 후 표시를 맞춘다.
- 관련 통합 검사와 `tests/smoke/gameplay_hud_smoke.py`로 상태 전이·실제 SDL 화면을 확인한다.

## Decisions & Alternatives

회로형 원화와 효과를 같은 정수 픽셀 기준으로 그린다. 밝은 권선에만 이동광을 흘리고 방전은 줄어든 권선의 어두운 몸체가 읽히도록 제한한다. 배터리의 충전 진행은 실제로 다음 한 칸이 돌아올 층 안에 제한한다. 효과 시간은 플레이 갱신을 따르며, 최초 진입·재시작의 초기 상태를 일회 이벤트로 해석하지 않는다.

## Documentation Impact (mandatory)

`feature/gameplay-hud`에서 [명세의 문서 계약](spec.md#documentation-contract-mandatory)에 해당하는 문서와 verification을 갱신한다. 주 에이전트가 런타임·검증을 맡고 문서 갱신은 파일 담당을 나눠 병행한다. 구현·검증·문서를 한 증분으로 대조한다.

## Verification & Risks

실제 SDL 화면에서 밝은 층과 충전 표시의 차이, 권선의 방전 중 어두운 몸체, 일시정지·재시작, 메뉴·지도·오프닝의 출력 순서를 확인한다. 시간에 따른 상태 변화는 관련 표적 검사로 대조한다.

## 우클릭 표시 구현

GameplayMode.nearest_charge를 좌클릭·우클릭·미리보기에서 공유한다. 장면 출력 직전 대상을 결정하고 Charge의 월드 출력에 표식을 추가해 방 가림과 카메라를 공유한다. 전하 시스템·아트 기준·진행 상태·검증 근거를 갱신한다. 기존 자동 선택 검사와 실제 SDL 전후 화면을 선택한다.

하단 안내 제거는 PowerSupplyMap.navigation_hint의 기본 반환만 None으로 바꾼다. Tab 입력·지도 출력은 유지한다. 실제 SDL 기본 화면과 지도 토글을 확인하고 architecture/progress/verification을 동기화한다.
