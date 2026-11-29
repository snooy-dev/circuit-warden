# Verification: 기판 상태등과 전원 인렛에서 시작하는 오프닝

**확인일**: 2026-11-29
**대상**: `feature/power-inlet-opening`의 분리된 워크트리. 게임 의존성은 원본 프로젝트의 게임 가상 환경을 사용한다.

## 승인된 네 컷의 재구현

[네 컷 구도](../../docs/figures/power-inlet-opening/storyboard-v2.png)를 기준으로 기판 점등 전후와 인렛 아트를 제작해 기존 오프닝에 연결했다. 사용자 요청에 따라 보이는 게임 창을 띄우지 않고 SDL dummy/software 캡처로 GIF를 제작한다.

### 관련 자동 검사

```powershell
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_cutscene_skip_accepts_following_movement_before_update tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_cutscene_hands_off_naturally_and_restart_only_plays_short_entry
```

2개 통과(0.767초). 네 시점의 Escape와 Skip 클릭, 같은 입력 묶음의 후속 이동, 자연 종료와 R 재시작의 기존 등장, 시작 위치와 접지를 확인했다. 후속 카메라·인렛 위치 보정은 이 상태 경로와 테스트에 영향이 없어 결과를 재사용했다. `main.py`가 호출하는 `game/scene.py`에서 `--training`의 별도 진입을 코드로 대조했다. FR-003~005, SC-002.

### SDL dummy/software 화면

```powershell
$previewRoot = Join-Path $env:TEMP 'circuit-warden-power-opening/v2'
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B scripts/preview-power-opening.py --width 1280 --output-dir (Join-Path $previewRoot '1280')
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B scripts/preview-power-opening.py --width 1024 --output-dir (Join-Path $previewRoot '1024')
```

첫 캡처에서 인렛 단자와 긴 방전의 시작점이 어긋나고 1024×720 근접 화면의 왼쪽 단자가 잘렸다. 인렛 원화의 앵커를 보정하고 근접 카메라가 두 단자를 담도록 시야를 넓혔다. 최종 캡처는 두 크기에서 각각 20fps PNG 120장을 남겼다. 대표 시점 16장을 직접 확인했다. 두 크기 모두 0.05초 소등과 0.65초의 작은 상태등, 1.60초와 2.00초의 인렛 단자·스파크, 2.90초의 오른쪽 단자에서 바닥까지 이어지는 방전, 3.20초의 워든 착지 전신과 3.80초의 대기 자세, 5.20초의 같은 구도와 플레이 HUD가 보인다. 1024×720 근접 화면에서도 두 단자가 보인다. GIF는 640×360으로 6초(연출 5초와 인계 뒤 1초)다. SC-001, SC-003. [미리보기 GIF](../../docs/figures/power-inlet-opening/preview-v2.gif) · [두 출력 크기의 대표 시점](../../docs/figures/power-inlet-opening/contact-v2.jpg)

### 문서와 남은 확인

게임 설계, 아트 기준, 기술 구조, 진행 상태를 구현과 대조했다. 인렛은 기존 `power_entry`에 맞췄고 시작 바닥과 방 연결 데이터에는 변경이 없다. [원화 근거](../../assets/levels/power-supply/opening-v2-art.json)

보이는 네이티브 게임 창은 사용자의 GIF 확인 요청에 따라 실행하지 않았다. 전체 회귀 검사는 범위 밖이며, 기존 오디오 비활성 설정을 유지했다. 사용자가 승인한 대상은 네 컷의 구도다. 최종 GIF의 아트 평가와 사용자 직접 플레이는 남아 있다.

## 이전 미리보기 기준선

이하 결과는 PC 전경·팬 회전을 사용했던 이전 미리보기에서 확인했다. 새 구도의 검증 근거는 위 절에서 갱신한다.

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
