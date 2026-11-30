# 기술 구조

## 레벨 기믹 교체

`level_gimmicks.py`는 접점 주기·실장 좌표·검격 접촉·개별 핀 접촉을 정의하고 `gimmick_art.py`는 같은 상태를 그린다. PowerSupplyMap은 접점 위상과 접지 해제를 소유하고 GameplayLevel은 기존 Charge로 잔류전하를 생성·소비·정리한다. RegionMap은 S02 반발과 S04·S07·S08의 방별 핀 접촉을 갱신한다. S06의 헐거운 기판 상태와 자산은 제거하고 일반 고정 지형으로 통행을 유지한다. 횡풍·절연 덮개·고장 팬·앞쪽 추락사 전용 상태/렌더와 자산은 폐기했다. C07은 일반 교전과 출구 연결 공간이다. [규칙](systems/level-gimmicks.md) · [작업](../specs/046-gimmick-level-design/plan.md).

상태: **실행 기반·P1~P5 프레임워크·스프라이트·캐릭터 표시와 이동 검사 main 통합 / 자동·실제 SDL 검증 근거 보존 / 캐릭터 사용자 직접 품질 미확인**

2026-11-08 사용자가 명세·계획 시각화 검토 후 계획을 승인했다. 당시 기본 실행 기반의 실제 키 조작은 사용자가 정상 확인했고 자동 검사 및 창 검사도 통과했다. 현재 캐릭터 검사의 사용자 직접 조작·품질 평가는 별도 미확인이다.

## 범위와 환경

현재 구현은 창·게임 루프·입력 전달·장면 전환, P1~P5 게임프레임워크, 스프라이트 실행, 캐릭터 이동·전투와 2D 콜리전을 포함한다. Python 3.14 + Pico2D 1.5.1, 게임 환경은 .venv/, 의존성은 requirements.txt다. 게임프레임워크 구현은 2026-11-10 요청으로 승인됐다. P1 객체·레벨·규칙과 P2 출력 기반의 검증 커밋을 통합했으며 P3 월드 렌더링을 구현·검증했다. P4 독립 UI와 P5 공동 수명·갱신·렌더·통합 화면도 구현·검증했다. 상세 기술 선택은 사용자 게임 정책 확정과 구분한다.

## 코드 폴더 구조

워든 전기 베기는 `assets/warden-fx/electric-crescent.json`·`electric-down.json`의 Aseprite 좌표·피벗으로 읽는다. 효과의 준비·전개·소멸 구간만 기존 공격 시간에 매핑하고 `Character._draw`에서 공격 경과 시간으로 샘플링한다. 별도 수명이나 게임 규칙 변경 없이 상태 종료·취소와 함께 표시가 끝난다. 기존 아래 베기 적중 프레임는 최초 완전 원호를 표시한다. 텍스처는 기존 `ImageStore`가 공유·해제한다.

`LevelPits`는 `assets/levels/pits.json`의 방별 열린 구간·위험 깊이·양쪽 안전 발 위치를 읽는다. 실제 접지와 몸 전체의 안전 여유를 확인한 뒤 접근 쪽을 기억한다. 물리 갱신 후 낙하를 해결하고 해당 substep의 전투 스윕을 건너뛰어 복귀 변위를 공격으로 처리하지 않는다. `Character.recover_from_fall`은 전투 무적과 별개로 피해 한 번을 적용하고 생존하면 이동·공격·대시·밀림·예약 전하를 정리한 후 복귀한다. 적 상태와 진행·잠금은 유지하며 피트 상태는 방 진입·메뉴 재시작에서 초기화한다. 복귀 serial 변경은 카메라를 안전 위치에 다시 맞춘다. 실제 위험 규칙은 [방별 기준](level-room-layouts.md#낭떠러지와-안전-복귀)을 따른다.

왼쪽 클릭의 월드 좌표는 `GameplayMode`에서 전하 선택을 먼저 검사한 뒤 `Character.control`에 전달한다. 캐릭터 중심의 좌우와 아래 우세 여부를 입력 순간 저장해 선입력 실행에서도 유지한다. 키보드 J는 기존 이동 방향을 사용한다. 공격 시작 콜백은 `ImpactShake`의 약한 반응을 실행하며 월드 그리기에서만 카메라를 흔든다.

기술 전하는 `GameplayLevel.skill_charges`가 소유하며 환경 전하 뒤에 추가한다. 현재 활성 기준점 주변의 후보를 화면·방·거리·도착점·전하 외곽 충돌로 검사하고, 상단·전방의 첫 지점 이후 같은 높이 우선순위에서 서로 떨어진 후보를 고른다. 기존 기술 전하도 점유 공간으로 검사하며 도착 발밑 여유를 확보한다. 탐욕 선택으로 세 자리를 확보하지 못하면 유효한 세 점 조합을 다시 찾는다. 충돌 검사는 후보 순위대로 필요할 때 수행한다. 소비·수명 만료·사망·방 이탈·퇴장·재시작은 같은 제거 경로에서 목록과 순간이동 예약을 정리한다. 생성 성공 시에만 새 전하를 추가하고 `cast_charges` 한 칸을 소비한다. `_cast_lifetimes`는 전하별 남은 수명을 보관하며 같은 제거 경로에서 정리한다. `_cast_cooldown`은 다음 재고 한 칸 회복까지의 시간이며 추가 시전으로 재시작하지 않는다. `ServiceRun.leave/restore`가 레벨의 체력·재고·회복 시간을 장면 왕복에 전달한다.

`game/gameplay_hud.py`는 배터리·권선·접점·소켓·복귀 배선을 정수 픽셀 좌표로 그린다. 공통 `CharacterScene.draw`에서 비네팅 다음, 일시정지 메뉴 전에 출력하며 지도·오프닝에서는 숨긴다. 출력 높이에 맞춘 정수 배율과 좌상단 여백을 사용해 1280×720·1024×720에서 동일한 2배 픽셀 크기를 유지한다. 하단의 상시 구역명·TAB MAP 안내는 표시하지 않는다. 상호작용·사망·진행 알림 및 Tab 지도 기능은 유지한다.

HUD 효과는 장면의 현재 체력·재고와 다음 한 칸까지의 회복 시간을 읽는다. 상태 변화로 줄어든 권선과 사용·회복된 배터리 층의 일회 효과를 시작하고, 회복 시간은 충전 중인 다음 층의 진행으로 표시한다. 장면의 플레이 갱신과 함께 효과 시간이 흐르므로 메뉴 일시정지 중에는 고정되며, 메뉴 재시작은 새 플레이 상태를 기준으로 효과를 초기화한다.

일반 적과 보스의 현재 배치는 `assets/levels/encounters.json`이 소유한다. 주 변환부는 방별 월드 좌표를 `PowerSupplyMap.enemy_spawns`로 모으고, 후반은 `RegionLevel`이 현재 방의 개체만 생성한다. 방을 나갈 때 체력을 저장하고 개체·탄환을 제거하며 재진입 시 원점과 새 예고로 복구한다. `ServiceRun.region_enemy_hp`·`standby_enemy_hp`는 장면 왕복의 상태를 보존한다. 배치 생성기는 방별 역할·선호 위치를 실제 지형·안전 구간과 대조해 정적 JSON을 만든다. 게임 실행 중 임의 스폰을 생성하지 않는다.

`PassageArt`는 현재 방의 수평·수직 출구와 장면 출입구 안쪽에 빛을 합성한다. 열린 통로는 옅은 청백색, 잠긴 통로는 낮은 앰버색이며 실제 바닥 반사를 따로 표시한다. 점프 물리와 출구 판정은 바꾸지 않는다. 도약형은 지형 스윕과 중력으로 이동하고 사격형은 별도 탄환 스윕을 기존 전투 판정에 전달한다.

`GameplayLevel`은 `PowerSupplyMap.enemy_spawns`의 월드 좌표로 개체를 만들며 종류별 클립을 공유한다. 여러 적은 검격 ID와 적 공격의 접촉 ID를 각자 저장한다. 콘덴서의 방전은 몸통과 별도 범위로 같은 시간 구간을 스윕한다. 수평 검격 후보를 접촉 시간순으로 적용하며 앞선 처치·반동으로 무효가 된 공격 경로를 피해 우선순위와 뒤쪽 몸통 접촉에서 제외한다. 남은 후보에서 가장 이른 유효 피해를 한 번 적용한다. 모든 적 몸통은 상태와 무관한 피해 후보이며 보호 만료 시점으로 스윕 시작을 잘라 지속 접촉을 다시 검사한다. 몸통 분리·상단 튕김은 적용하지 않는다. 메뉴 재시작은 씬을 유지한 채 적을 새로 등록한다. [적 전투](systems/basic-enemy.md).

적의 스윕 기록은 시간 구간, 시작 위치 (x,y), 변위 (dx,dy), 유효 공격 ID를 전달한다. 검과 몸통 접촉은 같은 구간에서 워든과 적의 두 축 상대 이동으로 계산한다. 전원 조립체의 케이블·전기탄·착지 충격은 별도 공격 스윕을 기록하고 각 실제 접점에 피격 효과를 낸다. 치명타로 개체가 제거되면 `PowerSupplyMap`이 출구 셔터의 충돌·순간이동 제한·표시를 같은 상태로 갱신한다.

2026-11-11 승인된 책임 경계에 따라 게임의 조작 API는 game_framework, 창·루프·SDL 실행은 engine 패키지에 둔다. engine은 game_framework·game·tests를 import하지 않는다. 기존 `from engine import Engine, Scene`과 `from game_framework import ...` 공개 이름·동작은 유지한다.

| 경로 | 책임 |
|---|---|
| `engine/__init__.py` | Engine·Scene·기존 상수·poll_events 공개 import |
| `engine/loop.py` | Engine 실행·장면 전환·종료·시간 제한 |
| `engine/scene.py` | Scene 콜백 계약 |
| `engine/display.py` | 창·출력 조회·전체화면·입력 좌표 변환. Display는 Engine 상태를 사용하는 내부 기반 클래스 |
| `engine/events.py` | 원본 SDL 이벤트 보존과 입력 수집 |
| `engine/rendering/renderer.py` | 수집된 중립 목록의 안정 정렬·그리기 실행 |
| `engine/rendering/drawing.py` | 출력 픽셀/texture SDL 그리기와 공유 상태 복원 |
| `game_framework/__init__.py` | 공개 게임 API 재노출 |
| `game_framework/world.py` | GameObject·GameMode·Level 수명과 전달 |
| `game_framework/collision.py` | 로컬 AABB·레이어 응답·연속 접촉 계산 |
| `game_framework/transforms.py` | WorldTransform·UITransform 게임 좌표 변환 |
| `game_framework/ui.py` | UIElement·Canvas 트리 소유와 업데이트, 렌더링과 입력의 공통 순회 |
| `game_framework/widgets.py` | Label·Button·ButtonInput의 텍스트와 버튼 상호작용 |
| `game_framework/rendering.py` | RenderItem·Renderer의 소유 모델 수집·가드·월드/UI 두 패스 |
| `game_framework/drawing.py` | 게임용 draw_rect/draw_image 값 검사·좌표 투영 후 엔진 호출 |
| `game_framework/level_scene.py` | LevelScene의 엔진·레벨·Canvas 연결 |
| `game_framework/_validation.py` | 게임 API 공유 값 검사 |
| `game_framework/core.py`, `scene.py` | 직전 패키지 import 경로의 재노출 호환 |
| `tests/fixtures/framework_scenes.py` | 회귀 검사 전용 월드·UI·통합 장면 |
| `main.py`, `game/` | 게임 진입·캐릭터 상태·레벨/장면 구현 |
| `game/title.py` | 타이틀·공유 화면 설정, 화면 모드와 게임 시작 |
| `game/pause_menu.py` | 일시정지 메뉴와 설정·재시작·메인화면 선택 |
| `game/story_intro.py` | 기판 상태등 점등, PSU 인렛 근접 스파크, 바닥 방전·워든 착지와 조작 인계 |
| `game/power_supply_map.py` | 전원 구역 지형·배치·원경, 방전과 출력 상태 |
| `assets/ui/` | 타이틀과 컷신에서 사용하는 Barlow Condensed 글꼴 · [라이선스](../licenses/barlow-OFL.txt) |
| `game/training_map.py` | 훈련장 지형 충돌과 월드 표시 |
| `tests/unit/`, `tests/integration/`, `tests/smoke/` | 모의 단위 검사·조합/실제 SDL 소프트웨어 검사·별도 실제 창 검사 |

게임 Renderer는 지연 render_items 순회·UI 트리 수집·수명 잠금·실패 시 목록 해제를 소유한다. engine의 execute는 게임 타입 없이 준비된 목록과 그리기 콜백을 받으며 참조를 저장하지 않는다. drawing API는 검증된 출력 사각형/texture만 SDL backend로 전달한다. 내부 모듈은 담당 모듈을 직접 import하고 패키지 루트를 거치지 않는다. world에는 SDL 의존이 없지만 공개 루트 import는 기존처럼 Pico2D를 로드한다.

전원 구역은 13800×3688 월드를 사용한다. 방마다 공극을 덮는 사각형들의 합집합으로 소속 판정을 한다. 카메라는 충돌 단면과 분리한 제한 영역을 사용하며, 꺾인 방의 겹치는 영역에서는 현재 영역을 유지해 작은 높이 변화에 화면이 재고정되지 않게 한다. 문에는 실제로 이웃하는 두 면의 축·좌표·개방 범위가 있다. Tab 지도는 같은 공극과 외곽을 그린다. 반복 KEYDOWN을 거르는 엔진 입력을 받아 새 KEYDOWN마다 표시를 반전하며 KEYUP은 표시를 유지한다. 접지·보스·클램프의 상태는 각각 자기 셔터를 갱신한다. [전원 지형과 진행 데이터](../assets/levels/power-supply/map.json)

게임 장면의 방 전환에서는 목적지 방 화면으로 즉시 전환한다. 주 변환부의 플레이어 월드 좌표와 물리는 유지하지만 카메라 중심은 새 방의 제한 영역에 즉시 배치하고 추적 속도를 초기화한다. 주 변환부의 각 카메라 영역에는 같은 벽·개구 범위에 실제로 맞닿은 출구만 고정 경계로 연결한다. FAN INTAKE를 포함해 접근 거리로 경계를 확장하지 않는다. 영역 선택용 범위와 출력용 범위는 분리한다. 수직 출구는 전환선 바깥 64 단위의 고정 여백을 두어 머리와 발을 유지하고, 화면보다 낮은 영역은 한쪽 수직 출구의 끝을 고정한 채 남는 높이를 반대쪽에 둔다. 방 내부에서는 `camera-zones.json`의 겹치는 영역과 48 단위 이탈 여유가 선택 떨림을 막고, 여러 층에 서비스 출구가 있는 방에서는 마지막 접지 높이에 가까운 출구를 사용해 점프 중 경계가 풀리지 않게 한다. 별도 좌표계를 쓰는 출력부·냉각부는 반대쪽 도착 입구로 전환하고 접지·목적지 외곽 제한을 유지한다. 대기전원·주 변환부·출력부 사이 장면 교체는 `ServiceRun.screen_feet_y`로 viewport 기준 발 높이 비율을 전달한다. 도착 통로 보호가 즉시 역전환을 막는다.

환경·적·전하는 현재 방만 표시한다. 이웃 방 패널을 합성하지 않으므로 방 전환 도중 벽이 나타나거나 사라지는 중간 화면을 만들지 않는다. 적 행동과 전하 활성 조건은 기존 방 규칙을 유지한다.

월드/UI/통합 예제는 작은 검사용 Block·패널을 공유하므로 tests/fixtures/framework_scenes.py에 묶어 중복을 피한다. 새로운 게임 동작·의존성·관리자 계층은 추가하지 않았다.

## 실행과 장면 계약

- engine/loop.py의 Engine.run(initial_scene)이 창 수명과 루프를 소유한다. main.py는 game.scene.main을 호출하는 게임 진입점이다. Pico2D가 전역 창 하나를 사용하므로 동시 엔진 실행은 지원하지 않는다.
- Scene의 enter(engine), handle_event(event), update(dt), draw(), exit()가 연결 지점이다. 기본 메서드는 아무 동작도 하지 않는다. 필요한 메서드만 재정의한다.
- 활성 장면 하나만 실행한다. 입력 묶음 → update → clear/draw/present → 전환 → 남은 시간 대기 순서다.
- Engine.change_scene(scene)은 요청만 저장한다. 같은 프레임의 마지막 요청을 프레임 끝에 적용하고 이전 exit → 새 enter 순서로 호출한다. 새 장면의 첫 갱신은 다음 프레임이다. 전환 콜백이 만든 후속 요청은 다음 경계까지 보류한다.
- Engine.stop()과 창 닫기는 종료를 요청한다. Escape는 장면의 `handle_escape()`가 True를 반환하면 장면에서 소비한다. 타이틀 설정은 메뉴로 돌아가고 플레이·오프닝은 일시정지 메뉴를 연다. `PowerOpening`은 같은 기판 구도의 점등 전후 이미지를 합성하고, 기존 `power_entry`에 배치한 인렛 단자의 근접 화면에서 아래 바닥까지 카메라를 이동시킨다. 착지부터 기존 플레이 카메라를 사용한다. 조작 인계와 메뉴 재시작은 `CharacterScene`의 기존 경로를 사용한다. 엔진 종료 이후 나머지 이벤트·갱신·그리기·전환은 생략한다. 퇴장에서 종료하면 새 장면에 진입하지 않는다.
- 입력은 프로젝트 poll_events가 보존한 Pico2D 형식 이벤트를 좌표 변환 없이 전달한다. 마우스 이벤트 좌표는 좌상단, 그리기 좌표는 좌하단 원점이다. 기존 Pico2D와 같은 반복 키 필터를 유지한다.
- 진입한 장면(진입 시도 중 실패 포함)은 퇴장을 한 번 시도한다. 퇴장 실패를 재시도하지 않는다. 장면 정리 실패와 무관하게 창 정리를 시도하며 예외를 숨기지 않는다. 중첩 예외는 Python 예외 연결로 원인을 보존한다.
- 창 생성 후 실제 window/renderer 포인터를 확인한다. Pico2D의 불완전한 실패 처리를 보완하기 위해 구현 모듈을 직접 참조한다. 생성 시작 전에 두 핸들을 None으로 초기화해 부분 실패도 close_canvas로 정리할 수 있게 한다.
- 같은 엔진의 실행 중 재실행은 거부한다. 엔진 인스턴스 간 동시 실행도 모듈 상태로 거부한다. 종료 후 재실행은 가능하다.

## 환경 레이어 출력

[방 단위 암부](../game/environment_silhouette.py)는 논리 지형의 합집합과 케이스 개구부로부터 연속 거리장을 만들고 넓은 범위로 평균해 비대칭 곡선으로 연결한다. 메시를 월드 좌표로 캐시하므로 카메라 이동이나 에셋 조각 경계에서 패턴이 다시 시작하지 않는다. 합성은 열린 통로를 정확하게 제외하고 불투명 몸체 위에서만 수행한다. 실제 접촉면의 얇은 금속과 먼지는 보존한다. 냉각핀 협곡은 고유한 압출 구조를 유지한다.

충돌은 원래 논리 지형을 사용하며 장식 곡선으로 잘게 나누지 않는다. 충돌 후보는 이동 전체를 감싸는 영역으로 먼저 거르고 접촉 오차를 포함한다. 전원 구역의 지형과 외측 케이스는 같은 재질로 채우며 얇은 림에 별도 검은 사각형을 덧칠하지 않는다. 상면은 금속 시작 UV에 맞추고 먼지는 착지선 위에 배치한다.

네 플레이 장면은 창의 화면비를 유지한 360행 월드 타깃을 공유한다. 1280×720에서는 640×360, 1024×720에서는 512×360으로 렌더링한 뒤 최근접 보간으로 확대한다. HUD는 최종 창 좌표로 출력한다. [공통 월드 출력](../game/scene.py) · [바닥·천장의 노출 단면](../game/environment_edges.py)

환경은 원경·중경·근경·지지판·전경·충돌 지형 순서로 그린다. 전경 케이블 끝은 지형 단면에 가려진다. 중경 합성 뒤 1.6, 지지판 합성 뒤 1.1의 반경에 변환 배율을 적용해 배경을 흐린다. 이동면과 배우는 그 뒤에 그린다. 흡기 팬은 중경 좌표와 순서 −8을 사용해 두 초점 처리 앞에서 회전한다. 맵은 프레임 사각형과 회전자 지름을 지정하고 이동 레일과 지지대는 충돌면과 같은 속도로 움직인다. [환경 렌더러와 층별 시차](../game/layered_environment.py) · [방별 단면 배치](../game/environment_compositions.py) · [발판 체결](../game/environment_platforms.py)

배경의 공기색과 초점 처리는 같은 크기의 임시 텍스처를 재사용한다. 렌더러가 사용자 정의 혼합을 지원하면 SDL에서 색을 합성하고, 지원하지 않으면 소프트웨어 경로가 투명도를 보존해 합성한다. 출력 크기가 바뀌면 텍스처를 교체하고 맵을 닫을 때 해제한다. [배경 합성](../game/environment_atmosphere.py)

타이틀의 New Game에서 전원 주 변환부로 들어간다. 흡기 옆은 대기전원부, 모듈러 소켓 안쪽은 2차측 출력부, 하니스 끝은 방열·배기부와 보행 통로로 이어진다. 내부 호환 진입 옵션은 각각 `--training`, `--area storage`, `--area cooling`이다. 두 출입점은 목적지, 발 위치, 진입 방향을 공유하고 장면 교체 때 플레이어 상태를 넘긴다. [통로와 장면 간 상태](../game/service_passage.py) · [방별 지형과 출구](../game/region_rooms.py)

## 2D 콜리전

- `GameObject.colliders`에 로컬 AABB `Collider`를 둔다. 기본값은 빈 튜플이다. `collision_position`은 월드 기준점이며 기본값은 원점이다. 움직이는 객체는 자신의 좌표를 반환한다. 사각형 순서는 `(left, bottom, right, top)`이다. 바닥처럼 정적인 영역에는 무한 경계를 쓸 수 있다.
- 각 콜라이더는 레이어와 `blocks`·`overlaps` 대상 레이어를 정의한다. 어느 쪽이든 상대를 무시하면 Ignore, 양쪽이 Block이면 Block, 그 외 허용 관계는 Overlap이다.
- `Level.blocking_contact(owner, collider, movement)`는 등록된 다른 객체 중 첫 블로킹 접촉 비율을 반환한다. 호출자가 이동량에 이 비율을 곱해 위치를 적용한다. 접선 이동과 이탈은 허용되며, 캐릭터는 수평·수직 축을 각각 검사한다. 블로킹 스윕은 겹치지 않는 위치에서 시작하며, 배치·순간이동은 `Level.collision_overlaps(..., response=CollisionResponse.BLOCK)`으로 도착점을 검사할 수 있다.
- `Level.collision_overlaps`는 현재 또는 지정 위치의 양의 면적 겹침을 조회한다. `Collider.overlap_contact`는 이동 시작점·상대 이동량·시간 구간을 받아 처음 겹치는 시점을 반환한다. 활성 검은 공격 스냅샷으로만 조회한다. 워든과 적의 몸통은 게임 계층에서 상대 이동을 스윕해 보호 시간에 따른 접촉 피해를 판정한다. 적의 몸통과 지형은 워든의 순간이동 도착점 검사에 포함한다.
- 현재 후보 탐색은 레벨의 등록 객체를 순회한다. 충돌 응답은 키네마틱 이동 및 명시적 조회를 기준으로 한다. 검과 돌진의 이동 근사에는 기존 전투 판정 방식이 적용된다. [검증](../specs/016-collision/verification.md).

## 기술 검증 기본값

아래 값은 게임 설계가 아닌 현재 엔진 검사 기본값의 단일 문서 기준이다.

| 항목 | 값 | 이유 |
|---|---|---|
| 창 | 800 × 600 | Pico2D 기본 크기 |
| 반복 상한 목표 | 60 FPS | 과도한 CPU 사용 방지; 성능 보증 아님 |
| 갱신 시간 | 단조 시계의 초 단위 dt, 최대 0.1초 | 장시간 멈춤 후 큰 점프 방지 |
| 첫 갱신·전환 직후 갱신 | dt = 0 | 창/장면 준비 시간을 시뮬레이션에서 제외 |
| 게임 입력 | A/D·좌우 방향키: 이동, F6: 창 크기, F11: 전체화면, Esc: 일시정지 메뉴 | 현재 캐릭터 검사 기본값 |

초기 사각형 검사 화면은 폐기했다. 시간·장면 전환·입력 전달 계약은 엔진 회귀 검사로, 실제 캐릭터 출력·이동은 game과 캐릭터 smoke로 확인한다. 회귀 검사 선택은 [tests 안내](../tests/README.md)를 따른다.

## 테스트와 도구 분리

표준 unittest와 unittest.mock으로 외부 창 호출과 시계를 대체해 순서·종료·오류·시간 제한을 검사한다. 실제 Pico2D 창 검사는 별도로 수행하며 플레이 품질 판단을 대신하지 않는다. 명령은 README와 활성 기능 quickstart를 참조한다.

도구는 .local-tools/python/, 게임 실행·테스트는 .venv/Scripts/python.exe를 사용한다. [tooling](tooling.md)과 [기능 명세](../specs/001-engine-foundation/spec.md)를 참조한다.

<a id="게임프레임워크-계약-제안-미구현"></a>

## 게임프레임워크 계약과 구현 상태

사용자의 Level·Canvas·Renderer 자료 구조 구체화 요청에 대한 기술 제안이다. 상세 게임 정책의 최종 확정과 구현 허가는 구분한다. 2026-11-10 구현 지시에 따라 P1을 구현·검증했다. [명세](../specs/008-game-framework/spec.md), [계획](../specs/008-game-framework/plan.md), [공식 엔진 조사](../specs/008-game-framework/research.md#엔진-내부-자료-구조-조사)를 함께 본다. Renderer는 사용자 지정 이름이며 UIElement 등 상세 이름은 제안이다. 기존 engine.Scene을 잇는 LevelScene 이름은 유지하고 별도 GameScene 이름 변경은 하지 않는다.

### 계획별 도입 범위

[분리 계획](../specs/008-game-framework/plan.md)은 P1 게임 객체·규칙 → P2 창·출력 → P3 월드 렌더링 → P4 Canvas UI → P5 통합으로 구성한다. P1/P2는 논리적으로 독립이며 P3 이후는 선행 계약을 사용한다. 아래는 최종 목표 설계의 제안으로, P1에서 Canvas/Renderer/가변 출력을 함께 구현하라는 뜻이 아니다. 모든 계획의 구현 지시는 받았으며 이 작업트리에 P1/P2 검증 커밋을 통합했다. P3 월드·P4 독립 UI·P5 결합을 구현·자동/실제 SDL 검증했다. 당시 P3→P4→P5는 같은 feature/world-rendering 브랜치와 작업트리를 순차 재사용했으며 결과는 현재 main에 포함돼 있다. 각 계획의 완료 상태와 전체 완료 상태는 구분한다.

### 책임과 소유

P5 공동 수명·갱신 연결을 구현하고 자동 검사했다. `LevelScene(level, canvas=None, camera_center=(0,0), view_height=10)`은 Canvas를 선택적으로 소유하며 기존 월드 전용 호출을 유지한다. 진입 시 Level 열기와 UI 변환 준비를 수행하고 어느 쪽 실패에도 양쪽 정리를 시도한다. exit는 Level→Canvas 순으로 모든 정리를 시도하고 복수 오류를 BaseExceptionGroup으로 보존하며 렌더 목록·engine 참조를 해제한다. 닫힌 Canvas를 재사용하는 대신 다음 화면에서 새 Canvas를 만든다.

통합 update는 Level 등록순 tuple과 Canvas 전체 등록순 DFS tuple을 모든 콜백 전에 취득하고 모드→월드 객체→UI 순으로 전달한다. 양쪽 전달 가드를 전체 구간에 유지해 상대 영역으로 update/입력 재진입하는 것도 거부하며 생성·제거는 허용한다. 호출 직전 소속을 검사하므로 신규 대상은 다음 update부터, 제거 대상은 이후 호출부터 제외된다. `Renderer.draw(level, world_transform, canvas=None)`은 같은 viewport의 UI 변환으로 월드→UI를 연결하며 각 패스 동안 상대 소유 영역의 변경도 막는다. `event_to_ui`와 `ui_transform`을 제공하고 Canvas 없는 장면의 UI 입력 변환은 None이다. 독립 월드/UI와 결합 장면은 tests/fixtures의 회귀 검사 자료로 유지한다. 전체 자동 검사 85개와 실제 통합·월드·UI SDL 창 검사를 통과했다. 실물 DPI·물리 키 조작·사용자 직접 확인은 이번 008의 성공 근거가 아니다.

P4 경로는 `Canvas(reference_size)`, `UIElement(x=0, y=0, anchor=(0,0), visible=True, draw_order=0, bounds=None, opacity=1)`, `UITransform(viewport, reference_size)`, `Renderer.draw_ui(canvas, transform)`으로 구현했다. Canvas는 생성 직후 부착 가능하고 close 뒤 재사용하지 않는다. roots/children/parent/canvas는 읽기 전용 조회이며 새 노드만 한 번 부착한다. remove는 하위 트리 소속·연결을 먼저 모두 해제한 뒤 자식부터 on_destroy를 한 번씩 시도한다. close는 전체 목록을 한 번 분리한다. 복수 정리 오류는 BaseExceptionGroup으로 보존한다. update는 숨김과 무관한 등록순 전위 DFS 전체 스냅샷을 사용한다.

`canvas.transform(viewport)`는 매 출력 상태의 UITransform을 만들며 scale/logical_size/bounds/point/inverse/length를 제공한다. reference_size는 필수 양수 제작 단위이고 게임의 최종 해상도를 고정하지 않는다. 루트 anchor는 0~1, 자식 anchor는 (0,0)만 허용한다. ui_items는 `(element, (x,y), opacity)` 목록이며 `element.draw(origin, transform, opacity)`로 자기 표현만 그린다. 형제 복사본 안정 정렬과 전위 DFS로 패널 하위 트리를 연속 표시한다. 부모 opacity/bounds 제외는 자식에 상속하지 않고 visible=false만 하위 트리를 숨긴다. 렌더 중 소유 API·뎁스 변경·update/렌더 재진입은 거부하고 실패 시에도 목록을 비운다. `tests/fixtures/framework_scenes.py`의 UIDemo는 Level/GameMode 없이 Canvas만 소유하며 마우스는 Engine.event_to_output→UITransform.inverse로 해석한다. 저장 좌표를 바꾸지 않고 매 출력 상태에서 기준점·배율을 다시 계산한다. 도형은 기존 draw_rect를 사용해 backend 알파/색 상태 복원을 재사용한다. 자동 검사와 실제 SDL 창·픽셀·이동/숨김/삭제·화면비/전체화면/최소화 검사를 통과했다. 장치/누락 리셋은 P3와 같이 명시 오류, 전달된 타깃 리셋은 한 세대씩 수용한다. LevelScene 공동 스냅샷·두 패스는 P5 연결을 사용한다.

P3 월드 기본 경로는 구현·자동 검증했다. `WorldTransform(viewport, center=(0,0), view_height=10)`은 좌상단 출력 점·길이와 월드 역변환을 제공하며 0 크기에서 점 변환은 None이다. `RenderItem(drawable, draw_order=0, bounds=None, visible=True, opacity=1)`은 불변 값이며 drawable은 `(transform, opacity)`로 호출한다. `Renderer.draw(level, transform)`은 매번 등록순에서 수집해 안정 정렬하고 마지막에 참조를 비운다. 컬링은 실제 bounds에 출력 1픽셀의 여유를 두고 Level update는 유지한다. 렌더 중 Level 수명·등록·삭제·전달 및 렌더 재진입은 거부한다.

`draw_rect(transform, bounds, color, opacity=1)`와 `draw_image(image, transform, bounds, opacity=1)`는 위치와 크기를 직접 SDL 출력 좌표로 변환하므로 Pico2D y 뒤집기를 중복 적용하지 않는다. RGB/opacity/bounds를 검사하고 표준 알파 합성을 적용한 뒤 texture alpha/blend 또는 renderer color/blend를 성공·실패 모두 복원한다. 이미지는 Pico2D Image의 texture를 빌리며 호출자가 자원을 소유한다. `LevelScene(level, canvas=None, camera_center=(0,0), view_height=10)`은 Canvas 생략 시 월드 전용 열기·입력·update·draw·닫기를 연결하며 `event_to_world`는 P2 입력 변환을 사용한다. 렌더 타깃 리셋은 도형·일반 이미지를 재그리며 세대를 갱신한다. 장치 리셋 또는 누락된 reset_generation 변화는 명시 오류로 전달하고 엔진 종료 경로에서 Level을 정리한다. draw_image는 내용 복구가 필요한 TARGET texture를 명시 오류로 거부한다. 자동 재업로드는 자원 로더가 생길 때 확장한다. `view_height=10`은 프레임워크 기본값이며 게임 정책 확정이 아니다. 독립 월드 fixture와 실제 SDL 월드 검사를 통과했으며 결과·한계는 verification에 있다.

| 개념 | 제안 책임 | 경계 |
|---|---|---|
| Level | GameObject·배치 상태·GameMode 하나 소유 | 게임오브젝트 소유와 등록 순서의 기준 |
| GameObject | 위치 등 상태, 입력·업데이트, 독립 이미지 항목 제공 | 한 인스턴스는 한 번만 등록 |
| Canvas | UI 논리 좌표·기준 크기·UI 트리와 수명 소유 | Level의 객체 목록과 분리 |
| UIElement | 부모·자식 관계, 로컬 위치·표시·형제 그리기 순서, 자신의 UI 표현 | 현재 UI 클래스. 레이아웃 엔진·버튼 체계가 아님 |
| Renderer | Level·Canvas를 참조해 월드와 UI 목록을 만들고 그리기 | 게임 객체 소유·규칙 수행 없음 |
| GameMode | 레벨별 규칙과 생성·제거 요청 | GameObject 상속·객체 목록 소유 불필요 |
| LevelScene | Level·Canvas·Renderer를 기존 engine.Scene에 연결 | 화면 종료 시 Level과 Canvas 모두 정리 |

Level과 Canvas를 화면이 각각 소유하는 제안이다. Level이 Canvas를 소유하도록 확정된 것은 아니다. 화면을 넘어 유지하는 공통 UI는 미정이다. World와 Level은 하나의 개념으로 두고, 배치는 초기화 코드와 실행 중 객체 위치로 보관한다. 저장 파일·에디터·영속 World는 추가하지 않는다.

### 자료 구조와 그리기 순서 제안

| 자료 | 구체 형태 | 선택 이유 |
|---|---|---|
| Level._objects | dict[int, GameObject] | 삽입 순서 유지, ID 기반 추가·조회·삭제 평균 O(1) |
| Level._next_id | 증가하는 정수 | 동일 Level 인스턴스에서 ID 재사용 없음. 저장 파일 ID나 전역 ID가 아님 |
| Canvas._roots | list[UIElement] | 최상위 UI의 등록 순서 |
| UIElement._children | list[UIElement] | 형제의 등록 순서. parent·canvas 참조로 관계/소속 확인 |
| GameObject.render_items() | 순서 있는 RenderItem 모음 | 몸·무기 등 한 객체의 여러 이미지를 독립 정렬 |
| RenderItem | drawable 참조 + 정수 draw_order + 월드 bounds 또는 None + visible + opacity | 월드 이미지 단위의 정렬·범위·불투명도 정보 |
| Renderer.world_items | list[RenderItem] | 프레임별 월드 정렬 목록 |
| Renderer.ui_items | list[tuple[UIElement, (UI 논리 x, UI 논리 y), opacity]] | 형제 순서가 반영된 참조·논리 위치. 공유 UI→출력 변환으로 그리기 |
| LevelScene 카메라 상태 | center: (x,y), view_height: 양의 실수 | 월드 단위로 표현한 카메라 중심과 보이는 세로 길이 |
| UITransform 배율 상태 | viewport, reference_size: (Rw,Rh), logical_size, scale | Canvas가 reference_size를 보유하고 변환 객체가 현재 출력 배율·논리 영역을 유도 |
| Engine 출력 상태 | window_size, output_size, viewport | 창 입력 단위·물리 출력 픽셀·출력 내 표시 사각형을 구분 |

UI는 루트 목록에 여러 트리를 담는 형태다. 별도 UI ID 조회 테이블·빈 슬롯 풀·연결 목록은 두지 않는다. 내부 컨테이너는 직접 수정하지 못하게 하고 공개 조회는 읽기 전용 스냅샷으로 제공한다. 부모 참조는 논리적 소유를 추가하지 않으며 제거 때 역참조와 자식 목록도 끊는다.

### Level 생성·삭제·순회

P1 구현: `game_framework/world.py`의 GameObject·Level·GameMode. `Level(mode=None)`은 독립 기본 모드를 만들거나 전달받은 모드를 해당 Level 수명 내내 연결하며 다른 Level에서 공유·재사용하지 않는다. `mode.level`, `obj.level`, `obj.id`는 읽기 전용이다. `Level.objects`는 등록순 tuple, `Level.get(id)`는 현재 객체 또는 None을 돌려준다.

`Level.on_open()`에서 매번 새 객체로 초기 배치를 만들고 이어 `GameMode.on_start()`를 호출한다. 열기 실패 시 `on_end()`도 시도해 부분 모드 자원을 정리한다. 닫기는 반복해도 무해하며 다시 열 수 있지만 ID는 초기화하지 않는다. 닫힌 상태의 입력/update는 무시한다. 전달 중 닫기는 이후 객체 호출을 중단하며 같은 전달 안의 재열기는 거부한다. 정리 콜백 중 등록과 재열기도 거부한다. 단일 오류는 그대로 전달하고 복수 초기화/정리 오류는 BaseExceptionGroup으로 보존한다. 위치·게임 상태는 구체 객체가 보유하며 빈 렌더 필드는 추가하지 않았다.

- spawn은 NEW 인스턴스만 허용한다. ID를 발급하고 소속을 설정해 등록한 뒤 초기화 콜백을 실행한다. 같은 인스턴스를 두 번 등록하거나 제거 후 재등록하는 것은 거부한다. 실패한 인스턴스도 재사용하지 않는다.
- destroy는 ID와 객체 동일성을 확인해 저장소에서 제거하고 소속/수명 상태를 먼저 바꾼 뒤 정리 콜백을 한 번 시도한다. 반복 제거는 무해하다. 스냅샷·외부 변수에 참조가 남을 수 있으므로 즉시 메모리 해제를 보장한다는 뜻은 아니다. 콜백 전체 실행 비용은 O(1)로 보지 않는다.
- 입력 이벤트 하나를 전달할 때와 update 한 번을 호출할 때 각각 tuple(_objects.values())를 콜백 전에 만든다. GameMode 먼저, 이어 스냅샷 등록순으로 객체를 호출한다. 호출 직전 아직 이 Level 소속인지 확인한다.
- 이벤트 중 생성한 객체는 같은 이벤트를 받지 않지만 다음 이벤트·업데이트부터 참여할 수 있다. 업데이트 중 생성한 객체는 그 업데이트에 참여하지 않으나 같은 프레임 렌더에는 보인다. 제거된 객체는 이후 호출·렌더에서 제외하며 이미 실행 중인 메서드를 강제로 중단하지는 않는다.
- 스냅샷은 전달 종료·실패 시 바깥 호출과 실제 내부 순회 함수 모두에서 해제한다. 예외를 보관해도 traceback의 목록 참조가 무관한 객체를 붙잡지 않는다. 실패 콜백 자체의 traceback은 보존한다. 소유 dict를 직접 순회하면서 콜백을 호출하지 않는다. 재진입한 입력/업데이트 전달은 거부한다.
- close는 닫는 상태로 전환해 등록을 막고 모드 종료·모든 객체 정리를 시도한다. 개별 정리 실패로 나머지를 누락하지 않고 오류를 보존한다. 정리 콜백 중 새 등록도 거부한다. 초기화 실패는 실패 객체 정리 후 오류를 전달한다.

### Canvas 생성·삭제·순회

- 최소 UI 계층을 이번 검토안에 포함한다. 새 UIElement를 roots 또는 부모 children 끝에 추가한다. 한 번만 부착 가능한 새 노드만 받아 다중 부모·다중 Canvas·순환을 막는다. 실행 중 reparent나 제거된 노드 재부착 API는 두지 않는다.
- 부모 삭제는 하위 트리 삭제다. 먼저 하위 노드 참조를 모으고, 부모/roots 목록에서 대상 루트를 동일성으로 찾아 분리한다. 모든 대상의 소속을 해제한 다음 자식부터 정리를 시도하고 참조를 끊는다. 중복 삭제는 무해하며 일부 정리 실패에도 나머지를 시도한다. 삭제 중 새 부착은 거부한다.
- 자식 추가는 분할상환 O(1), 하위 트리 제거는 O(S + K)다. S는 제거 노드 수, K는 대상 루트의 형제 수다. 형제 목록에서 검색·이동하는 비용을 인정한다. 많은 UI를 한꺼번에 닫을 때는 각 형제에 remove를 반복하지 않고 전체 목록을 분리해 O(U)에 정리한다.
- update 대상은 등록순 전위 DFS(부모→자식)로 평탄화한 tuple이다. LevelScene은 Level과 Canvas 두 스냅샷을 모두 GameMode/객체 콜백 전에 취득한다. 이후 Level 갱신, Canvas 갱신 순으로 호출하며 Canvas도 호출 직전 소속을 확인한다. 따라서 Level 갱신 중 만든 UI도 같은 update에는 참여하지 않는다. 내부 순회도 finally에서 snapshot을 비워 보관된 갱신 예외가 다른 노드를 유지하지 않게 한다.
- visible=false는 해당 노드와 하위 트리의 그리기만 생략한다. 숨겨진 노드의 update는 유지한다. 순회는 명시적 스택으로 구현하는 안이며, 깊은 트리의 Python 재귀 제한에 의존하지 않는다.
- UI는 좌상단 원점·아래 방향 y의 Canvas 논리 단위를 사용한다. 루트는 정규화 anchor와 논리 offset으로 배치하고 자식은 부모 로컬 위치를 더한다. Canvas 전체의 균등 배율만 적용한다. 루트 기준점 외 자동 레이아웃·노드별 회전/스케일·클리핑·UI 입력 소비/포커스는 포함하지 않는다. 화면을 닫을 때 전체 정리한다.

### Renderer 뎁스 처리

월드와 UI는 별도 패스다. 월드 전체를 먼저 그리고 UI 전체를 나중에 그린다. 거대한 뎁스 숫자로 UI를 예약하지 않는다. 렌더 수집·정렬·그리기 동안 생성/삭제/계층 변경/뎁스 변경을 허용하지 않는다. 렌더 콜백은 게임 상태를 진행시키지 않으며 소유 API의 변경 요청은 오류로 거부한다.

월드 목록은 매 프레임 Level 등록순→객체 내부 RenderItem 순서로 확인해 명시적 숨김·불투명도 0·화면 밖 항목을 제외하고 나머지를 draw_order 오름차순으로 안정 정렬한다. 큰 값이 앞에 그려진다. 동률은 원본 수집순이다. 이전 프레임의 정렬 목록을 원본으로 재사용하지 않아 뎁스가 다시 같아져도 등록순으로 복원된다. 몸·무기 등 서로 다른 객체의 이미지가 교차 정렬될 수 있다. Level 저장소와 update 순서는 변경하지 않는다.

UI는 기존 전역 정렬 초안 대신 형제 범위 정렬을 기술 기본값으로 구현했다. 사용자 게임 정책 확정과는 구분한다. roots와 각 children의 복사본을 UIElement.draw_order로 안정 정렬하고 부모 자신의 그림→정렬된 자식의 전위 DFS로 ui_items에 추가한다. UIElement의 그리기는 누적 UI 논리 원점·UI→출력 변환·opacity를 받아 자신의 표현만 그리고 자식은 Renderer가 방문한다. 부모 위치를 누적한 UI 논리 좌표도 목록에 담는다. 최종 ui_items는 다시 전역 정렬하지 않는다. 원본 roots/children은 등록순을 유지하므로 UI update 순서도 바뀌지 않는다.

UI의 draw_order는 형제 사이에서만 비교한다. 한 패널의 전체 하위 트리는 연속해서 그려지며 부모 그림은 자식보다 먼저다. 같은 형제 뎁스는 등록순으로 그린다. 뒤쪽 패널 A의 자식 order=999도 앞쪽 패널 B를 넘어 그려지지 않는다. 패널을 넘어서는 팝업은 Canvas 루트에 별도 UI로 배치한다. 부모 그림 뒤로 자식을 보내는 기능이나 전체 UI의 임의 교차 정렬은 이 안에서 제공하지 않는다. 순서 보장은 클리핑이나 입력 차단을 의미하지 않는다.

모든 변경은 업데이트 후 수집하는 현재 프레임에 반영한다. world_items/ui_items는 렌더 종료·실패 시 비워 객체 참조를 남기지 않는다. 리스트 객체를 다시 써도 CPython list.clear가 내부 용량을 유지한다고 가정하지 않는다. 객체 풀·렌더 캐시는 첫 버전에 넣지 않는다.

### 화면 밖 제외와 반투명 합성

사용자가 큰 월드의 화면 밖 객체와 반투명 객체를 고려하도록 요청했다. 화면에 안 보이는 이유를 구분한다. 화면 영역 밖이면 그리기만 생략하고 Level 소유·update는 유지한다. 다른 객체에 가려졌다는 이유로 제외하는 occlusion culling, 화면 밖 자동 삭제·AI 중지·레벨 언로드는 이번 안에 없다.

월드 보기 영역은 아래 독립 월드 좌표·카메라 투영으로 계산한다. UI에는 월드 카메라를 적용하지 않는다. 창·전체화면·DPI 변경은 실제 출력 상태에서 재계산하며, GameObject나 UIElement의 저장 좌표를 출력 크기에 맞춰 덮어쓰지 않는다.

각 RenderItem의 bounds=(left,bottom,right,top)는 실제 월드 그림 전체를 포함하는 축 정렬 사각형(AABB)이다. 객체의 중심이나 충돌 상자로 대체하지 않는다. 몸이 밖이어도 무기가 안쪽이면 무기 항목은 남아야 한다. 이동·크기·애니메이션에 따른 범위를 업데이트 후 산출한다. 회전 그림을 제공할 경우 회전 후 전체 영역, 선 두께·그림자·효과도 포함한다. 유한한 좌표와 뒤집히지 않은 범위를 검사하며 정확한 범위를 보장하지 못하면 None으로 두어 제외하지 않는다. 경계 접촉과 픽셀 반올림은 보수적으로 남긴다. 오차 때문에 보이는 픽셀이 사라지는 것보다 일부 불필요한 그리기를 허용한다.

bounds가 보기 사각형과 완전히 분리된 항목만 정렬 전에 제외한다. 일부 겹친 항목은 원래 크기/좌표로 그리고 창 경계의 클리핑에 맡긴다. 여기서 제외는 draw 호출을 줄이는 것이며 남는 이미지 크기를 줄여 왜곡하는 방식이 아니다. 첫 버전은 모든 항목을 선형 검사한다. 공간 해시/그리드/쿼드트리는 측정 후 후보이며, 도입하더라도 Level 소유 저장소와 별개인 검색 인덱스다. 이동·생성·삭제와 인덱스를 동기화하고 검색 결과를 원래 등록순 보조 키로 정렬해야 동률을 유지할 수 있다.

UIElement도 자기 그림의 로컬 bounds 또는 None과 opacity를 갖는다. 부모 누적 위치를 반영한 UI 논리 bounds를 현재 Canvas 논리 영역과 비교해 자기 draw만 제외한다. 그릴 때 위치와 크기를 모두 출력 픽셀로 변환한다. 부모의 그림이 화면 밖이어도 자식이 화면 안에 있을 수 있으므로 자식 방문은 계속한다. visible=false만 하위 트리 전체를 숨긴다. 첫 버전은 하위 트리 합집합 bounds를 캐시하지 않고 UI 패널 클리핑도 도입하지 않는다.

RenderItem.visible은 기본 true이며 false이면 해당 월드 이미지 그리기만 생략한다. opacity는 유한한 실수 0~1, 기본값 1이다. 유효 픽셀 알파는 이미지 자체 알파×항목 opacity다. opacity=0이면 자기 draw만 생략하며 update·소유는 유지한다. UI 부모 opacity는 부모 자신의 그림에만 적용하고 자식에 상속하지 않는다. 패널 전체를 별도 표면에 합성한 뒤 한 번 흐리게 만드는 그룹 불투명도는 별도 범위다.

불투명·반투명을 따로 모아 순서를 바꾸지 않는다. 월드는 기존 draw_order 뒤→앞, UI는 기존 형제 정렬 DFS 순서를 유지한 채 표준 알파 합성(source-over)을 적용한다. opacity=1인 이미지에도 투명 픽셀이 있을 수 있으므로 전체 불투명 판정으로 사용하지 않는다. 앞 반투명 이미지 뒤의 항목도 그리며 텍스처 종류에 따른 재정렬/가림 제외는 하지 않는다. 기본 RGB 합성은 결과=앞 색×앞 알파+뒤 색×(1-앞 알파)이며 덧셈/곱셈 혼합 등은 제외한다.

Pico2D Image.opacify는 공유 텍스처의 alpha modulation 상태를 바꾼다. 각 이미지 draw에서 요청 opacity와 표준 blend mode를 명시적으로 적용하고 성공/실패 모두 이전 상태를 복원해야 다른 객체에 값이 누출되지 않는다. 도형은 texture가 아니라 renderer draw blend mode·색/알파 상태를 별도로 관리한다. 이 상태 변경은 백엔드 그리기 작업이며 게임 상태 변경과 구분한다. 미지원/실패 반환을 숨기지 않는다. 상세 근거는 [조사](../specs/008-game-framework/research.md#화면-영역과-반투명-합성)를 참조한다.

### 독립 좌표계와 가변 출력 크기

월드 좌표가 스크린 좌표와 달라야 하며 창/전체화면 크기가 고정이 아니라는 사용자 지시를 반영한다. 기존 원점 빼기만 하는 1:1 초안은 대체한다. 아래 축 방향·확대 정책·루트 기준점은 구체 기술 제안이며 아직 승인되지 않았다. 800×600은 기존 엔진 검사 창 기본값일 뿐 게임 좌표계·UI 기준 해상도·최종 출력 해상도로 고정하지 않는다.

| 공간 | 단위와 방향 | 보유 데이터 |
|---|---|---|
| 월드 | 게임 단위, x 오른쪽/y 위. 원점은 레벨 기준 | GameObject 위치·크기·속도·RenderItem bounds |
| UI | Canvas 논리 단위, 좌상단 원점/x 오른쪽/y 아래 | UIElement 로컬 위치·크기·자기 bounds, 루트 anchor |
| 출력 viewport | 실제 렌더 픽셀, 좌상단 원점/x 오른쪽/y 아래 | 출력 내 (vx,vy,vw,vh). 첫 버전은 전체 출력 사용 |
| 창 입력 | SDL 클라이언트 좌표 단위, 좌상단 기준 | 원본 마우스 좌표. 출력 픽셀과 같다고 가정하지 않음 |

월드는 2D 직교 카메라로 투영한다. 카메라는 center=(cx,cy), view_height=H라는 최소 상태이며 H는 유한한 양의 월드 길이다. 세로 시야 H를 유지하고 가로 시야를 화면비에 맞춰 확장/축소하는 것을 우선 제안한다. 월드 1단위와 이미지 1픽셀의 관계는 게임 배치에서 정하고 해상도에 종속시키지 않는다.

```text
world_scale = vh / H
view_width = H * vw / vh
pixel_x = vx + vw/2 + (world_x - cx) * world_scale
pixel_y = vy + vh/2 - (world_y - cy) * world_scale
```

그림 위치뿐 아니라 폭·높이·선 두께 등 월드 길이도 같은 배율로 변환한다. culling은 center±(view_width/2,H/2)의 월드 영역으로 수행한다. 역변환으로 입력의 월드 위치를 얻는다. camera center와 view_height는 렌더링/입력 변환의 기준이며 자동 추적·조작용 줌·카메라 회전은 추가하지 않는다. 가로 화면비가 넓어질수록 월드를 더 보게 되는 정책은 플레이 공정성/구도에 영향을 주는 미승인 선택이다. 고정 시야가 필요하면 일정 화면비 viewport+레터박스로 별도 선택해야 하며 두 정책을 동시에 적용하지 않는다.

Canvas는 양의 기준 크기 reference_size=(Rw,Rh)를 설정하고, 실제 viewport에 맞춰 다음과 같이 계산한다. 기준 크기는 제작용 UI 단위이며 고정 창 크기가 아니다. 프레임워크는 명시 생성자 인수로 받으며 UIDemo의 (800,600)은 검사 전용 기본값이다.

```text
ui_scale = min(vw/Rw, vh/Rh)
logical_width  = vw / ui_scale
logical_height = vh / ui_scale
pixel_x = vx + ui_x * ui_scale
pixel_y = vy + ui_y * ui_scale
```

UI는 화면 전체를 사용하고 남는 공간을 논리 영역의 확장으로 취급한다. 레터박스나 가로/세로 비균등 확대를 적용하지 않는다. 같은 화면비에서 출력 크기만 바뀌면 논리 크기는 같고 픽셀 배율만 바뀐다. 다른 화면비이면 한 축의 논리 영역이 늘어난다. 위치·이미지 크기·폰트 크기·bounds·입력 역변환에 같은 ui_scale을 사용한다.

루트 anchor=(ax,ay)는 0~1이며 origin=(ax*logical_width,ay*logical_height)+offset으로 배치한다. 기본은 좌상단 (0,0), 우상단은 (1,0), 중앙은 (0.5,0.5)다. anchor는 루트의 원점을 고정하며 루트 전체를 자동 정렬하는 pivot 기능은 아니다. 오른쪽 여백에는 패널 폭을 고려한 음수 offset 또는 원점 왼쪽으로 그리는 로컬 범위를 사용한다. 자식은 기존 부모 로컬 좌표를 사용한다. 따라서 크기 변경 시 저장 좌표를 재작성하지 않고도 HUD의 화면 기준점을 유지한다. 자동 재배치·줄바꿈·최소 창 크기 정책은 별도 미정이다.

입력 위치는 window→output 픽셀 비율을 적용하고 viewport 원점을 뺀 뒤 월드/Canvas 변환을 각각 역으로 적용한다. SDL의 마우스 이동/버튼 위치에만 적용하고 휠 x/y는 이동량으로 전달한다. 타이틀은 `ButtonInput`에 실제 출력 좌표와 Canvas 변환을 전달한다. 포커스 이동은 표시 순서를 따르고 클릭은 좌표가 겹치는 가장 앞 버튼에서 누르고 뗐을 때 확정한다. 패널 전환 시 포커스와 클릭 대기를 초기화한다. 타이틀의 `MenuItem`은 `Button`의 입력 계약 위에 선택 표시를 그린다. `Label`은 문자열·크기·색·글꼴 경로가 바뀔 때 텍스트 텍스처를 갱신하며 Canvas 종료 때 정리한다.

Engine은 창 크기와 SDL renderer 실제 출력 크기를 구분해 조회한다. 프레임 입력 처리 전에 출력 상태를 확인하고 크기/전체화면/DPI 변경 시 갱신한다. 프레임워크가 요청한 화면 모드 변경은 프레임 경계에 적용하며 입력·그리기 사이 외부 크기 변경이 확인되면 그 프레임 표시를 건너뛰고 다음 프레임에서 일치시킨다. 최소화/0 크기는 나눗셈·입력 역변환·그리기를 생략하되 종료 이벤트 처리는 계속한다. 월드 상태 유지·업데이트를 임의 중지하는 게임 규칙은 추가하지 않는다.

첫 전체화면 정책은 데스크톱 해상도를 사용하는 보더리스 전체화면을 제안한다. 독점 해상도 변경은 넣지 않는다. Engine이 창 모드·크기·변경/복귀와 실제 출력 조회를 담당하고 Renderer는 viewport만 소비한다. Scene 콜백 시그니처를 유지하며 engine/display.py가 실제 출력 상태와 모드 변경을 처리한다.

Pico2D get_events는 창 크기/렌더 리셋 이벤트를 전달하지 않으며 마우스 x/y는 SDL 좌상단 창 좌표를 그대로 반환한다. canvas_height를 사용하는 y 뒤집기는 그리기 함수에서 수행한다. 따라서 기존 코드 그대로 지원된다고 간주하지 않는다. 프로젝트 엔진의 이벤트 처리에서 필요한 SDL 창/렌더 이벤트를 보존하고, Pico2D 그리기 좌표 변환의 높이를 실제 출력과 맞추거나 프로젝트 그리기 경계에서 직접 변환해야 한다. resize_canvas는 SDL_SetWindowSize도 호출하므로 물리 픽셀 크기를 매번 전달해 동기화하지 않는다. 출력 y 뒤집기는 백엔드 경계에서 정확히 한 번만 수행한다. UI/월드 콜백에는 단순 이동량 대신 해당 좌표 변환을 전달한다. 렌더 리셋 시 영향받은 자원 복구와 오류 처리를 검증한다. P2에서 이 백엔드 연결을 구현했다. 아래 P2 실행 계약을 따른다.

### 비용과 선택 근거

N=월드 객체 수, U=UI 노드 수, R=검사할 월드 렌더 항목 수, V=제외 후 남은 월드 항목 수, k_i=각 형제 그룹 크기다. 게임 콜백·실제 Pico2D 그리기 비용을 제외한 분석이다.

| 연산 | 비용 |
|---|---|
| Level 추가·ID 조회·제거 | 평균 O(1), 콜백 제외 |
| 입력 이벤트 1개 / Level update 대상 준비·순회 | O(N) 시간·스냅샷 O(N) 참조 |
| Canvas update 대상 준비·순회 | O(U) 시간·스냅샷 O(U) 참조 |
| 월드 수집·영역 검사·정렬 | O(N + R + V log V), 정렬 목록 O(V) 참조. 제공자가 생성하는 항목의 임시 비용은 별도 |
| UI 수집·형제 정렬 | O(U + Σ k_i log k_i), 최악 O(U log U), 추가 참조 O(U) |
| 전체 종료 | O(N + U), 사용자 콜백 제외 |

[독립 측정](../specs/008-game-framework/research.md#독립-측정)에서 dict는 list+안정 압축보다 항상 빠르지 않았다. dict는 등록순·ID 조회·즉시 소유 해제를 표준 컨테이너 하나로 처리하는 선택이다. 대량 제거에 불리한 list.remove 반복, 순서를 깨는 마지막 원소 교환 삭제, 전체 항목을 결국 꺼내야 하는 힙은 이번 기본안에서 제외한다. C++ 배열 저장 방식의 성능을 Python에 그대로 적용하지 않는다.

캐시 도입은 실제 측정 후 검토한다. 월드는 항목 추가/제거·가시성·뎁스·내부 항목순 변경을, UI는 형제 목록·뎁스 변경을 빠짐없이 추적해야 한다. 공간 인덱스는 범위 검색용이지 뎁스 정렬 대체재가 아니다. 객체 규모·변경률·메모리 예산·실제 프레임 시간은 미정이다.

### 프레임 단계

아래는 P5에 구현된 결합 단계다. LevelScene은 선택적 Canvas를 연결하고 UIDemo는 Level 없이 UI를 독립 실행한다.

1. 입력: LevelScene은 Level.handle_event를 호출한다. 이벤트 전달 시작 전에 대상 스냅샷을 만들고 모드→객체 순으로 처리한다. 독립 타이틀 장면은 ButtonInput을 직접 호출한다. `Scene.handle_escape()`에서 True를 반환하면 장면이 Escape를 처리하고 그 외에는 엔진이 정상 종료한다.
2. 업데이트: LevelScene이 Level·Canvas 스냅샷을 모두 취득한다. 모드→월드 객체→UI 노드 순으로 상태와 dt에 따른 이동을 갱신한다.
3. 렌더링: 출력 viewport와 월드/UI 변환을 확정하고 현재 Level·Canvas에서 항목을 검사해 화면 밖/숨김/알파 0인 자기 그림을 제외한다. 월드 전역 정렬·UI 형제 정렬을 적용해 월드→UI를 뒤에서 앞으로 알파 합성한다.

기존 Engine/Scene의 외부 API는 유지한다. 내부 Level._dispatch_snapshot과 Canvas._update_snapshot에 공동 취득한 스냅샷을 전달한다. 단독 Level/Canvas update도 같은 헬퍼를 사용한다. 물리·빈 simulate 단계는 없다. 회귀 검사 전용 통합/월드/독립 UI fixture와 smoke로 생성/삭제·이미지 교차·UI 하위 트리 순서·레벨 왕복을 검사한다.

### P2 실행 계약

- `Engine(width=WIDTH, height=HEIGHT, fullscreen=False)`와 기존 `Engine().run(scene)`을 지원한다. 크기는 양의 정수다. 초기 창은 크기 변경 가능하며 최소 크기 정책은 추가하지 않는다.
- `set_display(fullscreen=..., window_size=(w,h))`는 다음 프레임의 대기 입력을 현재 화면 기준으로 전달한 뒤 update 전에 적용한다. 프레임 시작에 적용할 요청을 분리하므로 입력 콜백이 만든 새 요청은 다음 프레임에 남는다. 종료 입력은 표시 적용보다 우선한다. 요청 크기는 마지막 실제 창 크기와 분리해 외부 resize 조회가 덮어쓰지 않는다. 보더리스 데스크톱 전체화면 복귀 시 마지막 정상 창 크기를 복원한다. SDL 전체화면/출력 조회 실패는 RuntimeError로 전달하고 기존 finally 경로로 닫는다.
- `window_size`, `output_size`, `viewport=(0,0,w,h)`, `fullscreen`, `output_valid`는 입력 전 조회하고 표시 요청 적용 후 다시 조회한다. 입력 역변환은 변경 전 표시, update/draw는 변경 후 표시를 사용한다. 최소화 또는0 크기 때 draw/present/입력 역변환만 생략하고 update/종료 처리는 유지한다. 예상하지 못한 출력 변경은 해당 표시를 건너뛰고 다음 프레임에 재조회한다.
- `window_to_output(x,y)`는 좌상단 창 좌표를 좌상단 출력 픽셀로 변환한다. `event_to_output(event)`는 마우스 이동/버튼에만 적용하고 휠·무효 출력은 None이다. Scene의 event.x/y와 콜백 시그니처는 유지한다. Pico2D 그림의 y 뒤집기는 출력 높이로 한 번 수행한다.
- `render_resets`는 현재 프레임 SDL_RENDER_TARGETS_RESET/SDL_RENDER_DEVICE_RESET 종류 tuple이다. 입력/업데이트 전에 확정하며 해당 이벤트도 Scene에 전달한다. `reset_generation`은 누적 증가하므로 최소화로 draw를 건너뛰어도 P3는 마지막 복구 세대와 비교할 수 있다. 자원 복구는 P3 책임이다.
- Pico2D 설치 파일·resize_canvas는 수정/호출하지 않는다. 프로젝트 poll_events가 키 반복 필터와 마우스/휠 필드를 유지하며 창 이벤트(event/data1/data2)와 렌더 리셋을 추가 보존한다.


## 스프라이트와 이미지 수명

009의 기존 구현을 현재 패키지 구조에 통합했다. `game_framework`의 공개 API인 ImageStore/ImageRef, SpriteFrame/SpriteClip/SpritePlayer, draw_sprite는 `game_framework/sprites.py`가 구현한다. 루트 `sprites.py`는 기존 임시 화면의 import 호환만 제공한다.

- ImageStore(root)는 실제 경로별 이미지를 장면당 한 번 로딩한다. 생성은 SDL 작업 없이 가능하고 load는 활성 렌더러가 필요하다. 닫힌 저장소·이미지와 다른 렌더러 세션의 사용은 거부한다.
- SpriteFrame.rect는 좌상단 기준 정수 `(left, top, width, height)`, pivot은 셀 내부 0~1 기준점이다. SpriteClip은 프레임별 양수 초와 반복 여부를 가진다. SpritePlayer만 개체별 시간을 갖는다. 같은 clip은 이어 재생하고 명시 restart 또는 다른 clip은 처음부터 시작한다. 단발은 마지막 프레임을 유지한다.
- `draw_image(..., source=None, flip_x=False)`의 영역 검증·좌표 투영은 `game_framework/drawing.py`, Pico2D 클리핑과 alpha/blend 상태 복원은 `engine/rendering/drawing.py`가 맡는다. 출력 크기를 명시해 시트 전체 크기로 늘어나는 기본값을 피한다. 전체 이미지 기존 경로는 유지한다. 선택적 angle은 출력 좌표의 시계방향 각도이며 SDL_RenderCopyExF에서 영역·반전·회전을 처리하고 alpha/blend 상태를 복원한다. engine은 게임 API를 import하지 않는다.
- `draw_sprite`는 월드/UI의 축 방향과 수평 반전 기준점을 반영해 bounds를 계산한다. RenderItem의 순서·숨김·컬링 계약은 유지한다. 정확한 bounds를 제공하지 못하면 None을 사용한다.
- LevelScene의 선택적 images는 장면이 소유한다. exit는 Level → Canvas → images 순으로 모든 정리를 시도하며 렌더러 종료 전에 texture를 해제한다. 부분 진입 실패와 반복 종료도 같은 계약을 따른다.
- Pico2D clip의 native 오류 반환 미노출과 장치 리셋 시 명시 오류 종료는 남은 한계다. 자동 복구·범용 메타데이터 임포터·게임 이동 정책은 추가하지 않는다.

엔진 API와 게임 자산의 책임은 분리한다. 게임의 워든 시트와 실제 표시 기준은 [게임에서 사용하는 캐릭터 자산](art-direction.md#게임에서-사용하는-캐릭터-자산)을 따른다. 스프라이트 실행의 이전 확인 항목은 [009 검증](../specs/009-sprite-runtime/verification.md), 초기 캐릭터 표시와 이동의 기록은 [010 검증](../specs/010-character-movement/verification.md)에 있다.

## 캐릭터 이동 검사

`game/character.py`와 `game/scene.py`가 LevelScene·GameObject·SpritePlayer를 연결한다. `main.py`는 게임 진입점이다. 두 플레이 장면 공통 로더는 `__file__` 기준으로 `assets/warden/animations.json`과 상대 경로의 PNG 시트를 읽는다. 훈련장 배치와 카메라는 게임 계층이 소유한다.

게임 기본 창은 1280×720(16:9)이며 시험값은 `view_height=600`, 시트 1배, 기본 지상·공중·공격 이동 속도 240 월드 단위/초, 바닥선 `y=-180`이다. 키 set은 양 방향을 상쇄하며 포커스 상실·최소화에 비운다. 기본 이동은 실제 변위와 방향으로 idle·Run을 선택한다. 훈련장 이동·대시·반동은 지형과 월드 경계를 사용한다. `view_bounds`는 출력 유효성과 전하 도착 시야를 검증하며 독립 캐릭터 검사에서는 이동 경계의 기본값이다. F6/F11은 화면 설정을 바꾸고 Esc는 장면의 일시정지 메뉴에서 처리한다.

## 기본 게임플레이 연결

입력·재생 감사 결과는 [011 research](../specs/011-basic-gameplay/research.md)를 따른다. 키·마우스 이벤트 수집, 모드→객체 방송, SpritePlayer 반복/단발·finished·restart는 기존 기능이다. 범용 입력 매핑·키 유지 관리자·애니메이션 상태 머신은 프레임워크에 없다. game이 규칙을 소유한다.

GameplayLevel은 GameplayMode를 지정하고 생성한 Character를 player로 보관한다. GameplayMode.on_event만 player.control을 호출하며 Character.handle_event는 기본 무동작이다. 모드·객체 방송으로 입력을 중복 처리하지 않는다. CharacterScene의 이름·진입점은 유지한다. Character가 transitions.Machine의 idle/run/attack 명시 전이(auto_transitions=False)를 소유한다. SpritePlayer의 loop=False·finished를 재사용하며 로더는 정확한 bool loop와 클립별 반복 정책을 검사한다.

`_consume_action`에서 허용한 예약 행동을 `_update`에 전달한다. 공격 시작 갱신은 재생 시각 0초를 표시한다. `attack_facing`은 한 스윙의 표시·판정을 고정한다. 지상·공중 공격 중 A/D를 수평 충돌에 적용한다. 검 활성 시간과 행동 종료는 기존 검격 시계를 따르며 새 시트의 경과 비율은 해당 행동의 진행률을 사용한다. 공격이 끝난 뒤 남은 갱신 시간은 다음 상태에서 소비한다. 공중 공격은 수평 조향과 중력·점프 키 해제를 함께 적용하며 착지 시 그 이후의 검 판정을 제외한다. 시작점과 충돌 해결 후 끝점을 잇는 `AttackSweep`를 구간별로 남긴다. `GameplayLevel`은 검의 이동 구간과 활성 시간, 적의 구간별 이동을 교차시켜 상대 AABB 접촉 시각을 구한다. 검의 프레임 내 경로는 선형 근사다.

게임 시작은 game/scene.py의 DEFAULT_SIZE=(1280,720)를 Engine에 전달한다. 엔진 공통 기본값 800×600과 월드 논리 높이 600은 유지한다. F6는 1024×720과 기본 크기를 전환한다.

첫 레벨에서는 `CharacterScene`이 세로 360픽셀의 SDL 렌더 타깃에 월드를 합성하고 전체 출력에 최근접 복사한다. 타깃 너비는 실제 출력 화면비로 정하며 같은 크기에서는 재사용한다. 창 입력과 월드 변환은 실제 출력 크기를 사용한다. 타깃은 매 프레임 다시 그리므로 타깃 리셋 뒤 내용이 복구되고, 장면 종료에서 해제된다.

워든은 모든 새 시트에 공통 발 기준점을 쓴다. 측면 시트는 같은 기준점을 중심으로 반전하고 정면 순간이동은 좌우에서 같은 방향으로 표시한다. 아래 베기 적중에 따른 상승은 반동 시트를 쓰며 몸통 접촉 피해는 피격 시트를 쓴다. 순간이동 도착 자세는 전류 연결이 진행되는 동안 표시하며 지상·공중 도착의 조작과 물리는 [전하 시스템](systems/charge-teleport.md)을 따른다. 시트 규격은 [아트 기준](art-direction.md#게임에서-사용하는-캐릭터-자산)에 있다.

카메라는 레벨 갱신과 전하 예약 처리 후 제한 영역 안의 추적 목표를 계산하고, 실제 중심과 축별 속도를 보존하는 감쇠 추적으로 이동한다. 이동 방향의 앞보기는 허용 범위를 넘지 않으며 낙하는 더 빠르게 따라잡는다. 벽 접촉은 목표를 벽 밖으로 밀어내지 않고 남은 추적은 부드럽게 수렴한다. 훈련장의 세로 중심은 고정한다. 방 안의 영역 변경은 부드럽게 추적하고 방 변경은 즉시 배치하며, 그리기·마우스 클릭·커서 좌표는 같은 월드 변환을 사용한다. 메뉴 재시작은 추적 속도·영역을 초기화한다. 창 축소로 배우가 잘릴 때 해당 축의 화면상 위치 비율을 인계한다. [카메라 명세·검증](../specs/038-camera-zones/verification.md)

주 변환부의 여러 카메라 영역으로 나뉜 방은 수평 제한과 수직 추적 범위를 분리한다. 같은 x에서 이어지는 실제 방 공극을 합쳐 내부 샤프트의 위아래 추적을 허용한다. 끊어진 층은 합치지 않으며, 단면 옆과 끝에서는 거리만큼 기존 구도로 연속 복귀한다. 수직 출구의 개구 폭 안에서는 기존 고정 여백까지 같은 단면으로 취급한다. 내부 영역 높이가 화면과 비슷하다는 이유로 캐릭터가 하단에 고정되지 않게 하되, 실제 방 외곽·수평 출구·방 전환의 즉시 배치는 유지한다.

## Warden 점프

일반 수평 이동 전후의 지면 접촉으로 발판 이탈을 판정한다. 지지면을 벗어난 이동 갱신 끝에 점프 유예를 시작하고 다음 시뮬레이션 갱신부터 시간을 차감한다. 유예 중 Space는 낙하 상태에서 기존 이륙 함수를 호출한다. 입력 소비·재착지·강제 이동은 유예를 지운다. [발판 점프 검증](../specs/027-ledge-jump/verification.md).

`Character.y`와 `velocity_y`는 수직 운동을 표현한다. `grounded`는 수직 속도가 0이고 하향 스윕에서 현재 접촉면을 찾은 경우다. 상태와 `jump_phase`(start/rise/fall/land)로 이륙 준비와 표시 자세를 선택한다.

최대 점프 높이는 `BODY_HEIGHT×2=166` 월드 단위다. 몸통 충돌 높이 83월드 단위를 계산 기준으로 쓴다. 직접 시작한 점프에서 Space를 떼면 그때의 상승 속도에 0.65를 한 번 곱한다. 이륙 전에 놓으면 같은 비율을 초기 속도에 적용한다. 충돌 없는 평지의 가장 짧은 상승 높이는 약 70 월드 단위다.

키를 유지한 상승 시간 T=0.4초를 기준으로 중력 g=2H/T², 초기 수직 속도 v=gT를 계산한다. y+=v·dt−g·dt²/2, v-=g·dt로 적분하며 상승과 하강을 나눠 블로킹 스윕을 적용한다. 하강 중 지형에 닿으면 속도를 0으로 고정한다. 같은 높이로 착지할 때 최대 체공은 약 0.8초다.

Space/Shift는 기존 pressed set으로 중복 KEYDOWN을 억제한다. 마지막 행동 1개를 저장하고 실행 가능할 때 한 번 소비한다. 공중 점프 입력은 120ms, 피격 중 공격·대시 입력은 150ms, 기본 입력은 100ms를 쓰며 만료 경계에서 갱신 시간을 나눈다. focus-loss/minimize는 미시작 점프·유지 키를 지우고 진행 중 수직 운동은 계속한다. 무효 출력에서 신규 점프를 받지 않는다. [기본 게임플레이](systems/basic-gameplay.md) · [현재 검증](../specs/030-responsive-combat/verification.md).

## 월드 크기와 대시

WorldTransform.scale=출력 viewport 높이/view_height이며 플레이 장면의 view_height=600이다. 기본1280×720에서 시야는1066.67×600 월드 단위, 1월드 단위=1.2출력px다. 원본 이미지 픽셀·출력 픽셀·월드 좌표는 서로 다른 단위다. 현재 draw 크기를 셀 크기×DISPLAY_SCALE로 지정하므로 1배에서 숫자만 원본과 일치한다.

새 대기 자세의 가시 높이는 84px이며 원본 시트 배율은 1이다. 워든 몸통 충돌은 폭 48×높이 83월드 단위다. 훈련장의 월드 가로 범위는 -1920~1920이고 플랫폼의 배치와 충돌은 `TrainingMap`이 공유한다. 워든과 적 모두 벽을 스윕하며, 적은 벽에 닿은 돌진을 접촉 전 이동과 접촉 후 정지 구간으로 나눠 기록한다.

DASH_DISTANCE는 기존 몸통 높이의 2배이며 DASH_SECONDS=.2/1.5로 적분한다. 거리·속도 시험값은 [대시 규칙](systems/basic-gameplay.md#대시)이 소유한다. Character의 dash 상태 내부에 준비·이동·복귀 단계를 두고 남은 시간을 분할해 처리한다. 수평 적분은 이동 단계에만 적용하고 대시 이동 약133ms에는 수직 적분을 멈추고 준비와 복귀에서 재개한다. [조작 규칙](systems/basic-gameplay.md#대시)을 따른다.

### 전용 대시 모션·효과

시작 때 지상·공중 대시 시트를 고른다. 첫 두 프레임은 준비 100ms, 남은 프레임은 이동 약133ms에 대응한다. FX 원본의 이동 구간 12프레임도 같은 비율로 가속하고 이후 잔광 시간은 유지한다. 복귀 167ms에는 `dash-end`를 재생하고, 공중에 남아 있으면 끝 50ms에 상승·낙하 자세를 표시한다. 대시 방전은 이동 시작 위치에 별도 SpriteEffect로 생성한다. 긴 갱신은 행동 단계에서 나누고 표시 진행률은 각 기존 단계 시간에 맞춘다.

### 전용 점프 모션 연결

시작 자세를 30ms에 재생한 뒤 이륙한다. `_update_jump`는 시작·정점·바닥 경계에서 시간을 나눈다. 중립 착지는 최대 180ms다. 방향 입력 시 접촉 뒤 남은 시간을 수평 이동에 사용하고, 착지 시트는 표시용으로 최대 75ms 재생한다. 상승 시트는 물리 상승 시간에 대응시키고 낙하 시트는 반복한다. 상승 중 Space를 떼면 물리 속도와 표시 기준 속도에 같은 비율을 적용해 현재 자세를 이어간다. 대시 중 착지는 `land`로 두고 대시가 끝난 뒤 일반 착지 조작으로 이어간다.

`_update_jump`는 충돌로 land가 되면 해당 갱신에서 점프 선입력을 검사한다. 지면에 닿아 있고 jump 상태에서 실행 가능하면 입력을 소비하고 `_take_off`로 바로 상승시킨다. 이륙 처리는 시작 클립을 마친 일반 점프와 공유한다. 착지 후 남은 갱신 시간은 상승에 반영하며, 공중 공격은 지면 접촉에서 종료한 뒤 같은 착지 분기로 이어진다.

## 기본 적 전투

> 일반 적 상태 전환과 지형 시야를 구현·검증했다. [검증과 한계](../specs/041-enemy-ai/verification.md)

전 종의 표시 배율·몸통·공격 범위는 `game/enemy.py`의 각 종이 소유한다. 현재 크기는 [적 크기표](systems/basic-enemy.md#지역-전투-구성)를 따른다.2배 이상 스프라이트와 흰 섬광은 최근접 필터로 그린다. 보스 탄환은 확대된 발사점·탄 판정으로 지형 스윕을 수행하고 시작점이 막혀 있어도 소멸한다. 착지 예고 폭은 실제 `slam_box`에서 가져온다. 배치의 현재 기하는 `scripts/build-field-encounters.py --validate-existing`으로 확인하며, 저장 좌표와 재생성 결과의 일치 여부는 별도 `--check`가 담당한다.

일반 적의 상태 머신은 새 공격 판단에서 적과 워든의 몸 중심 사이 지형 차폐를 확인한다. 코일은 같은 지형을 사용해 발사 높이의 수평 경로도 확인한다. 먼지의 순찰과 귀환은 기존 접근 클립을, 제자리 방향 전환은 대기 클립을 재사용한다. 이동 판단은 1/120초 간격으로 수행하고 그 판단의 남은 이동 시간을 프레임 사이에 보존한다. 예고에 진입하기 직전 실제 위치에서 시야를 다시 확인한다. 방향 전환·귀환·공격 단계 경계에서 소비한 시간과 남은 시간을 나눠 기록해, 이동 스윕과 애니메이션이 같은 시간으로 진행되게 한다. 방에서 벗어난 일반 적의 현재 행동·탄환 정리는 방별 체력 보존과 독립적으로 처리한다.

`game/enemy.py`의 금속 먼지 적은 기존 GameObject·SpriteClip·SpritePlayer를 사용한다. `GameplayLevel`이 적 한 마리와 워든의 전투 수명을 소유하며 `CharacterScene`의 ImageStore가 `assets/enemies/metal_dust_motion.png`도 관리한다. `animations.json`을 기존 `game/character.py`의 `_load_clip`으로 읽으며, 이 함수의 선택적 root로 적 폴더를 지정한다. 워든 호출의 기본 동작과 공통 엔진은 유지한다. 적 리소스 경로는 모듈 위치를 기준으로 계산한다. 각 전투 단계가 소비한 step만 SpritePlayer에 더하고 상태가 바뀌면 남은 dt가0이어도 새 클립의 첫 프레임을 선택한다. frame 프로퍼티가 현재 프레임을 반환하며 렌더는 시트 셀 크기를 그대로 사용한다. 이전의 단일 이미지 축소·확대 포즈는 제거했다.

`feature/training-combat`의 `e343742`·`ebcad98`에서 검의 활성 구간·전방 상자·공격당 한 번 피해와 적 체력을 가져온다. 현재 선입력 업데이트에서는 활성 구간을 지난 당시의 스윙 ID와 상자를 보존하여 다음 공격과 명중 기록이 섞이지 않게 한다. 피해 수치와 돌진 규칙은 [기본 적 전투](systems/basic-enemy.md)가 소유하며 실제 결과는 [013 검증](../specs/013-basic-enemy/verification.md)에 기록한다.

전투 입력은 GameplayMode가 살아 있는 워든에만 전달하며 R의 반복 KEYDOWN을 억제한다. GameplayLevel.reset_combat는 기존 클립·이미지를 재사용하고 두 캐릭터와 일회성 효과를 정리한 뒤 새 캐릭터를 배치한다. 같은 장면 안의 재시작에서는 텍스처를 닫지 않고 장면 종료 시 ImageStore가 해제한다. AABB의 접촉 시간 계산은 `game_framework/collision.py`가 담당한다. 워든과 적은 스프라이트만 그리며 사용자 요청으로 적 체력바 출력은 제거했다.

`CharacterScene`은 레벨 갱신 뒤 치명적 피해를 감지해 `PlayerDeath`를 한 번 생성하고 지도·조작·예약·기술 전하와 피격 시간 정지를 정리한다. `RegionScene`도 이 경로를 상속한다. 기존 일회 효과와 HUD는 사망 중에도 갱신되며 배우와 적의 행동은 멈춘다. `PlayerDeath`는 워든의 피격 프레임을 월드에 그리고, 검정 페이드는 HUD 위와 일시정지 메뉴 아래에 합성한다. 구현값은 사망 전이 1.3초, 암전 시작 0.65초와 페이드 0.55초, 리스폰 페이드 0.35초다.

완전한 암전 뒤 `CharacterScene(power_supply=True, respawning=True)`를 열어 새 `ServiceRun`과 시작 레벨을 만든다. 리스폰 플래그는 기존 등장 효과를 끝내고 화면을 밝히는 동안 조작·플레이 갱신을 잠근다. 일시정지는 두 전이의 시계를 멈춘다. 사망 중 메뉴 Restart는 즉시 암전하고 같은 새 장면을 연다. 생존 중 메뉴 Restart는 현재 구역의 기존 재시작 경로를 사용한다. [사망과 리스폰 검증](../specs/046-player-death-respawn/verification.md).

검 판정은 활성 스윙 ID·상자·시간 구간을 적의 단계별 이동 기록과 교차한다. 몸통의 상대 스윕은 옆면·상단을 별도 반동으로 분리하지 않는다. 피해가 가능한 가장 이른 접촉 위치에서만 피격 효과·정지와 Character의 hurt 반동을 시작한다. 보호 중에는 좌표·속도를 보정하거나 적을 밀지 않는다. 몸통은 지속 접촉을 검사하고 별도 공격만 공격 ID로 중복을 소비한다. 워든의 프레임 안 경로는 시작/끝 위치 사이 선형 근사다. [접촉 규칙](systems/basic-enemy.md) · [검증](../specs/043-combat-contact-fixes/verification.md).

공중 피해도 기존 일정한 피격 상승·수평 반동 후 중력을 복구한다. 지형 스윕은 유지하며 몸통 접촉은 추가 상승을 만들지 않는다.

검 피해 확정 시 접점 스파크와 검 방향 반동을 생성한다. 처치 때만 처치 시간 반응을 적용한다. `Enemy`는 밀리는 동안 상태 타이머를 보류하고 기존 지형 스윕에 이동을 전달한다. 반동 중에도 살아 있는 몸통의 접촉 피해는 유지한다. 입력과 카메라 추적은 평상시 경로를 사용하고 메뉴 재시작은 남은 정지 시간을 지우고 새 적을 배치한다. [검 적중 규칙](systems/basic-enemy.md#피해와-재시작).

## 전하 순간이동

CharacterScene은 기존 event_to_world를 GameplayMode에 전달한다. 모드는 클릭 시 현재 거리·도착 경계·클릭 중심 거리를 검사하고 활성 전하를 공격보다 우선한다. Character.teleport는 지상 도착은idle, 공중 도착은상승(상단 여유0이면 낙하)으로 전환하고 이전 선입력·점프/대시 단계를 정리한다. 공중 도착 수직 속도는 min(GRAVITY×TELEPORT_RISE_SECONDS, sqrt(2×GRAVITY×상단 여유))로 교체하며 기존 중력·정점 분할·상승/낙하 모션을 재사용한다. 속도는 누적하지 않고 공중 대시 소모 이력을 유지한다. 시간·높이 시험값은 전하 시스템 문서를 따른다. 좌표·행동 규칙의 소유자는 [전하 시스템](systems/charge-teleport.md)이다.

GameplayLevel은 환경 구역마다 Charge 하나를 등록하고 기술 전하는 생성 시 목록 끝에 추가한다. GameplayMode.activation_origin은 진행 중 연결의 도착점, 평소에는 캐릭터 중심이다. 시작 이벤트에서 즉시 전하 논리 상태를 갱신하고 이후 Charge.update도 같은 기준을 사용한다. ChargeArt는 오프라인으로 구운33단계×72위상 PNG를 장면 ImageStore에서 공유한다. Charge는 개별 텍스처를 만들지 않고 연속 상태값에 가장 가까운 SpriteFrame을 선택해 그린다. 24fps·3초 위상과 중간 반전 값·속도는 유지하며 bob은 위상 중간 시각으로 구웠다. 안정 상태의 원본 RGBA를 보존하고 중간 표시의 단계화·최대1px bob 차이는 사용자가 허용한 미세 차이에 해당한다. 투명 여백을 자른 전하 이미지 RGBA 크기는43.14MiB다. 게임에서는 NumPy·픽셀 합성·전하 업로드를 사용하지 않는다. 생성 도구는 scripts/bake-effects/charge.py다.

기본 동작 검증은 [012 verification](../specs/012-charge-teleport/verification.md)에 기록한다. TeleportLink는 고정 출발/도착 좌표에서 승인 v4의30fps·12프레임 형상을100ms에 시간 매핑해 소멸한다. 이벤트에서 생성된 효과는 GameplayLevel 외부 갱신 시작의 begin_frame으로 첫 프레임을 구분하고, 그 안의 모든 전투 서브스텝에서 생성 전 시간을 건너뛰어 첫 섬광을 보존한다. 최초 draw가 먼저 일어나면 그 뒤 갱신부터 시간을 소비한다. GameplayMode는 진행 중 효과와 마지막 예약 전하를 보관하고 CharacterScene의 Level 갱신 직후 after_update에서 완료·재검사·예약 실행을 처리한다. 이 단계에서 생성된 효과는 같은 프레임에 처음 출력한다. LinkArt는 승인 pixelfx 원본을 오프라인으로 구운72길이×12프레임을 장면 시작에 공유 로딩한다. 길이는1~32px 정수,36~64px의4px 간격,72~320px의8px 간격이다. 가까운 길이를 선택하고 중앙 기준 회전·가로 배율로 연결하며 세로 배율은 유지한다. 8px 미만은 광륜 왜곡을 피하려고 가로 배율도 유지하고 이론상 끝점 오차를0.25px 이내로 제한한다. 길이 선택에 따른 경로·가지 및 회전의 픽셀 차이는 사용자 허용 범위이며 원본과 화면 픽셀 일치를 주장하지 않는다. 현재 활성 거리보다 긴320px 초과의 품질은 미검증이다.

전하·전류 이미지 모두 최근접 필터를 명시하며 게임 중 픽셀 생성·프레임 업로드·개별 텍스처 생성은 없다. 효과 종료 시 프레임/아트 참조를 제거하고 모드 종료 때 공유 전류 참조를 비운 뒤 ImageStore가 텍스처를 해제한다. 현재 플레이어 전류는 재시작 금지 규칙으로 겹치지 않는다. 전체 효과 PNG는13.095MiB, 비압축 RGBA는59.74MiB이며 실제 프로세스/GPU 메모리 최대값과는 다르다. 전하·전류 규칙과 최신 성능·시각 차이·실제 SDL 검증은 [014 검증](../specs/014-baked-effects/verification.md)을 따른다.

전하 우클릭은 GameplayMode.on_event에서 커서 대신 activation_origin과의 거리로 후보를 정렬하고 클릭 반경 제한을 생략한다. view_bounds가 무효이면 선택하지 않는다. 후보 유효성·배치 순 동률·_teleport 및 pending_charge/after_update는 왼쪽 선택과 공유한다.

GameplayMode는 실제 이동 성공을 GameplayLevel.spend_charge에 전달한다. 소모 전하는 거리 활성화와 렌더에서 빠진다. 같은 좌표나 막힌 도착, 취소·실패한 예약은 소비 상태를 바꾸지 않는다. GameplayLevel은 몸통·별도 공격 접촉 시각을 피격 보호와 전하 이동 보호 중 늦은 만료 시점에 비교한다.

R은 SDL 커서 위치를 현재 창·출력·월드 좌표로 변환해 GameplayLevel.cast_charge에 전달한다. 기술 전하는 공유 ChargeArt를 사용하며 성공한 순간이동이나 메뉴 재시작에서 레벨 객체를 해제한다.

환경 전하가 소모된 뒤에는 Charge가 경과 시간을 기록하고 GameplayLevel이 대기 시간을 충족한 구역의 유효 후보를 찾는다. 성공하면 다른 위치에 새 Charge를 등록하고 소비 객체를 해제한다. 예전 객체를 가리키는 순간이동 예약은 새 전하로 이전되지 않는다. 장면 종료는 공유 ChargeArt 참조를 해제한다.

전투·순간이동 통합에서는 최신 action 반환 방식과 공격 시간 offset을 함께 유지한다. Character.teleport 성공 시 active_attack을 제거하며, CharacterScene은 전투 판정 완료 후 after_update를 호출한다. 사망 시 pending_charge를 비우고 진행 중 TeleportLink를 제거하며 입력을 차단한다. 메뉴 재시작은 TeleportLink 객체와 예약 및 이전 전하를 제거하고 환경 구역에 새 전하를 생성한다. 공유 텍스처는 재사용한다.

전하 소모 스프라이트는 TeleportLink의 도착점 좌표와 경과 시간을 공유한다. 검 적중 스파크는 적중을 검출한 시각의 검과 적 몸통 접점에서 SpriteEffect로 재생한다. 두 시트는 ImageStore에서 한 번 로드하고 최근접 필터로 그린다. 메뉴 재시작과 장면 교체는 남은 단발 효과를 정리하며 장면 종료 시 텍스처를 해제한다.

Character.visual_center는 연결의 경과 시간을 읽어 첫 프레임을 도착점에 맞춘다. GameplayMode는 다음 이동 시 표시 중심으로 전류를 시작하고 선택·판정에는 기존 물리 중심을 사용한다. 점프 상승 재생은 일반 점프 혹은 순간이동에서 실제로 부여한 상승 속도를 기준으로 한다.

## 배포 에셋 경로 관리

`CharacterScene.enter`는 `assets/effects/vignette.png`를 ImageStore에 로드한다. RegionScene도 같은 진입·그리기 경로를 상속한다. 월드·오프닝 뒤, 지도 전에 출력 크기 사각형으로 선형 보간하여 360행 월드 타깃에 합성하고 HUD·메뉴는 이후 출력한다. 카메라 변환을 사용하지 않으므로 흔들림과 분리되며 장면 종료 때 저장소가 해제한다. 제작용 `scripts/bake-effects/vignette.py`는 512×512 검정 RGBA 마스크를 만들며 게임에는 새 의존성이나 프레임별 픽셀 생성이 없다.

환경 에셋은 `assets/levels/environment/`의 components·structure·backgrounds로 역할을 구분한다. 수정 차수는 파일명 대신 출처 메타데이터에 보존한다. 미사용 여부는 동적 로딩·제작 입력도 조사하며 승인 원본과 검증 자료는 배포 자산 정리에서 보존한다.

## 일시정지와 공유 화면 설정

F8은 CharacterScene의 공통 이벤트 경로에서 새 `boss_test=True` 전원부 장면을 예약한다. RegionScene도 상속하며 오프닝·사망·정지 메뉴보다 먼저 처리한다. 키 반복과 이미 떠나는 장면은 무시한다. 새 장면 진입과 테스트 재시작은 같은 보스 앞 배치 함수를 사용하고 기존 장면 전환으로 이미지·메뉴·효과를 정리한다.

Windows의 Shift 처리에는 `engine/windows_accessibility.py`의 전경 창 키보드 훅을 사용한다. 고정 키가 꺼져 있고 Shift 단축키가 활성인 경우에만 좌우 Shift를 SDL 키 이벤트로 전달하고 OS 전달을 막는다. 설정은 조회만 하며 `SPI_SETSTICKYKEYS`·레지스트리 쓰기는 없다. 다른 전경 창의 입력은 통과시키고 포커스 상실 때 유지 상태를 비우며 엔진 finally에서 훅을 해제한다. 프로세스 종료 후 남을 Windows 설정 변경은 없다. 게임은 SDL 키 이벤트를 사용하며 이 경로는 OS의 Shift modifier 상태를 합성하지 않는다. [검증·제한](../specs/046-boss-test-hotkey/verification.md).

CharacterScene과 RegionScene은 PauseMenu가 보이는 동안 월드 갱신과 게임 입력을 차단하고 현재 화면 위에 메뉴를 그린다. GameplayMode.clear_input은 생성 유지 상태·순간이동 예약을 비우고 Character.clear_input으로 이동·행동 선입력을 정리한다. 진행 중 연결 효과는 멈춘 시점에서 재개한다. restart_from_pause는 기존 reset_combat와 카메라·장면 이동 상태 초기화를 연결한다. 타이틀 복귀는 장면 전환으로 게임과 메뉴 Canvas·이미지를 해제한다.

DisplaySettings는 타이틀과 일시정지에서 동일한 화면 모드·창 크기 조작을 제공한다. 엔진의 읽기 전용 windowed_size로 전체화면 해제 시 복구할 크기를 표시하며 기존 set_display 경로로 변경한다. 오프닝 Skip 버튼은 그대로 동작하고 Esc는 일시정지다. [검증](../specs/039-charge-controls/verification.md).

## 전투 반응 시간과 효과

`GameplayLevel.update`는 최대10ms로 나눠 전투를 갱신하고, `ImpactClock`은 감속·유지·복귀 곡선의 적분값을 월드 시간으로 전달한다. 피격 정지 동안 워든의 반동·보호 시계는 보류한다. 검보다 이른 공격 접촉은 먼저 피해로 처리한다. 정확히 동시인 치명타는 검을 우선한다. 입력 수집과 메뉴 시계는 전투 감속 밖에 있다.

`TransientEffect`는 스파크·방향성 파편·사체의 공통 정리 기준이다. 사체는 적 판정과 분리해 즉시 처치·방 체력 저장·셔터를 보존한다. 별도 지역 방 전환과 재시작은 일회 효과·감속·흔들림을 지운다. 연속 좌표인 전원부 내부 통로는 기존 효과를 이어간다. `GameplayLevel._show_sword_hit`은 피해 확정 시 일반 적중 또는 처치 흔들림을 선택하며 공격 시작은 흔들림을 생성하지 않는다. `ImpactShake`는 그리기 중 월드 카메라에만 오프셋을 더하고 지도·HUD 전에 복원하므로 입력 변환을 바꾸지 않는다.

몸체 섬광 마스크는 기존 PNG의 알파를 보존한 흰색 파생본이며 ImageStore가 원본과 함께 소유한다. Pillow는 제작에만 쓰고 게임 런타임은 기존 Pico2D를 유지한다. [현재 수치](systems/basic-enemy.md) · [검증](../specs/041-combat-impact/verification.md)
