# Quickstart: 시작 연출 확인

게임 의존성이 준비된 프로젝트 PowerShell에서 실행한다. 별도 워크트리에 `.venv/`가 없는 경우 해당 워크트리를 현재 폴더로 두고, 원본 프로젝트의 `D:/GitHub/circuit-warden/.venv/Scripts/python.exe`를 아래와 같은 인수로 실행한다.

```powershell
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe main.py --training
```

1. New Game을 선택하고 조작을 넘길 때까지 시간을 확인한다. PC 내부 점등, 냉각 팬 회전, PSU 내부 인렛 뒷단자의 스파크, 아래 바닥에서 워든 등장 순서가 보여야 한다. 플레이로 넘어가면 A/D로 바로 이동한다.
2. 새 실행에서 PC 내부 화면 중 Escape를 누른다. 또 다른 실행에서 인렛 화면의 Skip을 누른다. 같은 첫 방의 시작 위치에서 이동할 수 있어야 한다.
3. 기본 창과 1024×720 창에서 점등 화면, 인렛 단자와 스파크 위치, 워든 접지, Skip 표시·클릭을 확인한다.
4. 플레이 중 R을 누르면 짧은 등장만 보이고 훈련장은 바로 조작할 수 있어야 한다.
5. 기존 인계 검사에서 Skip 이후 같은 배치의 후속 입력을 확인한다. 실행 및 관찰 결과를 `verification.md`에 기록한다.
