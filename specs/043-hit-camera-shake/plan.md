# Implementation Plan: 적중 카메라 흔들림

[명세](spec.md)의 FR-001~003을 기존 ImpactShake와 GameplayLevel._show_sword_hit에 연결한다. Character의 공격 시작 효과 알림을 제거하고 일반 적중 프로필을 짧고 선명하게 조정한다. 새 의존성·엔진 변경 없음.

## Verification & Documentation

헛스윙 전체 구간·일반 적중·중복 발동·처치·우선순위·카메라 복원 검사를 선택한다. 기존 SDL smoke로 좌우·아래 베기·처치와 헛스윙을 확인한다. 전체 회귀는 범위 밖이다. 시스템·구조·progress와 기존 042 요구의 현재 적용 범위를 동기화한다.

## Analysis

기존 042 FR-002의 적중 무관 흔들림은 이번 사용자 정정으로 대체한다. 일반 적중은 전역 정지를 추가하지 않는다. 보스와 일반 적의 공통 피해 확정 경로를 재사용한다.
