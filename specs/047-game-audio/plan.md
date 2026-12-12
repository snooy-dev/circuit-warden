# Implementation Plan — 회로 사운드

[명세](spec.md)와 [장면 계약](../../docs/architecture.md)에 따라 직접 합성한 WAV를 assets/audio에 배포한다. Pico2D의 SDL_mixer를 사용하며 별도 설치는 없다. 신스 편곡과 음량은 구현 기본값이다. 기존 전투·이동 이벤트를 재사용하고 정지 중 음악을 줄인다. 새 설정 UI와 진행 규칙 변경은 제외한다.

## Constitution Check
실행 환경과 사용자 결정권을 유지한다. 음원과 이벤트, 장치 부재 및 해제를 확인하고 구조·진행 문서와 검증 기록을 갱신한다.
