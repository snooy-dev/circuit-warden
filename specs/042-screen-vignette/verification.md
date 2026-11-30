# Verification: 화면 가장자리 비네팅

## 결과

2026-11-30 구현·표적 검사 완료. 512×512 검정 알파 마스크를 공통 플레이 렌더 경로에 연결했다. 중앙 알파 0, 모서리 최대 158/255이며 매 프레임 한 번 합성한다. 원작 수치·자산을 복제하지 않았다.

## 실제 명령과 자동 검사

현재 작업트리에는 `.venv`가 없어 같은 프로젝트 기본 checkout의 기존 게임 환경 `D:/GitHub/circuit-warden/.venv/Scripts/python.exe`를 사용했다. 실행 위치는 이번 작업트리 루트이며 새 의존성은 설치하지 않았다.

```powershell
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -m tests.smoke.vignette_smoke --output-dir art/vignette-check/wide --size 1280 720
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -m tests.smoke.vignette_smoke --output-dir art/vignette-check/narrow --size 960 720
git diff --check
```

- 실제 SDL 렌더러에서 대기전원·주 변환부·출력부·냉각부·오프닝 각각 5건, 두 크기 총 10건 통과.
- 같은 상태에서 마스크 합성만 생략한 화면과 비교: 중앙 20% 사각형 표본이 완전히 동일하다. 밝기가 있는 좌우 가장자리 표본의 합은 원본의 90% 미만이다.
- 같은 프레임 재그리기에서 이미지 개수 불변, 이미지 참조 재사용, 종료 후 마스크 참조의 closed를 확인했다.
- 흔들림 활성화 후에도 마스크 목적 사각형은 전체 화면이다. 지도·HUD·메뉴의 호출 순서를 검사했다.
- 제작 환경 `D:/GitHub/circuit-warden/.local-tools/python/Scripts/python.exe`에서 생성기를 runpy로 재실행한 바이트 일치와 중앙 알파 0·모서리 알파 158·변 중앙의 낮은 알파를 assert로 확인했다.
- 초기 검사에서 기존 냉각부 보조 함수의 오래된 접지 좌표 단언이 실패했다. 냉각부의 현행 기본 진입 화면을 검사하도록 수정했다. 최초 그리기의 기존 지연 이미지 로딩은 예열 후 개수 비교로 반영했다.

## 화면 관찰

`art/vignette-check/`에 실제 SDL 전후·메뉴 화면 30장을 로컬 보존했다. 주 변환부·출력부의 1280×720, 냉각부의 960×720과 지도 위 일시정지 화면을 직접 열어 확인했다. 중앙 가독성, 부드러운 모서리 감광, 안내문과 메뉴의 선명도를 확인했다. 이 화면은 정지 캡처이며 사람의 연속 플레이 검사가 아니다.

## 문서 대응과 한계

FR-001~004를 공통 enter/draw, 마스크 생성기 및 표적 SDL 검사로 연결했다. 아트 기준·기술 구조·진행 상태를 갱신했다. README·게임 규칙·입력·물리는 변경하지 않았다.

전체 회귀·39실 전수 검사·사용자 직접 플레이·실행 중 연속 창 리사이즈·GPU 성능 측정은 범위에 포함하지 않았다. 두 시작 창 비율과 반복 draw의 자원 재사용만 검증했다. 최종 비네팅 강도에 대한 사용자 미술 선호는 미확인이다.
