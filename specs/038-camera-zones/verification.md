# Verification: 내부 샤프트 수직 구도

2026-11-30. FAN BAFFLE에서 위아래 공간이 이어져도 워든이 화면 하단에 놓이는 문제를 수정했다. 이전 출구 경계 감사와 화면 근거는 `c7e003b`의 이 문서 및 `docs/figures/exit-boundaries/`에 보존한다. 최신 main `b199fce`를 fast-forward한 상태에서 작업했다.

## 원인과 결과

내부 카메라 영역이 높이 724인 반면 시야는 720이어서, 실제 방 공극이 이어져도 Y 추적이 거의 고정됐다. FAN BAFFLE의 feet=-520 발판은 워든 중심이 화면 높이 84.5%, feet=-68 발판은 88.3%였다. 수정 후 둘 다 50%이며 TRANSFORMER WINDOW의 내부 발판도 따라간다. [전후 화면](../../docs/figures/vertical-framing/before-after.jpg).

여러 영역으로 나뉜 방의 실제 공극을 x별 수직 단면으로 합쳐 Y 제한을 완화한다. 분리된 층은 합치지 않고 단면 옆·끝에서는 연속적으로 기존 제한으로 돌아간다. 실제 개구 폭의 수직 출구 고정 여백도 단면에 포함한다. 수평 경계·즉시 방 전환·물리·아트 데이터는 유지한다. FR-009의 내부 구도와 FR-004의 방 전환을 함께 확인했다.

## 자동 검사

게임 Python `D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest <아래 선택 목록> -q`: **11개, 3.853초, OK**.

```text
tests.unit.test_room_camera.RoomCameraTests.test_vertical_follow_respects_the_gap_between_stacked_halls
tests.unit.test_room_camera.RoomCameraTests.test_zone_binds_only_the_openings_on_its_own_wall
tests.integration.test_camera_zones.CameraZoneTests.test_internal_shaft_platforms_follow_the_actor_through_zone_seams
tests.integration.test_camera_zones.CameraZoneTests.test_needle_step_does_not_jump_to_an_adjacent_shaft_target
tests.integration.test_camera_zones.CameraZoneTests.test_every_power_passage_has_a_continuous_approach_target
tests.integration.test_camera_zones.CameraZoneTests.test_falling_through_power_shaft_uses_gravity_and_stays_in_view
tests.integration.test_camera_zones.CameraZoneTests.test_jump_across_a_footprint_height_keeps_the_horizontal_camera
tests.integration.test_camera_zones.CameraZoneTests.test_intake_exit_approach_does_not_extend_the_camera_boundary
tests.integration.test_camera_zones.CameraZoneTests.test_continuous_horizontal_passage_round_trip_has_no_world_coordinate_jump
tests.integration.test_camera_zones.CameraZoneTests.test_running_jump_does_not_change_the_doorway_target_abruptly
tests.integration.test_camera_zones.CameraZoneTests.test_narrower_viewport_keeps_player_visible_at_power_passage
```

내부 발판 5곳의 회귀는 원래 카메라에서 실패하고 수정 후 통과했다. 중간 구현에서 needle의 단면 경계를 넘으면 목표가 136 뛰는 것을 발견해 단면 끝의 깊이 제한을 추가하고 영구 검사에 넣었다. 9방 단면의 각 높이·x 7단위 간격·같은 영역을 유지한 상하 0.1 표본 7,524쌍에서 목표 Y 차이는 최대 0.2였다. 출구 50방향의 접근 연속성, 벽 점프의 수평 고정, 방 컷과 창 축소도 통과했다.

## 실제 화면 감사

다음 명령은 위 게임 Python의 `-B -m` 뒤에 실행했다. 실제 SDL Windows 창을 만들고 게임의 `CameraRig`로 지정 접지점을 배치해 캡처한다. 시작점부터 걸어간 검사는 아니다.

```text
tests.smoke.vertical_framing_smoke --output-dir tmp/camera-zones/vertical-before
tests.smoke.vertical_framing_smoke --output-dir tmp/camera-zones/vertical-final --reference-dir tmp/camera-zones/vertical-before
tests.smoke.vertical_framing_smoke --output-dir tmp/camera-zones/vertical-extra --reference-dir tmp/camera-zones/vertical-extra-reference --areas power
```

39실·1280×720/1024×720에서 각각 1,706개 접지 표본을 계산했다. 같은 좌표의 수정 전후 화면은 각 단계 119+112=231장이다. 최대·최소·중앙 구도와 FAN BAFFLE의 각 발판 높이를 골라 전후 시트를 직접 관찰했다. 최종 추가 변경점인 rift 우측 출구와 crown 하단 개구 주변 20장도 직접 확인했다. [화면 목록](../../docs/figures/vertical-framing/index.html) · [계산 요약](../../docs/figures/vertical-framing/audit-summary.json).

rift·core·catch·braid·kiln·balcony·needle·pocket·crown에서 보정이 적용됐다. 출력부·냉각부·대기전원부의 같은 표본 구도는 변하지 않았다. 실제 방 바닥·출구에 있는 core/kiln/crown/spindle/earth의 하단 구도는 단순히 중앙으로 강제 이동하지 않았다. crown 추가 표본은 기존 약90%에서 82~83%로 이동하며 실제 바닥·벽이 유지된다.

## 실제 입력과 연속 동작

```text
tests.smoke.camera_smoke --output-dir tmp/camera-zones/shaft-final --case rift-shaft-jump --case rift-upper-drop --case rift-lower-drop --case power-vertical --case power-up
```

두 창 크기 **10시나리오·503프레임 통과**. 실제 SDL 입력으로 FAN BAFFLE 제자리 점프와 상·하 발판 낙하 후 착지, 중력으로 INPUT CAPACITOR 하행 전환, CHASSIS EARTH에서 점프로 SWITCHING HEATSINK 상행 전환을 확인했다. 상행은 전환 직후까지만 검사하며 전체 등반·도착 착지는 포함하지 않는다. 시작 위치는 지정했다.

샤프트 제자리 점프의 수평 카메라 변화는 0, 모든 장면의 배우 화면 여백은 양수, 방 안의 최대 프레임 이동은 16.15였다. 방 전환은 목적지 목표로 즉시 배치되고 추적 속도가 초기화됐다. [연속 화면 표본](../../docs/figures/vertical-framing/motion.jpg) · [실행 수치](../../docs/figures/vertical-framing/motion-summary.json).

## 실패·범위·문서

최신 main의 적 크기·피격 밀침 때문에 기존 벽 점프 검사가 원래 카메라에서도 실패했다. 해당 카메라 검사와 샤프트 입력 검사에서 적을 제거해 피격을 분리했다. 게임의 적·전투 코드는 변경하지 않았다.

추가로 실행한 카메라 통합 모듈의 기존 `test_winding_contact_reframes_the_distant_destination_before_draw`는 intake-tap→roof-tap에서 두 크기 모두 실패했다. 원래 카메라에서도 목적지 중심 (-1340,805.5)의 몸통이 고정 지형 (-1530,764,-1340,890)과 겹쳐 `can_place_center=False`였다. 카메라 변경과 독립적인 기존 배치 문제이며 당시 통과 수에 포함하지 않았다. 후속 사용자 요청으로 접점 이동 기능 전체를 제거하여 해당 목적지와 검사는 더 이상 사용하지 않는다.

전체 회귀·전체 탐험·사용자 직접 조작감 평가는 실행하지 않았다. 지정 위치 화면·자동 입력·사용자 직접 확인을 구분한다. architecture·progress와 038 spec·plan·tasks를 갱신했으며 README·아트·의존성은 수정하지 않았다. 관련 변경·화면 근거를 로컬 커밋한다.

## 고정 권선 접점 이동 제거

2026-11-30 사용자 요청으로 FR-010 적용. 세 쌍의 conduit 배치와 생성 원본, W 순간이동·표시·안내, 해당 이동 전용 카메라 초기화를 제거했다. 코어 획득 안내는 공중 점프만 안내한다. 기존 목적지 지형 겹침은 이동 기능과 목적지 데이터가 제거되어 더 이상 적용되지 않는다. 보조 권선의 추가 점프·전하 클릭 이동·접지·클램프·선택 보상은 유지한다.

게임 Python `D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B -m unittest` 뒤에 아래 목록 실행: **22개, 9.074초, OK**.

```text
tests.integration.test_power_supply_flow
tests.integration.test_camera_zones
tests.integration.test_charge_scene.ChargeSceneTests.test_power_room_change_discards_skill_charges_and_keeps_cooldown
tests.integration.test_charge_scene.ChargeSceneTests.test_skill_cast_preserves_air_action_and_each_charge_is_spent_once
tests.integration.test_downstrike.DownstrikeTests.test_strike_restores_one_use_of_the_winding_core
```

실제 Windows SDL 1280×720에서 `D:/GitHub/circuit-warden/.venv/Scripts/python.exe -B art/verify-winding-removal/verify.py`를 실행했다. 여섯 기존 접점 위치에 지정 배치해 실제 W 입력 직전/직후 좌표·방 동일, 이동 안내 없음, 보조 권선 W 획득·Space 추가 공중 점프·좌클릭 전하 도착·Tab 지도 표시를 확인했다. 전투와 분리하기 위해 적을 제거했으며 시작점부터 탐험한 검사는 아니다. 화면 10장을 직접 관찰했다. [화면 모음](../../docs/figures/winding-removal/overview.jpg). 검증 도구는 출력 경로를 인자로 받도록 `tests.smoke.winding_removal_smoke --output-dir <경로>`에 보존했다.

맵과 배치 생성 원본의 남은 상호작용 5개 ID 일치, conduit와 연결 목적지 부재를 확인했다. 최초 확인 명령에서 JSON 키를 stations로 잘못 지정해 실패했고 실제 interactions 키로 정정하여 통과했다. 접점 전용 PNG는 기존 아트 기록으로 남지만 게임에서 로드·표시하지 않는다.

추가로 실행한 관련 3모듈 45검사 중 43개 통과, 훈련장 `test_link_endpoints_same_position_and_rapid_chain_lifetime`와 `test_real_art_shared_phase_draw_and_cleanup` 2개 실패였다. 변경 전 `58c401d`의 scene 코드를 메모리에 로드해 같은 실패(연쇄 이동 visual_center의 Y 차이, SDL_UpdateTexture mock 기대)를 재현했다. 이번 제거의 필수 표적 검사와 독립적인 기존 문제로 남긴다. 전체 탐험 smoke는 완료하지 않았고 통과로 세지 않는다. 기존 탐험 도구에서 제거된 접점 사용 구간은 정리했으며 접지 이후 출력 필터의 지정 위치에서 지도·보스·출력을 검사하는 분할 검사임을 명시했다. 전체 회귀와 사용자 직접 플레이 평가는 실행하지 않았다.

현재 게임 설계·방 배치·기본 조작·기술 구조·진행 상태와 038 spec/plan/tasks를 동기화했다. 기존 감사의 접점 설명도 현재 기준으로 정리했다. README·게임 의존성·다른 이동 규칙은 변경하지 않았으며 관련 변경과 화면 근거를 로컬 커밋한다.
