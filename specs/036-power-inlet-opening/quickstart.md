# Quickstart: 네 컷 오프닝 미리보기 확인

별도 워크트리를 현재 폴더로 두고 기존 게임 가상 환경을 사용한다. 아래 캡처는 SDL dummy/software로 실행한다.

```powershell
$previewRoot = Join-Path $env:TEMP 'circuit-warden-power-opening/v2'
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B scripts/preview-power-opening.py --width 1280 --output-dir (Join-Path $previewRoot '1280')
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B scripts/preview-power-opening.py --width 1024 --output-dir (Join-Path $previewRoot '1024')
```

1. 두 크기의 프레임에서 기판 일부의 상태등이 켜지고 인렛 후면 단자의 근접 스파크로 전환되는지 확인한다.
2. 인렛의 같은 단자에서 바닥으로 방전이 이어지는지 확인한다. 워든의 착지 전신과 대기 자세가 같은 플레이 카메라 구도에 들어와야 한다.
3. 약 5초에 조작이 인계되고 인계 전 Skip이 보이는지 확인한다. GIF와 대표 시점을 뽑는다.
4. 관련 전원 구역 통합 검사에서 두 방식의 건너뛰기, 같은 이벤트 묶음의 후속 이동, 자연 인계, R과 기존 시작 위치를 확인한다. 훈련장은 기존 별도 진입 경로를 코드와 대조한다.
5. 실제 명령과 결과를 `verification.md`에 남긴다. 사용자 확인은 GIF로 진행한다.
