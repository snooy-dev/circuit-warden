# Verification: 전투 접촉과 상태 전이 수정

검증일: 2026-11-30. 현재 코드의 전투 관련 검사이며 전체 저장소 회귀는 아니다.

## 현재 접촉 규칙의 후속 검증

사용자 후속 선택으로 몸통 접촉 피해·무적 중 통과 방식으로 전환했다. 앞선 증분의 한 번 상단 튕김·무피해 밀림 규칙은 폐기됐다. 아래 최초 검증은 `6a9f87b` 당시 결과로 보존하며 현재 규칙의 완료 근거는 이 절이다.

### 재현 조건과 적용 상태

기본 대기전원부 시작(0,-180), 첫 먼지(220,-180)에서 Space+D를 누르고800ms에 Space만 놓는 조건을 대조했다. 기존 main `e042060`은740/980ms에 상단 반동2회, 앞선 수정본 `6a9f87b`은740ms에1회 반동했다. 후자는 반복만 막고 첫 강제 상승을 남겼다. 새 규칙은 상단 반동 대신 정상 피해·피격 정지·반동을 거친 뒤 약1.60초에 착지한다.

실제 대기전원부4개 스폰에 지상 간격59/80/112/152/185/220, 좌우 접근, 이동 시작0/150/350ms, Space 해제100/800ms를 조합했다. 초기 지형 비접지24개를 제외한264개를 실제 SDL 소프트웨어 장면에서10ms씩 최대4초 관찰했다. 전부 지형 착지(최대1.97초),196개는 피해1회·68개는 무피해다. 기본 먼지와 도약형의 고정 입력은 단위 검사에도 남겼다. 조사 코드는 임시 인라인 실행이며 전체264개는 자동화된 사용자 직접 플레이가 아니다.

접촉 규칙 검증 당시 원 저장소 main에는 이번 브랜치가 병합되지 않았다. 이후 사용자가 PR 게시와 main 병합을 명시적으로 승인했다. PR 준비 시 원격을 다시 fetch했고 최신 origin/main은 이미 포함되어 코드 추가 통합은 없었다. 기존 동작 검사 결과를 재사용했다.

### 표적 자동 검사

아래 최초 검증에 기록한 두 명령으로 전투 관련135개·53개 묶음을 통과했다. 이후 변경된 전 종 몸통 검사와 삭제한 몸통 밀림 호출자의 낙하 유예 검사를 각각 실행했다.

```powershell
D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest tests.integration.test_power_supply_enemies.PowerSupplyEnemyTests.test_inactive_enemy_bodies_only_stop_falls_by_inflicting_damage tests.integration.test_jump_animation.JumpAnimationTests.test_ledge_jump_is_unavailable_after_dash_damage_or_teleport -q
```

각각 통과. 전 종 몸통 검사는 일반5종·보스 × 대기/회복 × 취약/보호의24사례다. 취약 시 피해1·피격 반동, 보호 중 X·하강 속도 유지와 몸통 통과, 별도 공격 ID 미소모를 확인한다. 기존 무피해 밀림 기대를 새 승인 규칙으로 대체했고, 별도 탄환/방전 소비·먼저 맞은 검·아래 베기·보호 만료 후 지속 접촉·전하·낙하·사망을 유지했다.

### 실제 창·입력

```powershell
D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m tests.smoke.combat_contact_smoke --output-dir art/review/combat-contact-v2
```

통과. 기존의 적 중심을 쫓는 좌우 토글을 사용자 재현과 같은 점프 후 한쪽 키 유지로 바꿨다. 실제 SDL 양방향은 무피해 상승0회·체력4·약1.60~1.61초 착지다. 무적 상단 낙하는 속도를 바꾸지 않고 적 몸통을 통과한다. 좌우 검격·처치·피격·아래 베기도 통과했다. 피격·착지·무적 통과 화면을 직접 열어 관찰했다. 화면·summary는 로컬 art에 보존한다.

기본 적 smoke의 오래된 대기 조건은 실패를 확인했다. 시작 워든x0과 적 순찰 하한x110에서는 예고거리72에 도달할 수 없어 대기했다. 무한 대기 대신 유한 시간 제한과 관찰된 상태를 추가했고, 실제 접근 가능한 배치로 수정했다. 아래 명령으로 실제 창 재검사를 통과했다. 점프 회피, 취약 상태 몸통 피격과 대시 취소, 무적 중 대시 통과, 지상·공중 피격 반동, 사망·재시작, 좌우 검격과 리사이즈를 확인했다. 사망은 체력1에서 D 입력으로 적에게 접근했다. 보호 중 몸통 통과 캡처도 직접 열어 확인했다. 실패 실행의 캡처는 같은 로컬 폴더에 남아 있어 최종 성공 판단은 실행 결과와 구분한다.

```powershell
D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m tests.smoke.basic_enemy_smoke --output-dir art/review/combat-contact-v2/basic
```

### 범위와 한계

접촉 피해는 취약 시에만 기존 피격 반동을 시작하고, 무적 중에는 별도 위치 분리·속도 재설정·대시 취소를 하지 않는다. 정상 아래 베기 반동은 보존한다. 기본 적·전하·기술 구조·진행 상태와 spec/plan/tasks를 새 규칙으로 동기화했다. 전체 저장소 회귀·사용자 직접 난이도·전 구역 연속 수동 플레이는 실행하지 않았다. 단위 변환·모션·피격 시간의 다른 작품과 완전한 일치를 보증하지 않는다.

## 최초 증분 재현과 수정 (6a9f87b)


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
