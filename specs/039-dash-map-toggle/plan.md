# Implementation Plan: 대시 속도와 지도 토글

## Technical Context
Python + Pico2D 기존 Character와 CharacterScene을 수정한다. DASH_DISTANCE는 몸통 높이 2배를 유지하고 DASH_SECONDS를 .2/1.5로 줄인다. 원본 잔상 효과의 이동 12프레임도 가속해 위치를 맞추며 이후 잔광 시간은 유지한다. engine/events.py가 SDL 반복 입력을 이미 제거하므로 별도 키 상태를 추가하지 않는다.

## Constitution Check
요청 범위 안의 시험값 변경이다. 신규 엔진·의존성·아트·게임 규칙 확장은 없다. 명세 FR-001~003과 현재 구현의 충돌·누락을 확인했다. 작은 단일 변경으로 위임하지 않는다.

## Verification & Documentation
기존 대시 거리·공중 체공·벽 충돌 검사와 지도 입력/재시작 검사를 선택한다. 실제 창에서 SDL Tab 입력과 반복 억제를 확인한다. 현재 규칙·설계·구조·progress를 동기화하고 verification에 명령·결과·미확인을 기록한다. 기존 지도 smoke는 닫기 입력을 토글 방식에 맞춘다.
