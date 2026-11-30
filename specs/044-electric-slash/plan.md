# Implementation Plan: 전기 베기 v8 통합

**Date**: 2026-11-30 | **Spec**: [spec.md](spec.md) | **Status**: Ready

## Summary

원본 Aseprite 두 쌍을 assets/warden-fx에 복사하고 Character에서 SpriteClip으로 직접 읽는다. 포즈별 zip 오버레이를 공격 시계로 샘플링하는 SpritePlayer로 대체한다.

## Technical Context

Python 3.14 + Pico2D, 기존 .venv와 ImageStore·SpriteClip·SpritePlayer·draw_sprite 재사용. 새 의존성 없음. 기존 창과 프레임 예산 유지. 표적 unittest와 실제 SDL 입력/캡처로 재생 수명과 방향을 검사한다.

## Constitution Check

- [x] 사용자 지정 원본·구현 요청과 기술 가정을 구분했다.
- [x] docs와 기존 코드의 공격 타이밍을 확인했다.
- [x] docs/검증 갱신을 포함한다.
- [x] 엔진·공격 규칙·의존성을 늘리지 않는다.

## Decisions & Alternatives

사용자 정정에 따라 효과만 기존 게임 시간에 맞춘다. 원본 0~33ms 준비, 33~231ms 원호 전개, 231~627ms 복귀를 각각 기존 일반20/100/350ms·아래30/120/210ms 경계로 재매핑한다. 프레임 픽셀은 그대로여서 검광·방전 동기화는 유지된다. 상태가 끝나면 표시도 끝나며 기존 아래 베기 적중 프레임에는 최초 완전 원호 F2를 사용한다. 별도 효과 수명·잔광 연장은 없다.

원본 가로는 왼쪽 볼록형이므로 오른쪽 공격에서 반전한다. 소켓은 발 기준 가로(56×방향,46)·배율1.3, 아래(-5×방향,-31)·배율1.7을 적용해 기존 시각 외곽 크기를 유지한다. 회전 없이 전용 아래 시트를 사용한다. 기존 전방 판정134 및 아래 판정은 유지한다.

## Project Structure & Interfaces

- game/character.py: 로더·공격 시간 매핑·전면 그리기.
- assets/warden-fx/electric-{crescent,down}.{png,json}: 변경 없는 제작 원본.
- tests/integration/test_electric_slash.py: 시간 매핑·상태 종료·취소 표적 검사.
- tests/smoke/electric_slash_smoke.py: 기존 CharacterScene 기반 양방향3종 SDL 캡처.

## Documentation Impact (mandatory)

feature/electric-slash-v8에서 단일 구현 증분을 검증 후 커밋한다. 조사만 gpt-6.2-sol/high에 읽기 전용 위임했다. docs/art-direction.md의 현재 베기 기준, docs/architecture.md의 오버레이 설명, docs/progress.md의 결과 및 verification을 갱신한다. 게임 규칙은 변경하지 않고 basic-enemy의 이전 검광 외곽 설명만 정정한다.

## Verification & Risks

원본 해시와 실제 프레임 메타데이터 확인, 여러 dt의 단발 재생·교체·취소·정지, 좌우 반전 및 양방향3종 SDL 화면을 검사한다. 기존 적중·아래 반동 표적 검사를 선택한다. 전체 회귀·사용자 직접 조작감은 범위 밖이다. 가로/아래 최대 외곽과 실제 판정의 차이는 원래의 사각 판정 한계이며 시각 확인에 기록한다.
