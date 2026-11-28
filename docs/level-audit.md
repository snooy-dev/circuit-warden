# 전원공급장치 전체 레벨 감사와 수정

2026-11-28. 주 변환부 20실, 2차측 출력부 8실, 방열·배기부 8실, 대기전원부 3구간을 대상으로 배치 데이터와 실제 게임 출력을 대조했다. 방별 모든 부품 구성·충돌면·전하·전원 장치·적은 [좌표 목록](level-audit-placements.json), 실제 연결과 공간 역할은 [39실 표](level-room-layouts.md)에 있다. 최초 71시점을 관찰한 뒤 접지 가능한 면의 카메라 위치를 더 촘촘하게 수집했다. 수정 후 1280×720의 115시점과 1024×720의 147시점을 모두 육안 검토했다.

[원본 크기 전후·전체 시점 열기](../art/levels/level-audit/review.html)는 로컬 검토 묶음이다. 아래 대표 화면과 좌표 목록은 Git에 보존한다. 정지 화면의 전수 관찰과 실제 키 입력 검증을 구분하며, 모든 가능한 이동 궤적을 관찰했다는 의미는 아니다.

## 먼지와 지형 가독성 후속 수정

첫 감사 이후 사용자가 지적한 먼지 부족·벽 비침·가까운 장식의 혼동·불명확한 부품을 다시 수정했다. 현재 대표 화면과 로컬 비교 페이지는 이 후속본이다. 아래 첫 감사 기록은 이전 변경의 근거로 남긴다.

- **먼지:** 원경 9종에 팬 테두리·핀 뿌리·콘덴서 상단·케이블 틈의 먼지를 추가했다. 중경 부품 30종에는 4종의 섬유 퇴적물을 원화의 불투명 윤곽에 맞춰 붙인다. 지형 상면도 더 넓은 퇴적과 닳아서 비어 있는 구간을 섞었다. 공중에 뜨던 최초 배치와 팬 안쪽의 수평 먼지 띠는 보정했다.
- **불투명 지형:** 케이스 거리 음영의 알파를 255로 고정하고 색만 어둡게 한다. 벽·천장·공중 발판의 반투명 재질 뒤에 불투명한 몸체를 그린다. 서비스 통로의 큰 차폐면은 어둡게, 안쪽 접힌 면은 얇게 남긴다.
- **가까운 배경:** 지형 바로 뒤에 실장된 부품의 밝기를 낮추고 실제 이동면의 단면과 접점을 유지한다. 정체가 불명확하고 거짓 계단처럼 보이던 대형 장식판 8개는 출력에서 제거했다.
- **덕트:** 냉각 유도판을 8개 통풍 슬롯, 접힌 상단과 두 체결 귀가 읽히는 판금 덕트로 교체했다. C04·C06의 주 부품 및 C05·C08의 이웃 부품에 함께 적용한다.

먼지의 위치는 [실제 PC의 축적 사진](https://www.pugetsystems.com/support/guides/preventative-maintenance-dust-buildup/)을, 불투명한 지형과 뒤쪽 구조의 명암 구분은 [Team Cherry의 교차로 화면](https://www.teamcherry.com.au/blog/hollow-knight-then-and-now)을 직접 비교했다. 먼지 원화·덕트·원경 수정은 내장 `image_gen` 경로이며 [원본과 프롬프트](../art/levels/layered-source/feedback-dust/)는 로컬 보관한다. [패킹 스크립트](../scripts/bake-level-feedback.py), 게임용 PNG, [접촉 좌표](../assets/levels/layered/component-dust.json), [출처·해시](../assets/levels/layered/feedback-dust.provenance.json)는 변경과 함께 보존한다.

![피드백 이전과 현재. 왼쪽 이전, 오른쪽 현재](figures/level-audit/feedback-comparison.jpg)

후속 검증은 직접 수행했다.

| 실제 명령·범위 | 결과 |
|---|---|
| `scripts/survey-levels.py tmp/level-feedback/after --native` | 실제 SDL 창 39실·115시점 육안 검토. |
| `scripts/survey-levels.py tmp/level-feedback/narrow --size 1024 720` | SDL 소프트웨어 출력 147시점 육안 검토. |
| `-m tests.smoke.environment_opacity_smoke --output-dir tmp/level-feedback/opacity-final` | 115시점의 지형·케이스 내부 303,198개 표본. 자홍색/녹색 배경으로 바꿔도 출력 차이 0. 투명해야 할 문과 외곽 경계는 검사에서 제외한다. |
| `-m tests.smoke.layered_environment_smoke --output-dir tmp/level-feedback/layers-final` | 네 구역의 네 층 가시성과 시차 순서 통과. 카메라 100 이동 시 42/80/100/108px, 훈련장은 50/96/120/130px. |
| `tmp/level-audit/atmosphere_check.py` | 부유 먼지 변화 56/172/180/248px. 구역별 60회 그리기 중앙값 2.83/1.47/1.82/1.26ms. 화면 표시 대기를 포함한 FPS 측정은 아니다. |

위 실행은 모두 `.venv/Scripts/python.exe`를 사용했다. 마지막 팬 먼지 위치 보정 뒤에는 냉각부만 `tmp/level-feedback/cooling-final --native --areas cooling`과 `tmp/level-feedback/cooling-narrow-final --areas cooling --size 1024 720`로 다시 촬영했다. 나머지 구역의 유효한 관찰을 재사용했다. 제작 패킹은 별도 도구 Python으로 수행했다. 이번에는 충돌·입력·전하·출구 배치를 바꾸지 않아 기존 동선 검사를 재실행하지 않았다. 사용자 직접 플레이의 미술·길 찾기 평가는 남아 있으며, 모든 이동 궤적을 검사한 것은 아니다.

## 첫 감사에서 발견한 문제와 적용한 수정

| 기준 | 감사 결과 | 적용 |
|---|---|---|
| 거리·깊이 | 네 층의 시차는 동작했지만 큰 원경 콘덴서와 밝은 중경이 착지면과 경쟁했다. | 원경에만 3×3 가중 흐림과 공통 먼지색을 합성하고 밝기를 낮췄다. 인접 부품은 주 부품보다 어둡게 둔다. 착지면·워든의 2픽셀 격자는 유지한다. |
| 재질 통일 | C03의 광택, 촘촘한 금속 결, 큰 볼트가 다른 방의 무광 픽셀 핀과 달랐다. kiln의 발판과 C06 유도판도 과하게 밝았다. | C03을 이웃 방과 같은 `sink` 핀·`walk-shroud` 단면으로 조립했다. 밝은 핀과 유도판을 낮추고 공중 선반에는 짧은 후판 체결 귀를 붙였다. |
| PSU 정체성 | 팬·EMI 필터·주변압기·PFC 권선·정류핀·출력 하니스는 읽힌다. 녹색 기판이나 HDD 원판 등 다른 기계의 모티프는 현재 배치에 없었다. | 흑연 기판과 강판을 유지하고 구리는 권선·접점에 한정했다. T01 기동 저항이 큰 계단 뒤에 완전히 숨지 않도록 위치를 높였다. |
| 불필요한 생성 디테일 | C03의 사진 같은 세부와 다른 방 사이의 재질 차, 일부 떠 보이는 선반이 가장 뚜렷했다. | 광택이 강한 별도 협곡 재질을 런타임에서 빼고 같은 구역 원화를 재사용했다. 형태·체결·광원·픽셀 크기를 함께 비교했다. |
| 먼지 | 표면 퇴적은 있었지만 공기층의 움직임은 없었다. | 기존 바람 그늘의 퇴적을 유지하고 갈색 회색의 작은 섬유를 낮은 밀도로 추가했다. 냉각부는 더 빠르게 흐른다. 전하와 혼동되는 청록 발광 입자는 사용하지 않는다. |
| 시야 | 출입구의 전역 암전이 최대 64%여서 착지면까지 어두워졌다. T01 서쪽 끝의 전경이 워든 몸통을 가렸다. | 전역 암전 상한을 28%로 낮추고 국소 통로 그림자는 유지했다. T01 덮개·레일을 천장으로 올려 같은 위치에서 몸 전체가 보이게 했다. |
| 전하 트릭 | 환경 전하 61곳 중 후반 16실에 26곳이 있었다. 평지까지 순간이동으로 넘겨 지형의 의미가 약했다. | 주 변환부 30→8, 출력·냉각 26→4, 훈련 5 유지로 총 17곳. 수직 분기·모선 우회·보스 양옆·훈련에 남겼다. 닫힌 정비 셔터를 가로지르는 전하 생성도 차단했다. |
| 탐험과 수확 | S07→S08→C01, C07→C08이 단순한 연속 통로였다. 배기구 도착은 종료 상태만 남겼다. | S08 하니스 위·아래 선택로, C01의 미리 보이는 상단 잠금문, C08에서 열리는 C01 왕복 귀환로를 추가했다. S07·C07은 쉬어가는 평탄면으로 유지한다. |

![같은 방의 수정 전후. 왼쪽 이전, 오른쪽 현재](figures/level-audit/comparison.jpg)

## 규모와 탐험 밀도의 판정

현재 39실·구간의 물리 연결은 48개, 독립 순환은 10개다. 권선 획득 후의 영구 접점 세 쌍은 별도다. 방 수를 늘리는 대신 현재의 상하 경로와 잠긴 문의 앞·뒤, 실제로 짧아지는 귀환을 보강했다. S08 위 길은 기본 점프로 양방향 통과하며, C08 도착 뒤 C01까지 기존 네 통로를 한 통로로 줄인다.

**잊혀진 교차로와 같은 플레이 밀도까지 완성됐다고 판정하지 않는다.** 그 지역은 상점·휴식·구출·선택 보스 등 여러 수확을 가지며 방 개수만으로 동등한 탐험 경험을 판단할 수 없다. 현재 후반 16실에는 적·습득물·회복 시스템이 없고, T01 최상단에도 습득 보상이 없다. 이번에는 기존 시스템 안에서 지름길과 경로 선택을 수확으로 만들었다. T01 상단·S05 점검 포켓은 향후 보상 후보이고, 회복량이나 새 아이템 규칙은 확정하지 않았다. [교차로의 구성](https://hollowknight.wiki/w/Forgotten_Crossroads)

## 아트 판단에 사용한 공개 자료

Team Cherry의 같은 장소 전후 화면은 뒤쪽 구조를 늘리면서 깊이와 전경을 함께 설계한 사례다. 이를 이 프로젝트의 원경·중경·착지면·전경 구분에 적용했다. [Team Cherry 전후 비교](https://www.teamcherry.com.au/blog/hollow-knight-then-and-now)

Valve의 제작 자료는 재질 세부보다 실루엣·명도·시각적 우선순위를 먼저 읽히게 하는 스타일을 설명한다. 이 감사에서는 이를 C03의 지나친 금속 결과 밝은 덕트를 판단하는 기준으로 해석했다. [Illustrative Rendering in Team Fortress 2](https://steamcdn-a.akamaihd.net/apps/valve/2007/NPAR07_IllustrativeRenderingInTeamFortress2.pdf)

생성형 아트의 일관성에는 같은 스타일 참조를 쓰고 그 적용 강도를 통제하는 방법이 있다. 다만 참조만 같다고 게임 안의 품질이 보장되지는 않는다. 이번 수정은 추가 생성을 반복하지 않고 같은 구역의 원화와 실제 게임 크기를 기준으로 재질·세부 밀도·연결점을 맞췄다. 이는 해당 도구 설명에서 확장한 프로젝트의 검수 기준이다. [Adobe 스타일 참조 설명](https://helpx.adobe.com/firefly/web/work-with-images/generate-images/reference-images-for-styling.html)

## 모든 방의 현재 대표 화면

![주 변환부 1](figures/level-audit/power-0.jpg)
![주 변환부 2](figures/level-audit/power-1.jpg)
![주 변환부 3](figures/level-audit/power-2.jpg)
![출력부 8실](figures/level-audit/storage-0.jpg)
![방열부 8실](figures/level-audit/cooling-0.jpg)
![대기전원 3구간](figures/level-audit/training-0.jpg)

## 실제 검사와 한계

- `.\.venv\Scripts\python.exe scripts/survey-levels.py tmp/level-audit/after --native`: 실제 SDL 창에서 39실·구간 115시점과 좌표 목록 생성, 전부 육안 확인.
- `.\.venv\Scripts\python.exe scripts/survey-levels.py tmp/level-audit/narrow --size 1024 720`: SDL 소프트웨어 출력 147시점, 전부 육안 확인. 좁은 창의 새 가림·착지면 소실은 발견하지 못했다.
- `.\.venv\Scripts\python.exe -m tests.smoke.layered_environment_smoke --output-dir tmp/level-audit/depth-final`: 실제 SDL 창에서 네 구역의 네 층 모두 가시 출력에 기여하고, 원경→중경→지형→전경의 이동량 순서가 유지됐다. 주 변환부·출력부·냉각부에서 카메라 100 이동 시 42/80/100/108px, 다른 배율의 훈련장에서는 50/96/119/130px였다.
- 관련 자동 검사 7개: 후반 16실 출구 사이의 기본 이동 왕복, 출입구 착지, 기존 걸쇠, 전하 도착점·닫힌 셔터, 전원 방·전하 정합성 통과. S08 선택 상부는 별도 양방향 6회 점프 착지 확인.
- `.\.venv\Scripts\python.exe tmp/level-audit/native_return.py`: 실제 SDL 키 이벤트로 배기구 도달 → 귀환로 개방 → C08→C01→C08을 걸어서 통과했다. 도착 접지·완료 상태 유지 확인. 구간 시작점 배치는 검사 코드가 수행했다.
- `.\.venv\Scripts\python.exe tmp/level-audit/atmosphere_check.py`: 다른 장면 시간을 고정하고 먼지만 3초 진행하면 구역별 104/176/180/248 출력 픽셀이 바뀌었다. 각 60회 그리기 호출의 중앙값은 2.51/0.96/1.25/0.61ms였다. 파일 저장·화면 표시 대기·게임 갱신을 포함한 FPS 보장은 아니다. 마지막 훈련 먼지 변경은 `tmp/level-audit/training_atmosphere_check.py`로 재확인했고, 세 구간의 같은 카메라·시간에서 31개 섬유 좌표가 전부 같아 경계에서 튀지 않는다.
- 범위 밖의 전투 시스템·캐릭터 이펙트 회귀는 재실행하지 않았다. 사용자 직접 탐험 시간·조작감·최종 미술 선호는 아직 확인하지 않았다.

이번 요청에 따라 별도 Spec Kit 문서는 작성하지 않았다. 현재 공간 기준은 방별 문서와 게임 설계에, 감사 결과·실행 근거는 이 문서에 기록한다.

관련 자동 검사의 실제 선택 명령은 다음과 같다.

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.integration.test_region_scene.RegionSceneTests.test_inputs_move_camera_and_charges_clear_terrain tests.integration.test_region_scene.RegionSceneTests.test_charge_cannot_cross_a_closed_service_shutter tests.integration.test_region_scene.RegionSceneTests.test_power_handoff_and_all_region_gates tests.integration.test_region_scene.RegionSceneTests.test_each_region_port_uses_the_far_edge_and_grounds_the_return tests.integration.test_region_scene.RegionSceneTests.test_all_shutters_stop_walking_and_only_the_service_side_releases tests.unit.test_region_traversal tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_room_outlines_doors_and_charge_clearance
```

S08의 별도 검사는 게임 Python의 표준입력으로 실행했다. 실제 Character에 1/60초 A/D+Space를 넣어 `(240,126)→(376.8,265)`, `(505,265)→(657.8,374)`, `(925,374)→(1129.8,329)`, `(1370,199)→(1229.2,329)`, `(1125,329)→(944.2,374)`, `(695,374)→(474.2,265)` 착지를 확인했다. 각각 출발점을 정한 여섯 구간 검사이며 한 번의 연속 주행은 아니다.

좌표 목록의 `bounds/solids/deposits/charge_centers/enemies/world_center`는 월드 좌표다. 전원 장치의 `definition`은 지도 원본 정의이며 좌상단 기준 좌표를 포함하므로 그리기에는 별도 `world_center`를 사용한다. `service_mouths`는 동적으로 추가되는 구역 사이 통로를, `closed_shutters`는 초기 잠금 상태를 포함한다. 전원 내부 25통로는 각 방의 `passages`에 양쪽 방향으로 기록한다.
