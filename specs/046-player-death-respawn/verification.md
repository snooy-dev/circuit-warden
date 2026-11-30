# Verification: 워든 사망 연출 및 리스폰

## 표적 자동 검사

작업트리에 별도 `.venv/`가 없어 기존 프로젝트의 게임 환경을 사용했다. 다음 명령으로 새 검사 4개와 관련 기존 검사 2개를 통과했다.

```powershell
D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest tests.integration.test_player_death.PlayerDeathTests tests.integration.test_pause_menu.PauseMenuTests.test_region_restart_after_death_and_mouse_return_to_title tests.integration.test_level_pits.LevelPitTests.test_lethal_fall_then_level_reset_and_room_change_forget_approach -v
```

같은 게임 환경에서 아래 두 개별 검사도 통과했다. 피격·일회 효과 경로는 후속 메뉴 변경에서 유지했다. 표적 자동 검사는 총 8개다.

```powershell
D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest tests.integration.test_combat_impact.CombatImpactTests.test_hurt_has_priority_and_death_effects_expire -v
D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest tests.integration.test_level_pits.LevelPitTests.test_invulnerable_fall_cancels_actions_and_queued_charge_before_sweeps -v
```

| 요구사항 | 관찰 결과 |
|---|---|
| FR-001, FR-002 | 네 구역의 사망 전이가 한 번 일어난다. 새 장면의 시작 좌표·체력 5·배터리 3과 회복 초기화·권선·적 체력·보스 및 진행 상태를 확인했다. |
| FR-001, FR-003 | 지도·이동 유지 키·기술 전하·예약을 정리하며, 사망 장면과 복귀 페이드 모두 Esc 메뉴 중 멈춘다. 출력 픽셀을 읽어 완전한 암전과 복귀 후 화면을 확인했다. |
| FR-003, FR-004 | 출력부 치명적 추락과 사망 중 W 무시를 확인했다. 사망 중 메뉴 Restart도 시작점에서 새 진행을 한 번 연다. 타이틀 복귀, 복귀 페이드 뒤 새 이동, 생존 추락의 안전 복귀와 예약 취소, 낙하 감지의 재시작·방 전환 초기화, 기존 피격 효과 소멸을 확인했다. |

초기 실행에서 기존 장면 검사 클래스가 함께 수집됐다. 실패한 부동소수점 정확 일치와 대시 클립 참조 검사 2개는 변경 전 `HEAD:game/scene.py`의 `CharacterScene`으로 같은 두 메서드를 실행해 같은 실패를 확인했다. 시험 대상 모듈의 중복 수집을 제거했다. 새 검사의 SDL 글꼴 초기화 오류는 검사 환경의 `TTF_Init`으로 고쳐 다시 통과했다.

## 실제 SDL 창 검사

```powershell
D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m tests.smoke.player_death_smoke --output-dir art/verification/player-death
D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m tests.smoke.player_death_smoke --menu-restart --output-dir art/verification/player-death/menu-restart
```

1280×720·1024×720에서 대기전원부·주 변환부·출력부의 치명적 몸통 접촉과 냉각부 치명적 추락을 확인했다. 네 구역과 두 화면 크기의 8사례에서 정지·재개, 완전한 암전, 시작 좌표·재고·적 초기화, 새 키 이동과 이전 장면 이미지 해제를 통과했다. 1024×720 출력부는 사망 중 Esc → 아래 방향키 → Enter로 Restart를 선택해 같은 리스폰 경로를 추가로 확인했다.

주 변환부 실제 화면에서 [섬광](../../docs/figures/player-death/flash.png)·[방전과 소멸](../../docs/figures/player-death/discharge.png)·[시작점 복귀](../../docs/figures/player-death/respawn.png)를 관찰했다. 냉각부 낙하 시에는 마지막 발 위치가 화면 아래여서 몸체의 섬광·소멸이 잘릴 수 있다. 이 경우에도 재기동 안내·암전·리스폰은 보였다. 준비 과정에서 전원부의 시험 적을 워든 위치로 옮긴 뒤 방 식별자도 맞춰 실제 접촉 판정이 발생하도록 했다.

## 문서 및 미확인 사항

게임 설계에 사용자 결정, 기본 적 전투·조작·전하·방별 경로에 상세 규칙, 기술 구조와 아트 기준에 구현과 연출을 반영했다. 테스트 안내에 표적 실행법을 연결하고 진행과 [작업](tasks.md)에 검사 상태를 반영했다. `git diff --check`와 새로 추가하거나 수정한 Markdown의 로컬 링크 32개 경로 검사를 통과했다. 사용자 직접 난이도·연출 선호는 미확인이다. 전체 회귀는 이번 검사 범위에서 선택하지 않았다.

## PR 준비 시 main 통합

최신 origin/main의 a033451(하단 상시 구역 안내 제거)을 merge했다. progress 충돌은 두 기능 기록을 모두 보존했다. 기존 게임 Python으로 -B -m unittest tests.integration.test_player_death.PlayerDeathTests.test_blackout_covers_world_and_hud_then_new_scene_fades_in -v 1개와 -B -m tests.smoke.player_death_smoke --menu-restart --output-dir art/verification/player-death/main-sync 실제 SDL 1사례를 통과했다. 나머지 사망 규칙은 변경되지 않아 앞선 결과를 재사용한다.
