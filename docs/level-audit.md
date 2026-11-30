# 전원공급장치 전체 레벨 감사와 수정

## 방전 재배치·기판 폐기·핀 확장

후속 피드백으로 sump은 320폭 방전 위 중앙44폭 발판으로 정정한다. S06 헐거운 기판은 폐기하고 핀은 S04 외 S07 교전 후퇴·S08 낙하 위치로 확장한다. 아래 수치와 화면은 각 증분 당시 기록이다. [최신 검증](../specs/046-gimmick-level-design/verification.md).

## 기믹 중심 전체 경로 재설계

사용자 후속 평가에 따라39실의 성공 이득·실패 회수·전투·보상·귀환을 다시 검토했다. 4실의 지형/기믹을 재설계하고 C03 횡풍·C07 고장 팬을 폐기했으며 나머지33실은 각 역할에 따라 보존했다. 두 창 크기에서 실제 입력40·설치 관찰14건을 확인했다. [전체 검토와 변경 화면](figures/psu-gimmicks-v3/index.html) · [39실별 판단](../specs/046-gimmick-level-design/analysis.md) · [현재 기믹 기준](systems/level-gimmicks.md). 아래 환경 보정은 각 당시의 검증 기록이며 이번 이동 경로의 완료 근거로 대신하지 않는다.

주 변환부 20실, 2차측 출력부 8실, 방열·배기부 8실, 대기전원부 3구간의 환경 감사다. 현재 통로 발광·발판 여유·일반 적 배치의 결과는 [040 검증](../specs/040-level-encounters/verification.md)을 따른다. 아래 환경 비교는 각 보정 당시의 기록이며 최신 적 배치·발판의 화면이 아니다. 실제 연결과 공간 역할은 [39실 표](level-room-layouts.md)에 있다.

[현재 다른 세 구역의 36실 비교](../art/levels/mount-audit-v7/comparison.html). 전체 캡처는 로컬 보관이며 비교 이미지는 Git에 보존한다.

## 다른 구역의 근경 레이어 접지 보정

2026-11-29. 사용자가 지적한 부유감은 부품 원화만의 문제가 아니라 원경·중경 위에 근경 물체가 얹힌 듯 보이는 배치다. 출력부 S02~S05와 냉각부 C01~C03에서 높은 플레이 턱을 따라 올라가던 근경 설치 높이를 낮췄다. 주 변환부·출력부·냉각부에는 개별 받침 대신 같은 근경 깊이의 연속된 케이스 설치면을 배치했다. 기존 판재의 고정 폭 모듈을 사용해 비례를 유지했고 새 원화는 생성하지 않았다. 대기전원부 배치와 부품 폭·시차·충돌면은 유지했다.

![왼쪽 이전, 오른쪽 현재: 출력 코일, 냉각핀, 피드백 기판의 설치면](figures/level-environments/depth-grounding-v7.jpg)

실제 SDL `scripts/survey-levels.py art/levels/mount-audit-v7/deck --native --areas power storage cooling`의 36실·101시점 전부와, 같은 도구의 `narrow --native --areas power storage cooling --size 1024 720` 중 대표 36시점을 직접 관찰했다. 좁은 화면의 나머지 97시점은 촬영만 했다. `-m tests.smoke.layered_environment_smoke --output-dir art/levels/mount-audit-v7/depth`에서 네 구역 가시층·시차·배우 초점 보존을 확인했다. 이는 미술 판정을 대신하지 않는다. 충돌·전투를 바꾸지 않아 전체 회귀는 실행하지 않았다. 아래 원화·배치 보정 기록은 이번 수정 이전 단계다.

## 칩과 변압기 원화의 실장 형태 정정

2026-11-29. 아래 설치 높이 보정 후에도 세워진 칩 윗면과 허공으로 뻗은 핀의 문제를 놓쳤다. 이미지 관찰을 했다는 사실이 올바른 미술 판정을 뜻하지 않았으며, 해당 부품의 접지 판정은 정정한다. 광결합기와 변압기 원화를 내장 이미지 생성으로 다시 제작해 기판·받침과 몸체의 연결을 명시했다. [실제 교체 전후](figures/level-environments/chip-mounted-v6.jpg) · [원화·제작 지시·해시](../assets/levels/environment/provenance/mounted-components.json)

실제 SDL `scripts/survey-levels.py art/levels/chip-mounted-v6/installed --native --areas training power`와 `installed-narrow --native --areas training --size 1024 720`로 촬영했다. 직접 관찰한 범위는 대기전원부 두 크기의 전체 28시점과 주 변환부 대표 20시점이다. 원화와 경로만 교체했으며 충돌·시차·게임 규칙 검사 및 전체 회귀는 재실행하지 않았다. 아래 전수 감사·설치 높이 보정의 이미지는 이 교체 이전 기록이다.

## 근경 설치 높이 재보정

2026-11-29 후속 피드백 반영. 받침을 아래로 연장한 것만으로 부유감을 해결했다고 본 이전 판단을 정정한다. 근경의 최소 230단위 상승과 중경의 방 높이 비례 상승을 제거했다. 근경은 바닥과 이어진 몸체·턱 위에 놓고, 공중 선반과 천장은 설치면에서 제외한다. 중경도 낮은 바닥 실장대로 내렸으며 대기전원부의 연결된 계단은 보존한다. 기존 원화·부품 크기·시차·충돌면은 유지했다.

![왼쪽 이전, 오른쪽 수정: kiln 코일, C05 덕트, 대기전원부의 계단 설치](figures/level-environments/grounding-v5.jpg)

게임 Python으로 `scripts/survey-levels.py art/levels/grounding-v5/final --native`와 `final-narrow --native --size 1024 720`를 실행했다. 실제 이미지로 직접 관찰한 범위는 39실의 1280×720 전체 115시점과 1024×720 대표 39시점이다. 좁은 화면의 나머지 108장은 촬영만 했으므로 육안 확인 범위에 포함하지 않는다. `-m tests.smoke.layered_environment_smoke --output-dir art/levels/grounding-v5/depth`에서 네 구역의 가시층·시차·배우 초점 보존이 통과했다. 이 검사는 부유감의 미술 판정을 대신하지 않는다. 배치만 바뀌어 전투·이동 전체 회귀는 실행하지 않았다.

아래는 앞선 원화 재제작 단계의 기록과 화면이다. [해당 단계 전후 비교](../art/levels/full-audit-v4/review.html)

## 환경 크기와 실장 구조 전수 보정

2026-11-29. 현재 원화와 수정 전후 실제 SDL 캡처를 직접 열어 색·거리·크기·체결·잘린 끝을 판단했다. 1280×720의 115시점, 1024×720의 147시점을 전부 관찰했다. 마지막 S08 수정은 해당 구역을 두 크기로 다시 촬영해 반영했다. 캐릭터와 적의 외형·전투 크기는 사용자 결정에 따라 유지한다.

판정에는 Dan Taylor가 설명한 일관된 시각 언어, 길 안내, 환경을 통한 이야기 전달을 적용했다. 이 프로젝트에서는 밝고 선명한 이동면, PSU 기능에 맞는 부품, 실제로 연결되는 지지 구조로 해석했다. [Ten Principles of Good Level Design](https://www.gamedeveloper.com/design/ten-principles-of-good-level-design-part-1-)의 원칙과 [Team Cherry의 교차로 전후 화면](https://www.teamcherry.com.au/blog/hollow-knight-then-and-now)의 흐린 뒤쪽 구조·어두운 전경·읽히는 통과 공간을 함께 비교했다.

| 발견한 문제 | 현재 적용 |
|---|---|
| 방 폭에 따라 같은 부품 크기가 바뀌고, 가는 전선 묶음이 캐릭터와 비슷한 규모로 보임 | 부품 종류·거리별 폭을 고정. 워든 높이 83보다 한 가닥이 굵은 두 케이블과 소켓형 하니스로 재제작. 좁은 방은 배선을 축소하지 않고 해당 전경을 비움. |
| 떠 있는 받침·뒤판, 반투명한 먼 부품 | 실장대와 후판을 재제작. 상단·볼트 비율을 유지하면서 몸체를 케이스 아래까지 연결. 부품과 받침은 같은 시차로 이동하고 먼 부품도 불투명 윤곽을 유지. |
| 팬 날개·프레임의 연결과 비례, 잘린 통로 원화, 밝은 셔터 | 7엽 회전자·프레임·완전한 통로 테두리·무광 셔터 재제작. 회전축과 개구 정렬, 통로 위아래 음영을 부드럽게 연결. |
| 거리 대비와 전경 가림 | 중경·근경·후판의 공기색 강도를 정리. 기존 여섯 패스와 0.42/0.64/0.88/0.96/1/1.12 시차 유지. 수직 점프 및 높은 출구와 겹친 모서리 배선 제거. |
| 대기전원 원경과 S08의 약한 구역 식별 | 대기전원 원경을 작은 부품 열로 재제작. S08은 분배 기판 대신 소켓·고정부로 연결된 출력 하니스를 드러냄. 네 구역은 전력 변환 / 여과·분배 / 공기 유도·방열·배기 / 기동·보조 전원의 부품 구성으로 구분. |

새 원화 9종은 내장 이미지 생성으로 제작하고 [패킹 스크립트](../scripts/pack-level-audit.py)로 비례 축소했다. [원화 경로·해시·제작 지시 요약](../assets/levels/environment/provenance/assemblies.json)과 [지속 적용할 크기·실장 기준](art-direction.md#환경의-크기와-실장-기준)을 함께 유지한다.

![주 변환부 1](figures/level-audit/v4-power-0.jpg)
![주 변환부 2](figures/level-audit/v4-power-1.jpg)
![주 변환부 3](figures/level-audit/v4-power-2.jpg)
![출력부 8실](figures/level-audit/v4-storage-0.jpg)
![냉각부 8실](figures/level-audit/v4-cooling-0.jpg)
![대기전원 3구간](figures/level-audit/v4-training-0.jpg)

실제 검사는 게임 Python `.venv/Scripts/python.exe`로 실행했다.

- `scripts/survey-levels.py art/levels/full-audit-v4/scale-final --native`, 같은 도구의 `narrow --native --size 1024 720`: 39실·262시점 촬영과 육안 검토. 최종 S08은 `storage-final`, `storage-narrow-final`에 `--areas storage`로 재촬영하고 전체 묶음에 합쳤다.
- `scripts/check-level-art.py art/levels/full-audit-v4/check-final --native`, 같은 도구의 `check-narrow-final --native --size 1024 720`: 138,678 / 144,473 지형 표본의 배경 비침 0, 보행·두 점프 높이 표본의 전경 가림 0. 초기 좁은 화면에서 발견한 kiln 상단 가림은 오른쪽 배선을 제거한 뒤 통과했다.
- `-m tests.smoke.layered_environment_smoke --output-dir art/levels/full-audit-v4/depth-final`: 네 구역의 가시층·시차·배우 초점 보존 통과. 카메라 100 이동 시 42/64/88/96/100/112px. 훈련장은 1.2배 화면의 카메라 125 이동 시 63/96/132/144/150px이며 전경은 경로 확보를 위해 비어 있다.
- `art/levels/full-audit-v4/motion.py`: 실제 SDL에서 흡기 팬의 회전각과 카메라 위치를 바꾼 13장, 출력부 카메라 위치를 바꾼 13장을 직접 비교. 날개·축·프레임과 부품·받침 연결을 확인했다. 검사 코드가 각도와 카메라를 지정한 시퀀스이며 수동 플레이 기록은 아니다.
- 관련 자동 검사 9개 통과: 통로 음영의 경계·블렌드 복원, 소프트웨어 공기색 합성, 닫힌 셔터, 구역 연결·도착 접지, 왕복 기본 이동, 전원 방 통로와 소속 전환. 초기 실행의 오래된 검사명 하나는 현행 이름으로 정정해 재실행했다.

화면 관찰과 표본 검사는 모든 이동 궤적이나 최종 미술 선호를 보증하지 않는다. 전투 규칙·적 크기·충돌면을 변경하지 않아 관련 없는 전체 회귀는 실행하지 않았다. 이번 환경 보정에 별도 Spec Kit 문서는 만들지 않았다.

관련 자동 검사 선택:

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.integration.test_character_scene.CharacterSceneTests.test_passage_shadow_fades_at_edges_and_restores_blending tests.integration.test_character_scene.CharacterSceneTests.test_software_atmosphere_preserves_mask_and_reuses_its_target tests.integration.test_region_scene.RegionSceneTests.test_charge_cannot_cross_a_closed_service_shutter tests.integration.test_region_scene.RegionSceneTests.test_power_handoff_and_all_region_gates tests.integration.test_region_scene.RegionSceneTests.test_each_region_port_uses_the_screen_edge_and_grounds_the_return tests.integration.test_region_scene.RegionSceneTests.test_all_shutters_stop_walking_and_only_the_service_side_releases tests.unit.test_region_traversal tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_room_outlines_doors_and_charge_clearance tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_passage_ownership_waits_for_the_visible_exit_edge
```

## 시안 대조와 거리감 재보정

이전 적용본은 원경이 크게 잘려 빈 배경으로 보이고, 코일·지지판이 플레이 면과 비슷하게 선명했다. 같은 크기로 시안을 대조해 원경 4개와 판금 4개를 재제작하고, 원경의 카메라 이동 범위 계산·부품 크기·지지판 접지를 수정했다. 근경에도 약한 흐림을 적용한다. 중경·근경·지지판은 부품 알파를 유지하면서 명암을 공기색에 가깝게 좁힌다. 초근경 배선의 위치는 높은 이동 경로에 맞춰 조정했다.

![승인 시안과 수정된 실제 SDL 화면](figures/level-environments/art-v3-compare-S02.jpg)

[수정 전·시안·실제 화면·카메라 이동](../art/levels/art-direction-v3/review.html) · [생성 프롬프트](../assets/levels/environment/provenance/surfaces-generation.json) · [출처·해시](../assets/levels/environment/provenance/surfaces.json)

실제 SDL 39실·115시점을 촬영하고 대표 화면과 수정 구역을 눈으로 대조했다. `tests.smoke.layered_environment_smoke --output-dir tmp/art-v3-air-focus`에서 여섯 층 시차와 배우 초점 보존을 확인했다. 거리 합성 전후 SDL 배율·viewport 복원도 확인했다. `scripts/check-level-art.py tmp/art-v3-air-geometry` 및 `tmp/art-v3-air-geometry-narrow --size 1024 720` 검사에서 지형 비침·지정 배우 표본의 전경 가림 0을 확인했으며, `tests.integration.test_region_scene -q` 13개가 통과했다. 이 검사는 시각적 완성도 판정을 대신하지 않는다. 실제 레벨의 충돌면·캐릭터 크기·출입구를 유지하므로 시안과 모든 실루엣이 일치하는 것은 아니다.

## 승인 시안의 게임 적용

2026-11-28의 첫 적용 기록이다. 이후 시각적 차이에 대한 피드백을 받아 위 절에서 다시 수정했다.

![주 변환부·출력부·방열부·대기전원부의 실제 SDL 화면](figures/level-environments/art-v2-rooms.jpg)

- **에셋과 형태:** 새 런타임 PNG 33개는 부품 23개, 지지판·실장대·핀·먼지·코너 배선 5개, 구역 원경 4개, 두 상태 출구 센서 시트 1개다. 콘덴서의 상면 타원과 원통, 코일 구멍과 권선, 평행 방열핀, 소켓 구멍, 배선 연결·끝을 원화와 실제 게임 배율에서 확인했다. 기존 지형 단면과 인터랙션 장치의 원화도 확인했다. 잘린 끝이 공중에 보이던 배선은 코너용으로 재생성했고, 센서의 녹색 기판은 흑연색으로 재제작했다. [생성 프롬프트](../assets/levels/environment/provenance/components-generation.json) · [출처·크기·해시](../assets/levels/environment/provenance/components.json)
- **깊이와 연결:** 큰 부품 하나 대신 작은 실장군·원경 반복·가까운 인접 부품을 배치했다. 지형 뒤 지지판에는 0.96 시차를 주고, 먼 합성에서만 흐림을 적용한다. 케이블은 1.12 시차지만 케이스 몸체가 그 끝을 가린다. 높은 이동 경로가 모서리에 닿는 열 개 방·구간에서는 해당 쪽 전경을 비웠다. 연속 정비대는 전체 구간의 원경 부품과 양 끝 케이블을 같은 좌표계로 그린다.
- **먼지:** 부품 원화의 상면·체결 틈에 얇은 막과 일부 뭉침을 넣었다. 이 위에 구형 먼지 윤곽 마스크를 중복하지 않는다. 지형은 노출된 상면의 일부에 5~12월드 단위 높이의 끊긴 퇴적을 붙인다. 전체 외곽을 밝은 띠로 덮지 않는다.
- **참조:** [실제 교차로 1920×1080 캡처](https://cdn.4news.it/wp-content/uploads/2019/08/Hollow-Knight_20190809210840.jpg)의 어두운 이동면·밝은 빈 공간·반복과 가림을 비교했다. [실제 PC 내부 사진](https://www.pugetsystems.com/support/guides/preventative-maintenance-dust-buildup/)은 수평면의 얇은 퇴적과 배선 틈의 뭉침을, [공식 일러스트 과정](https://tips.clip-studio.com/en-us/articles/1640)은 희미한 먼지층과 부분 흐림을 참고했다. 참고 게임의 에셋을 복사하지 않았다.

**실제 검사**

| 구분 | 명령과 결과 |
|---|---|
| 화면 관찰 | `.venv/Scripts/python.exe scripts/survey-levels.py tmp/art-v2-delivery --native`: 실제 SDL 39실·115시점. 전체 시점과 원화 연락판을 검토하고 크기·케이블 끝·반복 지지판을 수정했다. |
| 가시성·시차·초점 | `.venv/Scripts/python.exe -m tests.smoke.layered_environment_smoke --output-dir tmp/art-v2-final-check/layers`: 네 구역 모두 통과. 기본 배율의 카메라 이동 100에 42·64·88·96·100·112픽셀. 1.2배 정비대는 이동 125에 63·96·132·144·150·168픽셀. 배우·전하 청록 표본 모두 보존. |
| 비침·가림 | `scripts/check-level-art.py`를 기본 1280×720과 `--size 1024 720`으로 실행. 115+147시점, 지형 표본 138,678+144,473곳에서 비침 0. 접지·한 몸 높이·두 몸 높이의 배치 가능한 배우 표본에서 전경 가림 0. [집계](level-art-check.json) |
| 전환 관련 회귀 | `.venv/Scripts/python.exe -m unittest tests.integration.test_region_scene -q`: 13개 통과. 도착 발 높이·출입구·셔터·왕복을 포함한다. |
| 방열핀 후속 확인 | 긴 핀은 직선 몸체만 늘리고 머리·체결부의 비율을 보존한다. `scripts/check-level-art.py tmp/art-v2-fin-check --areas cooling`: 냉각부 26시점·48,771 지형 표본의 비침·배우 가림 0. 실제 SDL C03 화면 재확인. |

이는 정해진 시점과 위치 표본의 검사다. 모든 가능한 이동 궤적·출시 품질을 보증하지 않는다. 사용자 직접 플레이의 미술 선호, 탐험 보상·회복·전투 밀도 평가는 남아 있다. 이번 작업의 미술 방향과 코드·출처·검사 집계는 위 현행 문서에 기록하며 새 명세 문서는 만들지 않았다.

## 근경과 완전한 부품의 재구성

이 절과 문서 하단의 대표 화면은 승인 시안 적용 이전 수정 단계의 기록이다.

- **깊이:** 원경/중경/근경/지형/전경을 0.42/0.64/0.88/1.00/1.12 시차로 분리했다. 인접 부품은 어두운 중경, 주 부품은 약하게 흐린 근경이다. 두 배경 합성 뒤에 각각 초점 처리를 하고 지형·배우는 그 후에 그린다. 팬 회전자도 배경 초점 처리 앞에 배치했다. 단순히 투명도를 낮추는 방식으로 깊이를 대신하지 않는다.
- **원화:** `assets/levels`의 PNG 481개, 고유 해시 439개를 전수 확인했다. 레이어 원화 110개와 나머지 고유 이미지 329개의 연락판을 직접 관찰하고 실제 39실의 로딩 경로와 대조했다. 현행 로딩 99개 중 16개를 재제작했고 83개는 유지했다. 먼지 패킹 원본 4개와 미사용·재사용 보류 378개는 별도로 분류했다. 구판의 녹색 기판·외부 산업 설비 등은 현행 배치의 승인 자산이 아니다. [파일별 용도·잘림 판정·해시](level-asset-audit.json)
- **재제작 16종:** 입력 단자, 주 변압기, PFC 초크, 팬 배플, 출력 모선, 분배 기판, 콘덴서 열, 출력 초크, 납땜면, 절연 슬롯, 벌크 콘덴서, 대기전원 배선, 출력 소켓, EMI 필터, 보조 보빈, 광결합기. 조립대처럼 잘린 바닥·코일 윗부분·중간에서 끝나는 배선을 완결된 부품으로 바꿨다. 기존 납땜면의 기둥 같은 형태는 실제 기판 뒷면의 패드·도체 패턴으로 교체했다.
- **잘림과 접합:** 새 부품은 원본 셀 안에서 윤곽이 닫히는지 확인하고 비례 축소·32색 패킹 후 사방 8px 이상의 투명 여백을 남긴다. 서로 다른 깊이를 억지로 잇던 긴 기판 띠를 제거했다. 케이스 위에 겹치던 불투명 사각형은 열린 공간 안의 충돌체에만 남기고, 표면 판재 끝은 불투명 몸체 안으로 점차 어둡게 연결한다. 의도된 지형 가림과 원본 잘림은 구분했다.
- **먼지:** 원경의 퇴적과 기존 부품의 윤곽 먼지를 유지했다. 새 16종은 원화에 퇴적을 포함하므로 옛 좌표로 먼지를 중복 투영하지 않는다. 광결합기는 훈련장 지형 뒤에 위치를 고정해 구간 변경 시 튀거나 바닥 위에 떠 보이지 않게 했다.

![이번 수정 전과 현재. 왼쪽 이전, 오른쪽 현재](figures/level-audit/depth-comparison.jpg)

부품의 구분은 [onsemi의 PSU 내부 구성 자료](https://www.onsemi.com/site/pdf/inside_the_power_supply.pdf)와 [Corsair의 PSU 기술 설명](https://forum.corsair.com/blog/icue-controllers/ax860i-technical-details/)을 참고했다. 깊이 표현은 [Unity의 Hollow Knight 제작 사례](https://unity.com/made-with-unity/hollow-knight)의 2D 원화를 깊이 있는 공간에 배치하는 설명과 실제 게임 화면을 대조했다. 새 원화는 내장 `image_gen`으로 제작했다. [패킹 코드](../scripts/pack-level-depth.py) · [원본·출력 해시](../assets/levels/layered/depth-rebuild.provenance.json) · [로컬 원본·프롬프트](../art/levels/layered-source/depth-rebuild/)

다음 명령은 게임 Python `.\.venv\Scripts\python.exe`로 직접 실행했다.

| 실제 명령·범위 | 결과 |
|---|---|
| `scripts/survey-levels.py tmp/level-depth/final --native` | 실제 SDL 1280×720, 39실·115시점. 전부 육안 확인. |
| `scripts/survey-levels.py tmp/level-depth/narrow-native --native --size 1024 720` | 실제 SDL 좁은 창 147시점. 전부 육안 확인. |
| `-m tests.smoke.layered_environment_smoke --output-dir tmp/level-depth/layers-final` | 네 구역 모두 다섯 층이 가시 출력에 기여. 카메라 100 이동 시 42/64/88/100/112px, 훈련장은 50/77/106/120/135px. |
| 같은 초점 검사 | 배경 초점 유무로 구역별 166,424/253,816/146,933/189,384 픽셀 변화. 청색 배우·전하 표본 1,828/1,040/1,020/3,028개는 전부 동일. |
| `-m tests.smoke.environment_opacity_smoke --output-dir tmp/level-depth/opacity-final` | 115시점, 지형·케이스 내부 303,198개 표본의 배경 비침 0. |
| `tmp/level-audit/atmosphere_check.py` | 먼지 시간만 3초 진행 시 128/172/180/244픽셀 변화. 각 60회 그리기 호출 중앙값 3.18/1.65/1.93/1.70ms. 게임 갱신·표시 대기를 포함한 FPS 측정은 아니다. |
| 도구 Python의 `scripts/pack-level-depth.py`와 자산 목록 생성 검사 | 16개 출력 해시·투명 안전 여백 확인. 481개 파일 경로와 해시 기록. |

보조 `--native` 없는 소프트웨어 캡처에서는 케이스 메시의 가는 래스터 경계가 관찰됐다. 게임과 같은 실제 SDL 창에서는 같은 위치에 재현되지 않아 최종 미술 판정과 좁은 창 검증은 모두 실제 창 출력으로 교체했다. 소프트웨어 캡처를 실제 게임과 동등한 미술 결과로 보증하지 않는다. 이번 변경은 부품·레이어·지형 출력이며, 충돌·전투·동선 규칙은 바꾸지 않았다. 사용자 직접 조작감과 최종 미술 선호는 별도다.

## 먼지와 지형 가독성 후속 수정

첫 감사 이후 사용자가 지적한 먼지 부족·벽 비침·가까운 장식의 혼동·불명확한 부품을 수정한 이전 단계다. 아래 기록은 당시 변경의 근거로 남긴다.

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

현재 39실·구간의 물리 연결은 48개, 독립 순환은 10개다. 방 수를 늘리는 대신 현재의 상하 경로와 잠긴 문의 앞·뒤, 실제로 짧아지는 귀환을 보강했다. S08 위 길은 기본 점프로 양방향 통과하며, C08 도착 뒤 C01까지 기존 네 통로를 한 통로로 줄인다.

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

## 레벨 전환 위치 수정

2026-11-28 사용자 피드백에 따라 플레이어의 전환 위치를 수정했다. 주 변환부는 방 소속이 바뀔 때 카메라를 새 방 중심과 경계에 즉시 고정해 플레이어가 화면에서 튀었다. 후반 방과 별도 장면은 서로 다른 입구 높이에 배치하면서 화면 높이를 보존하지 않았고, 몸체와 통로 경계에도 고정 18단위의 여백이 생겼다.

주 변환부에서는 플레이어 월드 좌표를 유지하며 카메라가 새 목표로 부드럽게 이동한다. 후반 방은 도착 바닥에 접지시키면서 카메라에 같은 높이 차이를 적용한다. 별도 장면 사이에는 viewport에 대한 발 높이 비율을 전달한다. 도착 몸체는 출입구 경계에 맞추며, 카메라가 입구 높이를 유지하는 동안 드러나는 방 위·아래는 불투명 케이스 몸체로 채운다.

- 자동 검사: 아래 명령의 관련 검사 15개 통과. 주 변환부 25통로의 좌우·상하 양방향 50건, 후반 38방향을 두 viewport에서 76건, 대기전원↔주 변환부↔출력부 장면 교체 네 방향의 발 높이·착지·입구 경계를 검사했다. 기존 셔터·도착 보호·점프 진입·카메라 벽 접촉도 통과했다.
- 실제 SDL 키 입력: `.\.venv\Scripts\python.exe -B tmp/transition-native.py`로 S01→S02, C03→C04, C04→C03을 걸어서 통과했다. 전환 직전/직후 화면상 발 높이는 각각 565/565px, 285/285px, 526/526px이며 모두 접지했다. 시작 위치만 검사 코드가 배치했다. 직전·직후·0.6초 뒤 화면을 관찰했다.
- 실제 연속 월드: `.\.venv\Scripts\python.exe -B tmp/transition-power-native.py`로 intake→rift를 걸어서 통과했다. 발의 월드 높이 168을 유지했고 카메라는 지수 보간식과 일치했다. 초기 검사 스크립트의 프레임당 45단위 고정 한계는 실제 dt에 따라 달라지는 정상 보간에도 실패해, 보간식 자체와 비교하도록 바로잡았다.
- 화면 근거: 로컬 `tmp/transition-native/`의 전환별 before/after/settled PNG와 `contact-sheet.jpg`. 자동 검사·실제 창 관찰을 수행했으며 사용자 직접 조작감 평가는 아직 받지 않았다. 관련 없는 전투·에셋 전체 회귀는 실행하지 않았다.

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.integration.test_region_scene tests.integration.test_character_scene.CharacterSceneTests.test_camera_lags_motion_freezes_at_walls_and_resets_with_player tests.integration.test_character_scene.CharacterSceneTests.test_camera_freezes_at_low_wall_inside_world_bounds
```
