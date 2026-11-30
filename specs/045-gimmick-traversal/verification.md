# Verification: PSU 이동 기믹 6종

상태: 구현·표적 검사·실제 화면 관찰 완료. 사용자 직접 플레이 평가는 별도.

## 범위와 근거

사용자 피드백에 따라 방전은 유지하고 점프 장애물로 재배치했다. C04 평지 횡풍과 S04 절연 덮개는 제거했다. C03 상하 발판 횡풍, S02 아래 베기 판스프링, S06 체류하면 기우는 기판, S04 납땜 핀, C07 정지/우회 팬을 배치했다. 전원부 접지·능력 보상·진행 셔터는 유지한다.

실물 PSU의 배플·PCB 땜면·케이스 판스프링 사진과 할로우 나이트의 주기 방전·아래 베기 반동·불안정 발판·정적 가시·움직이는 위험을 비교했다. 출처와 게임적 해석은 [현재 기준](../../docs/systems/level-gimmicks.md#참고와-해석)에 구분했다. 원작의 규칙/치수를 그대로 재현한다는 주장은 하지 않는다.

## 실제 화면 관찰과 수정

- 변경 전 C03/S02/S06/C07을 기준 커밋 5c8aa3b의 모듈로 실제 SDL 표시 창에서 촬영했다. 작업 파일을 되돌리지 않았다. sump/S04는 이전 증분 화면도 비교했다.
- sump의 기존 방전 폭은 몸통까지 포함하면 기본 점프 여유가 부족했다. 70폭으로 좁히고 오른쪽 턱 전 안전 착지를 확보했으며 공중 적을 도약선 밖으로 옮겼다.
- C03 횡풍은 바닥이 아니라 두 높이의 방열핀 사이를 가로지른다. 희미한 점 대신 유선과 먼지 띠를 사용하고 최종 유선 시작 높이를 덕트 출구에 맞췄다.
- S02 위 선반의 적을 별도 하부 경로로 이동해 반동 직후 착지와 겹치지 않게 했다. 추가로 왼쪽 콘덴서의 펄스가 아래 베기 시점에 겹쳐 이를 왼쪽으로 옮겼다. 정상 적을 남긴 설치 컷과 적을 분리한 기믹 검사 컷을 구분했다. 배우가 스프링을 가리던 관찰 위치도 물려 실장 형상을 다시 확인했다.
- S06 초기 검사에서 기판이 먼저 복귀해 아래 회수 발판의 머리 공간을 막았다. 배우가 판 아래에 있는 동안 복귀를 유예하도록 수정했다. 하부 y180에서2.5초 기다린 다음 Space+A로 왼쪽 y260에 재착지하는 표적 검사를 통과했다. 기판은 소실되지 않고 소켓에 연결된 채 기운다.
- C07 기존 배경 팬을 배기구 구성으로 바꾸고 실제 대형 팬 한 개만 배치했다. 고정 가드와 상부 발판, 하부 파손 구멍을 구분했다. 빈 공기가 아니라 같은 각도로 돌아가는 원화 날개 마스크와 겹칠 때만 피해를 준다.
- S04 핀은 납땜 뿌리와 기판 실장면에 연결되며 양끝에 점프 착지면이 있다. 덮개 원화·힌지·개방 상태는 게임에서 제거하고 로컬 제작 이력은 보존했다.

## 자동 검사

```powershell
.\.venv\Scripts\python.exe -X utf8 -B -m unittest -q `
  tests.integration.test_level_pits `
  tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_active_contact_gap_allows_basic_jumps_in_both_directions `
  tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_contacts_clear_the_air_above_both_outside_leads `
  tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_contacts_warn_then_damage_once_and_grounding_disables_arc `
  tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_residual_charge_is_clickable_once_per_recovery_and_cleared_on_exit `
  tests.integration.test_downstrike.DownstrikeTests.test_late_listed_enemy_is_hit_first_and_dash_is_restored `
  tests.integration.test_region_scene.RegionSceneTests.test_power_handoff_and_all_region_gates
.\.venv\Scripts\python.exe -X utf8 -B scripts/build-field-encounters.py --check
```

최종 16개/7.267초 통과. 변경된 피트·기믹, 접점과 기존 Charge/접지 진행, 기존 아래 베기, 지역 게이트를 검사했다. 생성기 결과는 종료0이며 72개체의 JSON·지형·도약·입구/발사 여유가 일치했다. merge 직후 수행한 전기 베기 검사3개도 통과했다. 전체 회귀는 선택하지 않았다.

`D:/GitHub/circuit-warden/.local-tools/python/Scripts/python.exe scripts/bake-gimmick-art.py`로 PNG10개와 팬 마스크1개를 재생성했고 최종11파일의 SHA256이 일치했다. 제작기와 렌더 모듈의 py_compile 성공. 기존 팬 원화를 표시/판정에 공동 사용하며 마스크는95×95 알파에서 만든다.

## 실제 SDL 입력

```powershell
.\.venv\Scripts\python.exe -B tests/smoke/psu_gimmicks_smoke.py --output docs/figures/psu-gimmicks-v2 --width 1280 --area S06 C04 sump C03 S02 S04 C07
# 앞4방 통과 뒤 S02 관찰 위치와 이동 검사를 보강하고 영향 방만 재실행
.\.venv\Scripts\python.exe -B tests/smoke/psu_gimmicks_smoke.py --output docs/figures/psu-gimmicks-v2 --width 1280 --area S02 S04 C07
.\.venv\Scripts\python.exe -B tests/smoke/psu_gimmicks_smoke.py --output docs/figures/psu-gimmicks-v2 --width 1024
```

Windows 드라이버1280×720/1024×720, 내부 버퍼640×360/512×360. 두 크기 각각 설치 관찰7건과 동작25건, 합계64항목 통과. 결과JSON14개와 연결된PNG58장을 보존했다. 처음 S02 관찰 위치가 재배치한 적과 겹쳐 x920으로 물렸고, 재실행에서 정상 적3개체를 유지한 기본 점프→하강 중 S+J→y312 착지까지 통과했다.

시작 위치·주기 설정은 fixture이며 그 이후 점프/베기/이동/전하/재시작은 표시된 Windows SDL 창의 키·마우스 이벤트로 수행했다. 정상 적 배치 관찰은 별도 캡처다. S02 성공 도약에는 정상 적을 유지했고 다른 기믹의 입력 검사에서는 적을 제거해 효과를 분리했다. 스모크 중 포커스 이탈4회를 JSON에 그대로 남겼으며 최종 동작 단언은 모두 통과했다. 초안의 입력 중단은 최종 통과로 계산하지 않았다.

| 대상 | 실제 입력 확인 |
|---|---|
| sump | 양방향 기본 점프·방전 피해·잔류전하 사용·접지 해제·재시작 |
| C03 | 같은 출발점의 무풍/횡풍 도약 차이·위 핀 착지·아래층 귀환 |
| S02 | 보통 점프 실패·정상 적 상태 아래 베기 반동과 높은 선반 착지·재시작 |
| S06 | 하중 예고·낙하·아래층 안전·복귀 유예·탈출·재도약 y450착지·실제 출구 왕복 |
| S04 | 핀 양방향 점프·도보 접촉 피해 |
| C07 | 양방향 정지 틈 통과·예고/회전 피해·고정 프레임 우회·반대편 착지·재시작 |
| C04 | 복원한160폭 갭 양방향 기본 점프 |

[실제 배치·상태 화면](../../docs/figures/psu-gimmicks-v2/index.html). 주 에이전트도 두 창 크기의 최종 설치·도약·위 핀/상판 착지·기판 하부 회수·팬 우회·복원 갭 화면을 직접 열어 관찰했다. 주변 구조와 부품의 체결, 유선 방향, 다음 발판, 적의 착지 간섭을 확인했다. 팬은980폭 프레임을 유지하고 위험이 가드의 파손면에 한정되며, 위 고정 발판은 같은 구조에 연결된다. 워든과 다음 착지면이 전경 케이블에 가려지지 않는다.

## 문서와 한계

현재 기준을 docs의 기믹·방별 배치·아트·게임 설계·기술 구조·연구·진행 상태와 검사 안내에 반영했다. 새 갤러리의 이미지/결과·문서 로컬 링크 존재 및 git diff --check를 확인했다. 이전044 명세·검사 화면은 과거 증분으로 보존하고 이전 갤러리에 현행6종 링크를 표시했다. README와 로컬 art 보관본은 변경하지 않는다.

사용자 직접 조작감·연속 난이도·재미와 미술 선호는 미확인이다. 전체39실의 연속 플레이나 전체 회귀를 이번 국소 변경의 통과 근거로 주장하지 않는다.
