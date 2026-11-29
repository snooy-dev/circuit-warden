# Verification: PC 점등과 전원 인렛에서 시작하는 오프닝

**확인일**: 2026-11-29
**대상**: `feature/power-inlet-opening`의 분리된 워크트리. 게임 의존성은 원본 프로젝트의 게임 가상 환경을 사용했다.

## 자동 검사

```powershell
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_cutscene_skip_accepts_following_movement_before_update tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_cutscene_hands_off_naturally_and_restart_only_plays_short_entry
```

2개 통과(1.217초). PC 화면, 전환 후, 방전 직후, 인계 직전에 Escape와 Skip 클릭을 각각 적용하고, 같은 입력 묶음의 이동과 기존 카메라·시작 위치·접지를 확인했다. 자연 종료 때 조작 인계와 R의 짧은 등장도 확인했다. FR-003~005, SC-002.

## 실제 SDL 창

```powershell
$previewRoot = Join-Path $env:TEMP 'circuit-warden-power-opening'
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B scripts/preview-power-opening.py --native --width 1280 --output-dir (Join-Path $previewRoot '1280')
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B scripts/preview-power-opening.py --native --width 1024 --output-dir (Join-Path $previewRoot '1024')
```

두 명령이 각각 종료 코드 0과 20fps PNG 120장을 남겼다. 첫 캡처에서 2.7초 착지 자세 하단이 잘려 카메라 인계 구간과 검은 띠가 걷히는 시점을 앞당겼다. 최종 캡처는 두 창에서 PC 점등과 팬 회전, 인렛 단자, 약 2.40초 방전, 2.70초 바닥의 착지 자세, 3.60초 대기 자세, 5.20초 조작 HUD를 확인했다. SC-001, SC-003. [6초 실제 실행 GIF](../../docs/figures/power-inlet-opening/preview.gif) · [대표 시점](../../docs/figures/power-inlet-opening/contact.jpg)

별도의 임시 Windows SDL 입력 검사도 다음 명령으로 실행했다.

```powershell
$probe = Join-Path $env:TEMP 'circuit-warden-power-opening/native-input.py'
$env:PYTHONPATH = (Get-Location).Path
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B $probe
```

6개 시나리오 통과, 종료 코드 0이다. 실제 SDL 창과 엔진 이벤트 큐에서 다음을 확인했다.

- 두 창 크기에서 타이틀 Enter → PC 화면 Escape 또는 인렛 화면 Skip 클릭과 후속 D → 첫 방 이동·접지 → R 짧은 등장 → Escape 종료.
- 기본 창에서 타이틀 → 5초 자연 인계 → D 이동 → R 짧은 등장.
- 훈련장에서 컷신 없이 들어가 D 이동과 Escape 종료.

## 코드와 기준 문서

- `game/power_supply_map.py`는 기존 `power_entry`를 인렛 중앙 단자 끝에 연결하고 아트만 그린다. 같은 방의 시작 좌표·충돌·통로는 기존 배치 데이터를 사용한다.
- [게임 설계](../../docs/game-design.md#오프닝-스토리-컷신), [아트 기준](../../docs/art-direction.md#오프닝-스토리-컷신), [기술 구조](../../docs/architecture.md), [진행 상태](../../docs/progress.md)에 미리보기의 연출과 현재 상태를 반영했다.
- 명세·계획·작업 문서의 선행 검사를 실행하고 12개 고유 작업 ID, 문서의 상대 경로와 공백을 확인했다. `git diff --check`가 통과했다.

## 남은 확인

사용자 직접 플레이와 최종 아트 평가는 남아 있다. 현재 엔진의 오디오 비활성 설정을 유지했으며 테스트 범위는 화면·입력·조작 인계다. 범위 밖인 전체 회귀는 실행하지 않았다.
