# Verification: 전투 접촉과 상태 전이 수정

검증일: 2026-11-30. 현재 코드의 전투 관련 검사이며 전체 저장소 회귀는 아니다.

## 재현과 수정

- **FR-001~002:** 적을 회복 상태로 두고 상단4단위 위에서 속도-170으로 낙하시킨 뒤 매10ms 적 중심을 향해 A/D를 선택했다. 수정 전6초 동안26회 상승 반동·미착지, 수정 후 좌우 모두 상승 반동1회·체력5·착지다. 기존 입력 없는 상단 이탈과 벽 옆 열린 방향 선택도 유지한다. 피격 중 상단 재접촉에서 y·수직 속도·hurt_remaining 보존을 별도 확인했다.
- **FR-004:** 활성 검 앞60단위의 생존 적이 돌진할 때10ms 단일 갱신은 워든4/적2,1ms×10은 워든5/적2였다. 수정 후 양쪽 모두5/2다. 활성 끝10ms에서58.7·120.1 위치의 두 적을 벨 때 먼저 처치한 적의 옛 경로가 다음 적중을 막던 문제도 수정했다. 두 시간 분할·적 배열 양쪽 순서에서 워든5/첫 적0/둘째 적2다. 먼저 피격된 경우의 검 취소와 동시 치명타 우선은 기존 검사를 통과했다.
- **FR-005:** 전하 이동 직후50ms 외부 갱신을 내부10ms로 나누면서 첫 전류가4번 프레임으로 넘어가고 표시 위치가 도착점에서 벗어났다. 외부 프레임 경계를 전달해 첫 출력0번 프레임·도착점과100ms 예약 전환을 보존했다.

## 자동 검사

이 워크트리에는 .venv가 없어 동일 프로젝트 원 저장소의 게임 환경을 사용했다. 의존성·전역 환경은 변경하지 않았다.

```powershell
D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest tests.unit.test_basic_enemy tests.unit.test_character tests.unit.test_enemy_ai tests.unit.test_field_enemy_behaviors tests.unit.test_combat_feedback tests.integration.test_basic_enemy tests.integration.test_power_supply_enemies tests.integration.test_power_supply_boss tests.integration.test_combat_impact tests.integration.test_mouse_combat -q
D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest tests.integration.test_downstrike tests.unit.test_charge_teleport tests.unit.test_teleport_link tests.integration.test_charge_scene tests.integration.test_region_encounters tests.integration.test_level_pits -q
```

각137개·53개, 합계190개 통과. 일반5종·보스의 공격/탄환·반동, 검/아래 베기, 피격·보호·대시·입력, 전하 수명/예약, 방 이동 체력·낙하·사망·재시작을 검사했다. 전투 코드 독립 검토에서도 이 경로를 대조했다.

초기 실행은135개에서28실패,49개에서4실패였다. 실제 제품 결함은 위에 기록했다. 나머지는 좌표 없는 마우스 입력, 이전 몸통 접촉 중심거리66 가정, 피격 시간 정지를 제외한 애니메이션 시간, 현재 시야/귀환 기하와 맞지 않는 배치, 전하 검사에서 배경 안개 업로드까지 금지한 mock이었다. 입력 검사는 J 또는 실제 아래 조준 좌표를 전달하고 접촉 배치는 현 콜라이더에서 계산했다. 애니메이션 경계 검사는 피해 보호로 정지를 배제하거나 실제 정지 종료를 기다린다. 전하 무업로드 검사는 배경만 제외하며 실제 전하 그리기·자원 검사를 유지한다. 배경 소프트웨어 안개 검사도 별도로 통과했다. 명세를 실패한 동작에 맞춰 완화하지 않았다.

최종 타입 경계 보완 후 전하 연쇄 수명 검사1개를 다시 통과했다. 구버전 효과를 주입하는 성능 비교는 실행하지 않았으며 현재 TeleportLink만 새 프레임 경계 API를 사용하도록 제한했다.

## 실제 SDL 창·입력과 화면

```powershell
D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m tests.smoke.combat_contact_smoke --output-dir art/review/combat-contact
```

통과. 실제 SDL 큐의 A/D 입력으로 적을 반복 추적했고 양방향 모두 반동1회·체력5·바닥-180 착지를 확인했다. 이어 좌우 검 적중·처치·사체·피격 정지/반동·아래 베기를 검사했다. 저장된 반동·착지·아래 베기 화면을 직접 열어 실제 자세·접지·검 표시를 확인했다. 화면과 summary.json은 로컬 제작 공간에 보존하고 Git에 추가하지 않는다.

전하 실제 SDL 자동 입력 검사도 통과했다. 최초 실행의 임시 출력이 후속 접근 불가하여 화면 근거 보존을 위해 재실행했다. 처음 지정한 art 출력은 스크립트의 프로젝트 밖 출력 조건에 거절되어 검사는 시작되지 않았다. 아래 임시 폴더로 성공한 뒤 같은 셸에서 산출물을 art/review/combat-contact/charge로 복사했다.

```powershell
$chargeOutput = Join-Path $env:TEMP 'circuit-warden-combat-contact'
New-Item -ItemType Directory -Force -Path $chargeOutput | Out-Null
D:/GitHub/circuit-warden/.venv/Scripts/python.exe -X utf8 -B tests/smoke/charge_smoke.py --output-dir $chargeOutput
```

 순간이동9회·예약3회와 공중 적중·회피·기술 전하 생성/소모·재생성·창 크기/전체화면 전환·자원 정리를 확인했다. 이는 사용자 직접 조작감 평가가 아니다.

## 문서 대응과 한계

basic-enemy에 상단 재접촉 제한·피격 반동 보존·접촉 시간순 규칙을, architecture에 검 후보와 전하 외부 프레임 경계를 반영했다. progress·spec/plan/tasks를 동기화했다. 전하의 기존 표시·수명 설계는 바뀌지 않아 charge-teleport 규칙은 그대로다. README·아트 자산·게임 의존성은 변경하지 않았다.

전체 저장소 회귀, 전 구역 연속 수동 플레이, 사용자 직접 조작감·난이도 평가는 실행하지 않았다. 워든 경로는 기존10ms 내부 단계의 선형 스윕 근사를 유지한다. 유한한 자동/화면 검사로 모든 전투 버그의 부재를 보증하지 않는다.

정적 검사: 변경 Python 문법, 새 명세의 로컬 링크, 문서 요청 범위와 `git diff --check`를 확인했다.
