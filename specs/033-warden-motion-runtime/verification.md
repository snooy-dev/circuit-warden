# Verification: 워든 게임용 모션 통합

**Date** 2026-11-28

## 자동 검사

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.unit.test_character tests.unit.test_charge_teleport tests.unit.test_basic_enemy tests.integration.test_character_scene tests.integration.test_jump_animation tests.integration.test_dash_animation tests.integration.test_charge_scene tests.integration.test_basic_enemy tests.integration.test_downstrike -q
```

142개가 통과했다. 게임용 시트 로딩, 상태별 모션 선택과 방향, 점프·대시·검격·아래 베기·전하의 직접 영향 범위를 확인했다. (FR-001~FR-004, SC-001~SC-003)

## 실제 SDL 창

```powershell
.\.venv\Scripts\python.exe -B tests/smoke/character_smoke.py --output-dir <임시 경로>
.\.venv\Scripts\python.exe -B -m tests.smoke.combat_reimplementation_smoke --downstrike-only --output-dir <임시 경로>
```

- 캐릭터 검사 통과. 대기 접지, 좌우 이동, 좌측 대시, 지상 공격과 점프를 확인했다.
- 아래 베기 검사 통과. 시작 지점을 적 상단과 판정 도달 거리의 합보다 12월드 단위 높게 조정해 유효 접촉을 재현했다. 실제 화면에서 아래쪽 적의 적중 스파크와 워든의 상승 반동을 확인했다.
- 별도 Python 실행에서 `CharacterScene(power_supply=True)`에 직접 진입했다. 실제 SDL 2픽셀 출력으로 우향 대기, 크기와 접지를 확인했다. 장면 진입을 집중 확인하기 위해 메뉴와 컷신은 생략했다. (FR-001~FR-003, SC-001, SC-002)

## 화면에서 보이는 한계

아래 베기 적중 정지에는 새 시트의 두 번째 프레임을 쓴다. 원본 5프레임 중 검의 위치가 가장 낮은 자세다. 원본에는 발밑으로 길게 뻗는 검이 뚜렷하게 보이지 않아 수직 타격 범위와 화면의 검 궤적에 차이가 있다. 원본과 기존 판정을 유지했다.

## 문서 영향

[아트 기준](../../docs/art-direction.md#게임에서-사용하는-캐릭터-자산), [기술 구조](../../docs/architecture.md), [기본 게임플레이](../../docs/systems/basic-gameplay.md), [진행 상태](../../docs/progress.md), [이전 시트의 출처 안내](../../art/warden-legacy/README.md)를 구현에 대조했다. 게임 의도와 전투·전하의 조작 규칙은 기존 시스템 기준을 적용한다. (SC-DOC)

## 사용자 직접 확인과 검사 범위

사용자 직접 플레이와 조작감 평가는 아직 이루어지지 않았다. 전체 회귀 검사는 요청 범위에 따라 생략했다.

## 교체된 자산 보관

이전 워든 자료 45개를 [보관 폴더](../../art/warden-legacy/README.md)로 옮겼다. 기존 커밋의 Git blob과 대조해 PNG 34개의 바이트가 일치하고, 현재 메타데이터가 지정한 시트 18개가 모두 존재함을 확인했다. 장면 이미지 저장소의 기준 경로를 `assets/`로 옮긴 뒤 다음 훈련장 렌더·자원 해제 검사와 전원 구역 전투 효과 검사 2개가 통과했다.

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.integration.test_character_scene.CharacterSceneTests.test_real_asset_draw_and_fresh_scene_lifetime tests.integration.test_power_supply_flow.PowerSupplyFlowTests.test_busbar_damage_uses_player_spark_once -q
```

## 대시 잔상·부위별 전류 적용 (2026-11-29)

사용자가 최종 두께 보정본의 게임 적용을 요청했다. FR-005/006 및 SC-004 범위로 `DashEffect`, 공통 장면 로더, 지상·공중 앞/뒤 PNG와 재현 생성기를 연결했다. 기존 명세의 이동 거리·시간·충돌·입력은 유지했다. 기존 체크리스트 5항목은 모두 체크된 상태였고 확장 훅 파일은 없었다. 시안 제작 단계의 문서는 추가하지 않았다.

### 자동 검사

- `.local-tools/python/Scripts/python.exe scripts/bake-effects/build-warden-dash.py`: 지상/공중 × 앞/뒤 4시트 생성. 논리 셀 416×160, 기준점 (184,120), 25프레임, 60fps, 표시 배율 2. 마지막 프레임은 빈 프레임이다.
- Pillow 대조: 지상 뒤/앞 시트가 `dash-limb-v7`의 최종 두께 보정 시트와 픽셀 단위로 일치. 총 100셀의 경계 잘림 없음과 마지막 빈 프레임 확인.
- `.venv/Scripts/python.exe -B -m unittest tests.integration.test_dash_animation tests.integration.test_character_scene.CharacterSceneTests.test_real_asset_draw_and_fresh_scene_lifetime -q`: 7개 통과. 지상·공중의 자세/이동 시간, 좌우, 벽, 복귀, 시트 로딩·해제와 앞뒤 시계 확인.
- 피격 정리 단언 추가 후 해당 개별 검사 통과. 벽 정리를 복귀 단계까지 확장한 뒤 `test_dash_from_wall_stops_outward_and_moves_inward`, `test_dash_layers_and_interruption_cleanup` 2개 재검사 통과.
- 기존 검사가 가정하던 공중 공용 `dash` 클립과 275ms 소멸을 새 `dash_air` 및 약417ms 시트 수명으로 수정했다. 이동 200ms와 복귀 약167ms 단언은 유지했다.

### 실제 SDL 화면

`.venv/Scripts/python.exe -B tests/smoke/dash_fx_smoke.py --output-dir art/warden/dash-runtime/sdl` 통과. 실제 창에서 고정 시간 간격으로 입력·게임 갱신·렌더를 수행했다. 지상/공중 좌/우 네 경우, 앞뒤 시계 일치·효과 소멸·장면 종료를 검사하고 16개 화면을 저장했다. 각 경우의 중간 대시 화면 4장을 직접 관찰해 잔상, 이동 방향, 몸 앞뒤 전류와 접지를 확인했다. 초기 시도는 창 생성 직후 포커스 이벤트가 입력을 지워 실패했으며, 입력을 세 번째 갱신에 전달해 재실행했다. 사용자 수동 플레이나 연속 영상의 미술 평가를 대신하지 않는다.

[지상 우향 SDL 화면](../../art/warden/dash-runtime/sdl/ground-1-15.png) · [공중 좌향 SDL 화면](../../art/warden/dash-runtime/sdl/air--1-15.png)

### 문서·범위 대조

아트 기준·진행 상태와 spec/plan/tasks를 갱신했다. 기존 이동 규칙·엔진 구조는 그대로여서 시스템 규칙 문서와 아키텍처는 변경하지 않았다. 생성기는 pixelfx의 원본 번개 렌더러를 사용하고 MIT 라이선스를 배포 자산에 보관한다. 이전 이동 생성기가 새 대시 시트를 덮어쓰지 않도록 대시 출력 호출을 제거했다. 전체 회귀 검사는 요청 범위 밖이다. 사용자 직접 플레이 평가는 남아 있다. 기존 공격 FX·AGENTS와 문서의 선행 사용자 변경은 보존하고 이번 커밋에서 제외한다.
