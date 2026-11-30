# Verification: 보스전 테스트와 Shift 입력

검증일: 2026-11-30. 워크트리에 .venv가 없어 기존 게임 환경 `D:/GitHub/circuit-warden/.venv/Scripts/python.exe`를 사용했다. 아래 `$gamePython`은 이 절대 경로를 뜻한다.

## FR-001·FR-002·FR-004: 보스전

- `& $gamePython -m unittest tests.integration.test_boss_test_hotkey -v`: 통과. 네 구역에서 반복 KEYDOWN 무시·단일 전환 예약, 사망/정지/오프닝 탈출, 새 보스·체력·접지·권선 준비, 지형/몸통 비겹침, 보스전 재시작·화면 렌더를 확인했다.
- `& $gamePython -m unittest tests.integration.test_pause_menu.PauseMenuTests.test_opening_pauses_resumes_and_can_be_restarted tests.integration.test_pause_menu.PauseMenuTests.test_region_restart_after_death_and_mouse_return_to_title -v`: 기존 재시작2검사 통과.
- `& $gamePython -m tests.smoke.boss_test_hotkey_smoke`: 실제 Windows SDL 창에서 오프닝 F8·보스전 렌더·F8 재진입을 통과했다. 엔진 훅 통합 후에도 통과. 로컬 화면 `art/boss-test-hotkey.png`를 직접 관찰해 워든·보스·바닥·카메라·HUD를 확인했다. art는 Git에 추가하지 않는다.
- 초기 표적 검사에서 TTF 미초기화로 렌더가 실패했다. 검사 fixture에 TTF 초기화/해제를 추가한 뒤 동일 검사를 통과했다.

## FR-003·FR-004: Windows 입력

- `& $gamePython -m unittest tests.unit.test_windows_accessibility tests.unit.test_engine tests.integration.test_scene_integration`:40검사 통과. 좌우 Shift·반복 억제·SDL 이벤트·비전경/다른 키 통과·활성 고정 키 보존·종료 해제와 엔진 수명을 확인했다.
- 실제 Win32 훅 설치 후 PowerShell 인라인 probe에서 SendInput Shift6회(눌림/떼기12개)·훅 소비12회·SDL 전달12개를 확인했다. 설정 조회 분기만 검사 중 활성으로 대체했고 시스템에는 쓰지 않았다.
- 같은 절차와 실행 전후 고정 키 flags 비교를 `tests/smoke/windows_shift_smoke.py`에 보존했다. `& $gamePython -m tests.smoke.windows_shift_smoke` 재현 실행은 창 전경 획득 전제조건에서 중단되어 **통과하지 않았다**. 다른 앱으로 Shift를 보내지 않도록 입력 전 멈췄다. 앞선 인라인 실행 성공과 보존 스크립트의 포커스 차단을 구분한다.
- 첫 네이티브 입력 probe는 제한 실행 환경에서 입력 콜백을 받지 못했다. 샌드박스 밖 실제 SDL 창을 전경으로 둔 probe에서 위 전달 결과를 확인했다.
- 소스의 SystemParametersInfoW 호출은 `SPI_GETSTICKYKEYS`뿐이다. 설정 앱·레지스트리·SPI_SET 호출은 없다. 공식 입력 훅 계약은 [LowLevelKeyboardProc](https://learn.microsoft.com/en-us/windows/win32/winmsg/lowlevelkeyboardproc)를 참조했다.

## 한계·문서 대응

호스트 고정 키 flags는0x1f2로 Shift 바로가기가 원래 비활성이다. 사용자 금지 조건을 지키기 위해 활성화하지 않았다. 따라서 **바로가기가 활성인 실제 Windows에서 팝업이 뜨지 않는지는 직접 미확인**이며 네이티브 훅·SDL 전달 검사와 구분한다. 훅 설치 실패는 경고한다. 고정 키를 이미 쓰는 경우 가로채지 않는다. 훅 사용 중 게임 전경의 Shift는 게임 이벤트로만 전달되므로 OS의 Shift 조합 기능을 합성하지 않는다. 사용자 직접 조작감·전체 회귀는 검사 범위 밖이다.

docs/systems/basic-gameplay.md의 테스트 조작, docs/architecture.md의 장면·입력 수명, docs/progress.md의 상태를 동기화했다. README·아트·게임 전투 규칙은 변경하지 않았다. `git diff --check`로 공백을 확인했다.

## PR 통합 검증

최신 origin/main의 사망·리스폰과 하단 안내 제거를 병합했다. 보스 테스트의 자동 리스폰·메뉴 재시작은 보스 앞을 유지하고 일반 플레이는 원래 시작점 복귀를 보존한다.

- `& $gamePython -m unittest tests.integration.test_boss_test_hotkey -v`:2검사 통과. 통합 중 보스 리스폰의 등장 효과 중복 해제 오류를 발견하고 분기를 배타적으로 고친 뒤 통과했다.
- `tests.integration.test_player_death` 4검사와 위 기존 메뉴 재시작2검사는 통합 검사에서 통과했다.
- `& $gamePython -m tests.smoke.boss_test_hotkey_smoke`:통합 후 실제 SDL F8 진입·반복 이동 통과.
- Windows 관련 코드·환경은 바뀌지 않아 이전 결과와 미확인 제한을 유지한다.
