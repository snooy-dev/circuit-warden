# Implementation Plan: 화면 가장자리 비네팅

**Branch**: `feature/screen-vignette` | **Date**: 2026-11-30 | **Spec**: [spec.md](spec.md)

## Summary

검정 RGBA 마스크를 오프라인으로 생성하고 기존 CharacterScene.draw의 공통 월드 합성 경로에 추가한다. RegionScene도 이 경로를 상속한다. 기존 ImageStore와 SDL 선형 필터를 사용하며 새 런타임 의존성은 없다.

## Technical Context

512×512 마스크의 정규화 타원 반경 0.45 안은 투명하다. 반경 1.35까지 smoothstep으로 최대 알파 0.62에 도달한다. 가로·세로 출력 크기에 맞춰 늘리며 지도 전에 360행 월드 타깃에 합성한다. 원작 수치 복제가 아닌 이 프로젝트의 가독성 기준이다.

## Constitution Check

요청된 시각 효과만 변경하며 물리·입력·카메라 논리는 유지한다. 문서·자산·코드를 함께 관리하고 표적 SDL 검사만 수행한다.

## Validation and Documentation

두 창 비율의 표적 검사에서 네 구역과 오프닝을 로드하고 전후 화면·중앙 및 주변 픽셀·HUD/지도·해제를 확인한다. 실제 화면을 관찰하고 사용자 미술 선호와 전체 플레이 검사는 미확인으로 구분한다. docs/art-direction.md·architecture.md·progress.md를 동기화한다.
