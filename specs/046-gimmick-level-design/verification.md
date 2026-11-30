# Verification: 전체 경로와 기믹 재설계

현재 배치는 [수정 후 실제 화면](../../docs/figures/psu-discharge-placement/index.html)에 있다. 서쪽 선반·폭 90 방전을 검사한 이전 증분은 중앙 발판에 착지해야 하는 사용자 의도를 충족하지 못했다. 아래 첫 조사부터 고장 팬 폐기·전하 통합까지는 당시 구현의 기록이다. S06 기판 낙하와 회수도 이후 폐기했다.

## 초기 전체 레벨 검토

b50df8e 기준39실206시점을 실제 Windows SDL로 촬영했다. 주 에이전트가39실 대표 overview4장과 전체206시점의 contact sheet18장을 직접 열어 지형·출구·적·보상·낙하/상승·휴식 구성을 검토했다. 모든 원본을 각각 전체 해상도로 열어본 것은 아니다. 각 방의 보존/변경 이유는 [분석](analysis.md)에 있다. 초기 변경5실·횡풍 폐기1실·보존33실로 선별했고, 이후 C07 팬도 사용자 지시로 폐기했다. 따라서 최종은 기믹 경로 수정4실·폐기2실·보존33실이다. 초기 선택에서, 변경된 방은 입구 접근부터 성공/실패·귀환까지 실제 입력으로 검사한다.

촬영 fixture는 위치만 지정하고 정상 적·초기 잠금을 유지한다. 큰 방은 여러x/y 시점으로 분포했다. 서비스 전환선 밖에 놓인8개 정지 fixture에서 몸이 화면 밖에 보이는 현상은 실제 보행의 카메라 결함으로 판정하지 않았다. 전체 원본은 로컬 art/gimmicks/v3-before에 보존하며 대표 비교는 최종 갤러리에 둔다.

전체 촬영 명령: `.\.venv\Scripts\python.exe -X utf8 -B art/gimmicks/v3-before/capture.py`. 기존 scripts/survey-levels.py를 재사용한 로컬 캡처이며 게임 카메라와 정상 적을 그대로 사용했다.

## 통합과 표적 검사

origin/main을 merge해 HUD·R3재고를 반영했다. progress 충돌은 양쪽 내용을 보존하고 HUD 효과·3재고 소모/회복·지역 왕복·잔류전하4개 표적 검사를 통과했다.

```powershell
.\.venv\Scripts\python.exe -X utf8 -B -m unittest -q `
  tests.integration.test_level_pits `
  tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_active_contact_gap_allows_basic_jumps_in_both_directions `
  tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_contacts_clear_the_air_above_both_outside_leads `
  tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_contacts_warn_then_damage_once_and_grounding_disables_arc `
  tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_residual_charge_is_clickable_once_per_recovery_and_cleared_on_exit `
  tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_room_outlines_doors_and_charge_clearance `
  tests.integration.test_region_scene.RegionSceneTests.test_power_handoff_and_all_region_gates
.\.venv\Scripts\python.exe -X utf8 -B scripts/build-field-encounters.py --check
```

최종 지형에서16개/6.563초 통과. 중간 턱의 일반 점프 실패와 아래 베기 상단 착지, 기판 실패 후 제자리 점프 실패/회수, 핀 양방향, 팬의 점프 높이 분출·일반 피격 보호 무시/순간이동 보호·사망/재시작, 기존 진행/전하를 검사했다. 적73개(일반72+보스1) 생성 원본과 JSON·지형·운동/출구 여유 검사가 통과했다. 전체 엔진 회귀는 선택하지 않았다.

아트 제작기의 PNG10개 재생성 SHA-256 일치, 수정 Python3개 컴파일과 공백 검사 통과. 앞쪽 추락 렌더를 좌우×두 폭4조건으로 합성 검사해 물리 위치 고정·중복 포획 차단·입력 정리·전경 순서·시트 전체의 화면 이탈을 확인했다. 이 합성 검사는 아래 실제 SDL 확인과 구별한다.

## 실제 화면에서 발견해 수정한 문제

- sump의 단축 선반이 귀환 점프의 머리 공간을 막았다. 서쪽 턱 위로 옮겨96높이 공간을 확보했고 두 실장대 사이 위험 위는 개방했다.
- S02 기존 중간 턱에서 상부까지 높이130/간격75라 일반 점프로 대체됐다. 중간 턱을 낮추고 상부360 연결과 상부 전하로 재배치했다. 아래 교전을 우회하고 걸쇠 개방 후 지름길이 되는 목적을 부여했다.
- S06 즉시 재시도 받침을 제거했다. 최종 왼쪽 회수에는 약507후퇴, 계단 포함 총1015 이동/4회 점프가 들었고, 오른쪽 계단도 별도로 오를 수 있었다. 기판 원화를 주변 판금/흑연 단면과 연결했다.
- S04는 혼자 있는 핀 대신 첫 갭 뒤 교전턱과 낮은 핀 홈을 만들었다. 금속 먼지는 홈 위 착지점을 직접 점유하지 않으며 교전 후퇴·넘기 선택을 만든다.
- C07은 기본 점프/상부 선반 우회로 위험이 사라지는 구성을 없앴다. 적과 팬 사이 안전 공간을 계산하고 방을200 넓혀 출구 여유를 확보했다. 앞쪽 낙하가 끝에서 갑자기 사라지지 않도록 확대된 시트 전체 높이를 이용해 화면 밖 종점을 정했다.

## 초기 재설계 실제 입력 결과 (208b5b2, 팬 폐기 전)

```powershell
# 실제 실행은 각 area를 개별 프로세스로 순차 실행했다.
.\.venv\Scripts\python.exe -X utf8 -B tests/smoke/psu_gimmicks_smoke.py --output docs/figures/psu-gimmicks-v3 --width 1280 --area sump C03 S02 S06 S04 C07 C04
.\.venv\Scripts\python.exe -X utf8 -B tests/smoke/psu_gimmicks_smoke.py --output docs/figures/psu-gimmicks-v3 --width 1024 --area sump C03 S02 S06 S04 C07 C04
```

Windows 표시 창14실행의 최종 JSON 모두 passed=true. 두 크기에서 각각 입력22·설치 관찰7, 합계 실제 입력44·관찰14건이며 해당 PNG62장이 존재한다. 출력1280×720/1024×720과 내부640×360/512×360을 각각 확인했다. [실제 화면·전후 비교](../../docs/figures/psu-gimmicks-v3/index.html).

| 경로 | 실제 입력·검사 조건 |
|---|---|
| sump | braid→sump→earth→braid 연속 접근/귀환, 양방향 방전 도약, 피해 경계·휴지 전하, 접지 복구. 동작 분리는 적을 제거한 조건이며 설치 화면에는 정상 적을 유지. |
| S02 | 정상 S01 접근·적 대응 후 판스프링 아래 베기로360 상단 착지. 주변 네 출발면의 기본 점프 실패는 위치 fixture. S03 하부 출구 왕복과 환경 전하를 사용한 상부 능력 우회를 별도 확인. |
| S06 | 오래 머문 뒤90층 낙하·왼쪽 회수, 짧게 딛기 성공, 오른쪽210→344→450 회수, S02 왕복. 왼쪽1280 후퇴506.7/이동1014.6/4점프,1024 후퇴507.7/이동1015.2/4점프. 설치 시 정상 적, 기판 경로 분리는 적 제거. |
| S04 | 정상 적을 유지해 첫 갭 접근·조우·후퇴. 핀 홈 양방향 점프와 낙하 피해/탈출은 기믹 분리 조건. |
| C07 | 양쪽 접근과 정상 오른쪽 적 조우/후퇴, 차폐 대기·정지 틈 통과, 전하 이동 보호, 앞쪽 추락사·입력 차단·일시정지/재개·재시작. 사망 주기는 위상 fixture로 분리. |
| C03/C04 | 횡풍 없는 방열핀 계단의 상부 출구 경로와 C04 기존160폭 갭 왕복. |

초기1280 S02/sump 재실행에서 OS 포커스 이동이 유지 키를 비워 중단된 실행이 있었다. 게임의 포커스 해제 처리는 유지하고 검사기의 대기 루프가 유지 키를 새 SDL 이벤트로 재전달하도록 보완해 해당 두 실행을 다시 통과했다. 최종1280 sump는19.681초,1024 S06은22.245초에 포커스 이벤트가 있었고 이후 입력/착지/왕복 assertion을 통과했다. 다른 최종12실행은 포커스 상실이 없었다. 원래의 포커스 해제 규칙을 약화시킨 것은 아니다.

화면 관찰은 설치뿐 아니라 반동 착지·기판 이탈/하부/복귀·핀 교전·팬 예고/전경/이탈·단축 선반을 포함한다. 두 폭의 실제 그림에서 부품 연결, 안전면·적·위험의 구분과 카메라를 대조했다. 전체39실 overview는 검토 당시 baseline이며, 최종 변경 경로 화면과 구분한다. 팬 동영상은 실제 SDL 연속 프레임으로 별도 촬영해 입력 차단 검사용 임시 전하가 외형 예고와 혼동되지 않게 했다.

```powershell
.\.venv\Scripts\python.exe tests/smoke/psu_gimmicks_smoke.py --output art/gimmicks/v3-motion-clean --area C07 --width 1280 --fan-motion art/gimmicks/v3-fan-motion/1280-clean
./art/gimmicks/v3-before/fan-gif.ps1 -Frames art/gimmicks/v3-fan-motion/1280-clean -Output docs/figures/psu-gimmicks-v3/C07-foreground-fall.gif
```

별도 촬영도5조건 통과. C08→C07 실제 재진입으로 임시 전하를 정리한 뒤17프레임/640×360/12.5fps/1.36초 GIF를 만들었다. 표시 창의 실제 프레임이며 합성 모션이 아니다. 갤러리의 로컬 참조171개, JSON14개와 해당 캡처62개의 존재를 검사했고 누락0이었다. 갤러리 브라우저 미리보기 도구는 초기화 경로 오류로 열리지 않아 HTML 브라우저 조작은 미확인이다. 게임 화면 관찰과 입력 검사는 실제 SDL에서 완료했다. `git diff --check` 통과.

## 이전 증분의 고장 팬 폐기와 전하 통합

사용자는 고장 팬이 어울리지 않는다며 폐기를 지시했다. 이전 팬 검증·GIF는 당시 구현의 기록이며 현행 채택/실행 근거가 아니다. 기믹 수를 채우는 대체물을 추가하지 않았다. 제거 후 C07의 일반 교전과 출구 연결을 양폭으로 재확인했다.

최종 fetch에서 origin/main 3c850b4의 공중 전하3개 누적·독립 만료·우클릭 대상 표시를 발견해 통합했다. 진행 문서 충돌은 양쪽 내용을 보존했고 나머지 코드는 자동 병합됐다. 직접 영향 표적5개를 통과했으며 이 중 팬 관련 검사는 이후 폐기로 과거 근거가 된다.

고장 팬의 시계·송풍 판정·전용 가드/분출/감지등3개 PNG·제작 함수·워든 전경 추락 상태/API/렌더·카메라/HUD 분기와 전용 검사를 제거했다. 기본 배경의 팬, 적, 전하 이동용 정면 자세, 로컬 제작 원본은 보존했다. 남은 기믹 PNG7개 재생성 SHA-256 일치, 수정 Python 컴파일 통과. 게임/제작 코드의 팬 전용 API·자산 참조는0건이다. 검사에 남은 이름은 해당 속성의 부재를 확인하는 단언뿐이다.

```powershell
.\.venv\Scripts\python.exe -X utf8 -B -m unittest -v tests.integration.test_level_pits.LevelPitTests.test_c07_clear_floor_allows_waiting_and_walking_to_both_exits tests.integration.test_region_scene.RegionSceneTests.test_power_handoff_and_all_region_gates tests.integration.test_charge_scene.ChargeSceneTests.test_three_casts_accumulate_nine_and_recover_one_by_one tests.integration.test_charge_scene.ChargeSceneTests.test_right_click_nearest_ignores_cursor_and_filters_invalid_targets tests.integration.test_charge_scene.ChargeSceneTests.test_death_discards_skill_charges_and_blocks_casting
.\.venv\Scripts\python.exe tests/smoke/psu_gimmicks_smoke.py --output docs/figures/psu-gimmicks-v3/fan-removed --area C07 --width 1280
.\.venv\Scripts\python.exe tests/smoke/psu_gimmicks_smoke.py --output docs/figures/psu-gimmicks-v3/fan-removed --area C07 --width 1024
.\.venv\Scripts\python.exe tests/smoke/psu_gimmicks_smoke.py --output docs/figures/psu-gimmicks-v3/merge-charge --area sump --width 1280
```

제거 후 표적5개/2.457초 통과. C07 지형 분리 검사는 적 없이 중앙5초 대기→걸어서 양쪽 출구, 실제 SDL은 정상 적을 유지해 C06 걸쇠→C07 접근·무피해 후퇴·검격 처치→C08→C07→C06을 확인했다. 두 폭 각각 동작2·설치1, PNG3장, 포커스 상실0. 열린 걸쇠와 처치 상태가 왕복 후 유지됐다. 주 에이전트도 두 폭의 교전/귀환 이미지를 직접 열어 팬 전용 외형이 사라지고 일반 방열핀 배경·바닥·적이 드러난 화면을 확인했다.

최신 전하를 합친 sump는 동작5·설치1, PNG5장 통과. 포커스 상실3.429/17.333초에 유지 키를 재전달했으며 모든 소비·귀환 단언을 통과했다. 잔류 전하의 새 흰 코너 표식을 직접 관찰했다. 변경 없는 다른 경로는 앞선 결과를 재사용했다. 현재 갤러리는 팬 제거 후 C07 양폭과 최신 sump1280을 선택해 동작40·설치14건을 제시한다. 이전 팬 동작/영상은 현행 갤러리에서 제외했다. 전체 지형/능력 검사를 다시 반복하지 않았다. 최종 갤러리 로컬 참조145개·현행 JSON14개·명세 링크를 검사해 누락0, 모든 현행 실행 passed=true를 확인했다. 최종 작업/스테이징 공백 검사도 통과했다.

## 방전 홈 확장·기판 폐기·핀 추가 배치

양쪽 실장대의 상면은 −1260이고, 그 사이 x1660~1980에는 −1400부터 −1360까지 활성 방전이 있다. 가운데 x1798~1842의 윗면은 −1220이다. 양끝 단자 폭은 약 20으로 유지하고 그 사이 방전 시트를 실제 길이에 맞췄다. S06에서는 머무르는 시간에 따라 충돌이 사라지던 기판과 전용 자산 3개를 걷고 같은 높이 350에 고정 판금 발판을 넣었다. 기존 S04 핀과 같은 네 리드의 피해 판정을 S07, S08에도 적용했다.

제작기 `scripts/bake-gimmick-art.py`를 임시 폴더에 다시 실행해 남은 4개 PNG(`terminals`, `discharge`, `spring`, `solder-pins`) 모두 게임 자산과 바이트가 일치함을 확인했다. `$env:SDL_VIDEODRIVER='dummy'; .\.venv\Scripts\python.exe -m unittest tests.integration.test_level_pits.LevelPitTests.test_s06_sheet_metal_platform_supports_player_after_prolonged_standing` 1개 통과. 시작점을 발판 위에 지정한 뒤 게임 시간 4초간 위치·체력·접지면을 유지했다.

아래 표적 검사 9개가 3.443초에 통과했다. 양안 횡단·탈출·방전 위상과 잔류 전하, 출현 위치, 세 방의 핀에 걸쳐 확인했다. S07에는 정상 적을 유지했고 S08의 피해 원인 검사에서는 적을 제거했다. 적 생성 원본 검사에서 73개 배치가 일치했다.

```powershell
.\.venv\Scripts\python.exe -X utf8 -B -m unittest -v `
  tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_wide_contact_bed_has_a_short_landing_between_both_banks `
  tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_contact_bed_catches_a_missed_landing_and_allows_return_to_either_bank `
  tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_contacts_warn_then_damage_once_and_grounding_disables_arc `
  tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_contacts_clear_the_air_above_both_outside_leads `
  tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_residual_charge_is_clickable_once_per_recovery_and_cleared_on_exit `
  tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_spawns_clear_terrain_and_controls_and_reset `
  tests.integration.test_level_pits.LevelPitTests.test_pins_can_be_jumped_in_both_directions_but_walking_hurts `
  tests.integration.test_level_pits.LevelPitTests.test_distribution_pins_limit_retreat_and_can_be_jumped_from_the_right `
  tests.integration.test_level_pits.LevelPitTests.test_harness_upper_jump_clears_the_pins_and_a_missed_jump_has_a_low_exit
.\.venv\Scripts\python.exe -X utf8 -B scripts/build-field-encounters.py --check
```

Windows 실제 창에서 sump는 1280×720·1024×720 각각 동작 6건과 설치 관찰 1건, PNG 6장을 기록했다. 설치에는 정상 적을 유지했다. braid/earth에서 접근해 양방향 중앙 착지와 횡단을 확인했고, 실패 검사는 중앙 발판에서 시작해 걸어 떨어지는 입력을 따로 넣었다. 1280에서 중앙 착지 x1816.86/−1220(HP5), 낙하 x1918.98/약 −1300(HP5), 홈 바닥 −1400(HP4), 오른쪽 탈출 x2008.99/−1260, 잔류 전하 사용 x2040/−1260을 기록했다. 접지 복구와 재시작도 검사했다. 두 폭의 설치·중앙 착지·피격 그림에서 양 단자와 연결된 방전, 그 위의 좁은 안전면과 워든의 발을 확인했다.

실제 SDL 명령은 다음과 같다. 폭 1280의 내부 버퍼는 640×360, 폭 1024는 512×360이었다. 두 폭에서 최종 8회 모두 통과했다. 실제 동작 24건, 설치 관찰 8건, PNG 36장이다.

```powershell
foreach ($width in 1280, 1024) {
  .\.venv\Scripts\python.exe tests/smoke/psu_gimmicks_smoke.py --output docs/figures/psu-discharge-placement --area sump --width $width
  foreach ($area in 'S06', 'S07', 'S08') {
    .\.venv\Scripts\python.exe tests/smoke/psu_gimmicks_smoke.py --output docs/figures/psu-gimmick-feedback --area $area --width $width
  }
}
```

| 방 | 실제 입력과 관찰 조건 |
|---|---|
| S06 | S02에서 진입해 고정 판금에 1.1초 계속 선 뒤 450층 착지, S06→S02→S06 왕복과 걸쇠 유지. 설치 화면은 정상 적, 이동 구간은 적을 제거했다. |
| S07 | S05에서 걸쇠를 열고 S06 출구 앞에서 시작해 S07로 걸었다. 정상 적 앞에서 핀 열을 넘고 무피해 착지했다. 적을 분리한 뒤 후퇴 보행으로 핀에 1피해, 보호 종료 뒤 왼쪽 기본 점프로 탈출했다. |
| S08 | S07에서 걸어서 진입한 뒤 정상 적 배치를 관찰했다. 적을 분리해 265→395 상부 무피해 착지, 상단에서 아래 핀으로 낙하해 1피해, 낮은 안전 바닥에서 199층까지 탈출을 확인했다. |

S06 폭 1280의 첫 시도는 OS 포커스 이탈 때 점프 입력이 끊겨 재실행했다. 최종 JSON에는 포커스 이탈 시각도 남겼다. S04 지형·핀 형상과 기존 S02·C03·C07 경로는 앞선 실제 화면 결과를 재사용했다. S04에는 이번 표적 자동 검사도 실행했다. 39실 전체 재촬영·전체 회귀는 이번 배치 수정의 검사 범위에서 제외했다.

## 한계

39실 화면/연결 조사는 전체39실을 처음부터 끝까지 연속 플레이한 기록이 아니다. 변경 경로의 실제 입력, 위치/위상 fixture, 정상 적 유지 및 기믹 분리 검사를 구분해 기록한다. 사용자 직접 조작감·연속 난이도·재미/미술 선호는 미확인이다. README와 로컬 art 원본을 삭제/수정하지 않는다.

## PR 준비 최신 main 통합

173dceb의 사망·리스폰 및 하단 안내 제거를 통합했다. progress 충돌은 양쪽 내용을 보존했다. `.\.venv\Scripts\python.exe -X utf8 -B -m unittest -q tests.integration.test_player_death tests.integration.test_level_pits tests.integration.test_power_supply_flow`에서 직접 영향30개가15.804초에 통과했다. 이전 실제 배치 화면에는 제거 전 하단 안내가 포함되며 지형/기믹 결과는 유효하다.

PR 생성 직후 main에 반영된 a9f9bf1의 보스전 바로가기·Shift 전달도 통합했다. 진행 문서의 양쪽 항목을 보존했다. `.\.venv\Scripts\python.exe -X utf8 -B -m unittest -q tests.integration.test_boss_test_hotkey tests.unit.test_windows_accessibility` 직접 영향5개가3.967초에 통과했다.
