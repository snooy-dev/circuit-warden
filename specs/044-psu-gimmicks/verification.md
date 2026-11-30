# Verification: PSU 레벨 기믹 교체

상태: 구현·표적 검사·실제 SDL 입력·배치 관찰 완료. 사용자 직접 평가는 별도다.

## 범위와 자료

FR-001~006의 세 배치만 확인한다. 접지/보스/귀환/보상은 보존하고 전체 회귀는 실행하지 않는다. 실제 PSU 분해 사진3장, 할로우 나이트 녹색 거리와 수정 광산 화면, 승인 PSU 아트의 실장·이동면·배경 대비를 직접 관찰했다. 외부 사진은 로컬 art에만 두며 게임 자산에 복사하지 않았다. 상세 출처·폐기 이유는 [기준](../../docs/systems/level-gimmicks.md).

## 표적 자동 검사

```powershell
.\.venv\Scripts\python.exe -X utf8 -B -m unittest -q tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_contacts_warn_then_damage_once_and_grounding_disables_arc tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_residual_charge_is_clickable_once_per_recovery_and_cleared_on_exit tests.integration.test_level_pits tests.integration.test_region_scene.RegionSceneTests.test_power_handoff_and_all_region_gates
.\.venv\Scripts\python.exe -X utf8 -B scripts/build-field-encounters.py --check
```

10개 통과. 접점 예고 무피해·방전 피해·보호·접지, 휴지 전하 실제 소비 및 소멸 직전 이동/예약/기술 전하와의 공존, 다리 양방향 공격·재진입·재시작, 횡풍 역보행·보호, 영향받은 갭 복귀와 기존 진행 연결을 검사했다. 적 배치72개는 생성 원본과 일치한다. 이 결과는 실제 사용자 플레이 평가가 아니다.

## 실제 화면 관찰 및 수정

- 교체 전 기준 a6eae8e의 원본 모듈·피트 데이터를 git show로 읽어 실제 windows SDL 표시 창에서 sump/S04/C04를 촬영했다. 사용자/작업 파일을 되돌리지 않았다.
- 초안 실제 표시 창1280×720에서 접점 피해·전하 클릭2, 풍압 양방향2, 다리 공격·왕복·재시작5 시나리오 통과. 초기 위치 설정과 상태 고정 관찰은 fixture로, 이후 키/마우스 입력은 별도로 JSON에 기록했다.
- 직접 관찰에서 덮개가 밝은 나무처럼 보여 어두운 절연 수지색·적층 가장자리로 수정했다. 덕트는 독립 상자처럼 보여 열린 판금 배플과 고정 플랜지로 수정했다. 접점의 작은 예고 불꽃을 확대했다.
- 그림과 판정 대조에서 바깥 접점 위 빈 공기에도 피해가 생기는 것을 찾아 바닥 누전선5·금속 단자29·중앙 방전40 높이의 세 범위로 보정했다. 양쪽 외곽을 바닥+16에서 스쳐도 무피해이고 중앙은 피해1인 회귀를 추가했다. `test_contacts_clear_the_air_above_both_outside_leads`와 기존 접점 검사2개 재실행 통과. 고유 자동 검사 총11개다.

## 최종 실제 SDL 검사

```powershell
.\.venv\Scripts\python.exe -B tests/smoke/psu_gimmicks_smoke.py --output docs/figures/psu-gimmicks --width 1280
.\.venv\Scripts\python.exe -B tests/smoke/psu_gimmicks_smoke.py --output docs/figures/psu-gimmicks --width 1024
```

windows 드라이버의 표시 창1280×720/1024×720에서 각9개, 총18개 통과했다. 접점 예고 무피해→방전 피해1→휴지 전하 클릭 도착과 소비, W 접지; 횡풍 좌우 대기·순풍345/역풍−135 속도·HP보존; 덮개 좌우 J공격·y172 다리 보행·SDL D/A로 S04→S05→S04 왕복·Esc 재시작을 확인했다. 초기 위치/시계 설정은 fixture다. sump 설치 관찰에는 정상 적을 남기고 기믹 입력 검사는 적을 제거해 분리했다. 후반 두 방은 원래 적이 없다. 결과JSON6개에 입력과 관찰 상태를 구분했다.

[실제 전후·상태별 화면](../../docs/figures/psu-gimmicks/index.html). 최종 원본과 두 창의 방전 예고·휴지 전하·풍압 통과·덮개 양방향 접근/낙하/착지를 직접 열어 비교했다. 덮개의 목재 같은 색과 덕트의 독립 상자 외형이 제거됐고 바닥 체결·가드 뒤쪽 원인이 읽힌다. 워든과 착지면은 전경 케이블에 가리지 않는다. 덮개 상면과 실제 발 높이가 일치한다. 전체39실의 미술 품질을 재검증한 것은 아니다.

제작 명령은 `D:/GitHub/circuit-warden/.local-tools/python/Scripts/python.exe scripts/bake-gimmick-art.py`. 자체 원본으로 만든 PNG6개의76프레임은 다시 생성한 RGBA 픽셀과 일치했다. 런타임은 추가 의존성 없이 PNG를 읽는다. C04 섬유 시트 마지막 변경 후 해당1280 화면만 다시 실행해 최종 상태를 반영했다.

## 문서와 한계

spec/plan/tasks, 시스템·아트·방별 배치·게임 설계·기술 구조·진행 상태·검사 안내를 동기화했다. 새 문서 로컬 링크 및 비교 페이지의 이미지/결과 링크 존재와 `git diff --check`를 확인했다. README·art 보관본은 변경하지 않았다. 제거된 고정 W 순간이동의 방별 문서 잔여 문장도 현재 규칙으로 맞췄다.

사용자 직접 재미·연속 난이도·미술 선호는 미확인이다. 전체 회귀와 전체39실 재탐험은 이번 세 배치의 직접 영향 범위 밖이어서 실행하지 않았다. 기믹 추가로 새로운 능력 보상이나 진행 잠금을 도입하지 않았다.
