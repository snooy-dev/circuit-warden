# Verification: 기판 상태등과 전원 인렛에서 시작하는 오프닝

**확인일**: 2026-11-29
**대상**: `feature/power-inlet-opening`의 분리된 워크트리. 게임 의존성은 원본 프로젝트의 게임 가상 환경을 사용한다.

## 카메라 이동과 방전 접촉 시점

### PR 대상 브랜치 통합

사용자의 PR 반영 요청에 따라 기반 개발 브랜치 `feature/warden-dash-fx`를 대상으로 선택했다. `origin/main`은 현재 이력의 조상이고, 대상 브랜치의 후속 3개 커밋(달리기·대시·벽 기준 카메라)을 통합했다. 코드 충돌은 없었으며 `docs/progress.md`의 오프닝과 대시 기록을 모두 보존해 문서 충돌을 해소했다.

SDL dummy/audio dummy/software 환경에서 오프닝 개별 검사 2개와 `tests.unit.test_room_camera`, `tests.integration.test_dash_animation`을 실행했다. 14개가 4.248초에 통과했다. 원본 작업 폴더의 미커밋 변경은 PR에 포함하지 않는다. 전체 회귀는 요청 범위 밖이다.

기존 캡처 스크립트를 60fps로 실행해 1280×720과 1024×720에서 각각 360장을 저장했다(종료 코드 0). 2.183초의 선행 방전 비노출, 2.217·2.300초의 공통 단자 접점과 바닥 연결, 2.500초의 잘림 없는 착지, 5.167초의 조작 HUD 인계를 관찰했다. 게임 창은 열지 않았다. [통합 결과 GIF](../../docs/figures/power-inlet-opening/preview-integrated.gif) · [두 화면 크기](../../docs/figures/power-inlet-opening/contact-integrated.jpg)

인렛 컷부터 카메라를 움직이고, 두 번째 스파크 직후 접촉 방전을 이어 붙였다. 기존 시트가 나타나기 전에 보였던 방전 줄기와 섬광을 제거했다.

```powershell
$env:PIXELFX_DIR = 'D:/GitHub/circuit-warden/.local-tools/pixelfx'
node scripts/bake-effects/power-entry.mjs
$env:SDL_VIDEODRIVER = 'dummy'
$env:SDL_AUDIODRIVER = 'dummy'
$env:SDL_RENDER_DRIVER = 'software'
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_cutscene_skip_accepts_following_movement_before_update tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_cutscene_hands_off_naturally_and_restart_only_plays_short_entry
```

시트 생성 검사에서 접촉 전 네 프레임의 모든 RGBA 값이 0임을 확인했다. 기존 단자·바닥 접점, 시트 경계와 마지막 빈 프레임 검사도 통과했다. Skip·Escape, 같은 입력 묶음의 후속 이동, 자연 인계 및 R 검사 2개가 통과했다(0.828초).

PowerShell에서 `D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -`에 캡처용 Python을 전달했다. `scripts/preview-power-opening.py`를 로드하고 `CAPTURE_FPS = 60`과 `--width 1280` 또는 `--width 1024`, 각 `--output-dir`을 적용해 실행했다. SDL dummy/software에서 각 크기 360프레임을 저장했고 두 실행 모두 종료 코드 0이다.

첫 스파크 전인 1.533초에 이미 카메라가 물러나고 있었다. 2.167초와 2.200초 표본까지 긴 방전·섬광이 없었고, 목표 접촉 시점 2.20초 뒤의 60Hz 첫 출력 표본인 2.217초에서 바닥이 들어온 구도와 함께 방전이 보였다. 두 크기에서 프레임 133–135와 137–139의 두 펄스를 확인했다. 1024×720의 접촉·착지 표본에서 워든 전신이 잘리지 않았다. 전체 GIF는 640×360·6초다. 사용자가 GIF 확인을 요청해 보이는 게임 창은 실행하지 않았다. 전체 회귀는 범위 밖이며 최종 미술 평가는 사용자 확인 대기다. [전체 GIF](../../docs/figures/power-inlet-opening/preview-v8.gif) · [전후 비교](../../docs/figures/power-inlet-opening/before-after-entry-v8.gif) · [대표 시점](../../docs/figures/power-inlet-opening/contact-entry-v8.jpg)

## 단자 스파크와 바닥 방전의 움직임

초기 스파크를 7개의 짧고 각진 가지가 퍼졌다가 분리된 잔류 조각으로 사라지는 전용 클립으로 바꿨다. 바닥 방전은 양끝의 접점을 유지하며 매 시트 프레임의 경로와 가지를 바꾼다. 기존 가로 막대 대신 바닥 접점에서 짧은 방전이 퍼진다.

```powershell
$env:PIXELFX_DIR = 'D:/GitHub/circuit-warden/.local-tools/pixelfx'
node scripts/bake-effects/power-entry.mjs
$env:SDL_VIDEODRIVER = 'dummy'
$env:SDL_AUDIODRIVER = 'dummy'
$env:SDL_RENDER_DRIVER = 'software'
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_cutscene_skip_accepts_following_movement_before_update tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_cutscene_hands_off_naturally_and_restart_only_plays_short_entry
```

시트 생성 시 단자 스파크 9프레임의 경계와 마지막 빈 프레임, 바닥 방전 17프레임의 접점·경계·마지막 빈 프레임을 검사했다. 바닥까지 연결되는 두 펄스는 합계 100ms이고 메타데이터는 그대로다. Skip·Escape, 같은 입력 묶음의 후속 이동, 자연 인계 및 R 검사 2개가 통과했다(0.843초).

PowerShell에서 `D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -`에 Python을 전달했다. `scripts/preview-power-opening.py`를 `importlib`으로 로드하고 `CAPTURE_FPS = 60`을 적용한 뒤 `--width 1280` 또는 `--width 1024`와 각 `--output-dir`을 전달해 `main()`을 실행했다. SDL dummy/software에서 각 크기 360프레임이 저장됐고 두 실행 모두 종료 코드 0이다.

두 폭에서 1.600초 오른쪽 단자의 비대칭 방사형 스파크, 2.883·2.900·2.917초 및 2.983초에 서로 다른 주선의 꺾임과 옆가지, 고정된 단자·바닥 접점, 3.200초의 착지를 관찰했다. 640×360 전체 GIF는 6초다. 사용자 요청에 따라 보이는 게임 창을 실행하지 않았다. 전체 회귀는 범위 밖이며 최종 미술 평가는 사용자 확인 대기다. [전체 GIF](../../docs/figures/power-inlet-opening/preview-v6.gif) · [효과 전후 비교](../../docs/figures/power-inlet-opening/before-after-entry-v6.gif) · [대표 시점](../../docs/figures/power-inlet-opening/contact-entry-v6.jpg)

## 오프닝 효과 가시성 보정

초기 단자 스파크의 크기와 표시 시간, 전체 화면 플래시, 바닥 방전의 주선을 보정했다. 컷 순서, 카메라, 입력 및 5초 조작 인계는 이전 구현의 값을 사용한다.

```powershell
$env:PIXELFX_DIR = 'D:/GitHub/circuit-warden/.local-tools/pixelfx'
node scripts/bake-effects/power-entry.mjs
$env:SDL_VIDEODRIVER = 'dummy'
$env:SDL_AUDIODRIVER = 'dummy'
$env:SDL_RENDER_DRIVER = 'software'
& D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_cutscene_skip_accepts_following_movement_before_update tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_cutscene_hands_off_naturally_and_restart_only_plays_short_entry
```

시트 생성에 포함된 접점 연결·경계·빈 마지막 프레임 검사를 통과했다. 연결 두 펄스는 합계 100ms다. 시트 메타데이터의 17프레임·340ms와 접점 80ms를 유지했다. Skip·Escape, 같은 입력 묶음의 후속 이동, 자동 인계 및 R의 관련 검사 2개가 통과했다(0.816초).

PowerShell에서 `D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -`에 캡처용 Python을 전달했다. `scripts/preview-power-opening.py`를 `importlib`으로 로드하고 `CAPTURE_FPS = 60`을 적용한 뒤 `--width 1280` 또는 `--width 1024`와 각 `--output-dir`을 전달해 `main()`을 실행했다. SDL dummy/software에서 두 출력 모두 360프레임을 저장하고 종료 코드 0을 반환했다.

원본과 GIF에서 1.600초·2.000초의 단자 스파크, 2.883초·2.917초의 첫 바닥 방전, 2.950초의 펄스 사이 간격, 2.983초의 두 번째 방전, 3.200초의 착지를 확인했다. 양쪽 출력의 단자와 바닥 접점이 보인다. 사용자가 GIF 확인을 요청해 보이는 게임 창은 실행하지 않았다. 전체 회귀는 범위 밖이다. 최종 미술 평가는 사용자가 확인할 사항이다. [전체 GIF](../../docs/figures/power-inlet-opening/preview-v5.gif) · [효과 전후 비교](../../docs/figures/power-inlet-opening/before-after-entry-v5.gif) · [대표 시점](../../docs/figures/power-inlet-opening/contact-entry-v5.jpg)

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

게임 설계, 아트 기준, 기술 구조, 진행 상태를 구현과 대조했다. 인렛은 기존 `power_entry`에 맞췄고 시작 바닥과 방 연결 데이터에는 변경이 없다. [원화 근거](../../assets/levels/power-supply/board-opening-art.json)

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

## 원본 개발 브랜치 동기화 (2026-11-29)

- 사용자 요청으로 PR #13의 `6704af8`과 원본의 레벨·카메라 보정 `c4873fe`를 이력 보존 merge로 통합했다. `origin/main`의 미반영 커밋은 없었다.
- `docs/progress.md`, `game/power_supply_map.py`, `tests/integration/test_power_supply_flow.py`는 양쪽 변경을 자동 병합했으며 충돌이 없었다.
- 원본의 미커밋 공격 FX·문서·지침·제작 스크립트는 별도 stash로 보존하여 병합 커밋에서 제외했다.
- SDL dummy/audio dummy/software 환경에서 `.\.venv\Scripts\python.exe -B -m unittest tests.integration.test_power_supply_flow tests.unit.test_room_camera tests.integration.test_dash_animation`: 19개 통과(5.966초). `git diff --cached --check` 통과.
- 이번 동기화에서 실제 창·새 GIF 시각 검사는 실행하지 않았다. 기존 PR 시각 검증과 이번 자동 검사를 구분한다.
