# Verification — 회로 사운드

2026-12-12 Windows에서 게임용 .venv를 시스템의 설치된 의존성(pico2d 1.5.1, transitions 0.9.3)을 참조하도록 만들었다. 전역 패키지는 바꾸지 않았다.

- FR-001~003 — `.venv/Scripts/python.exe scripts/bake_audio.py`로 음악 4곡과 효과음 20개를 제작했다. `.venv/Scripts/python.exe -m tests.smoke.audio_smoke`로 전체 WAV 형식·비무음·최대 진폭을 확인했다. 음악 4곡의 마지막과 첫 표본 차이는 132~225였다. 실제 WASAPI에서 곡별 재생, 효과음 로딩, 베기와 타격 동시 재생, 타격 채널 교체, 정지 메뉴 음량 전환과 종료 후 무재생을 확인했다.
- FR-001~003 — `.venv/Scripts/python.exe -m unittest tests.integration.test_audio` 4개 통과. 실제 게임 판정과 모의 믹서로 헛스윙·적중·무적·보스 전환·정지·사망·자원 해제와 장치 부재 경로를 검사했다.
- FR-002 — `.venv/Scripts/python.exe -m unittest tests.integration.test_combat_impact tests.integration.test_boss_test_hotkey tests.integration.test_pause_menu tests.integration.test_charge_scene` 47개 통과. 이후 타격 채널 분리에는 위 오디오 검사와 실제 믹서 검사를 다시 실행했다.
- [기술 구조](../../docs/architecture.md#게임-사운드)와 [진행 상태](../../docs/progress.md)를 갱신했다. 게임 규칙은 유지했다. `git diff --cached --check`로 공백을 확인했다.
- 화면 변경이 없어 실제 창 관찰과 전체 회귀는 선택하지 않았다. 믹서 출력 확인과 별도로 사용자 장치에서의 체감 음량·음색과 장시간 반복 청취는 미확인이다.

## 순간이동 음색 보정

FR-002의 순간이동 효과음에서 높은 상승음을 빼고 0.1초 연결 종료에 맞춰 압축음과 저음 충격을 합성했다. `.venv/Scripts/python.exe scripts/bake_audio.py`는 효과음 생성 후 변경 대상 밖인 boss.wav 쓰기에서 권한 오류로 멈췄다. `.venv/Scripts/python.exe -c "exec(open('.venv/warp_test.py').read())"`로 effects()를 임시 폴더에서 재실행해 배포 효과음 20개와 바이트 일치를 확인했다. 기존 대비 warp.wav만 달라졌으며 최대 진폭 시점은 0.097초였다. `.venv/Scripts/python.exe -m tests.smoke.audio_smoke`의 WASAPI 재생과 `git diff --check` 통과. 재생 코드와 구조 변경이 없어 기존 동작 검사와 docs를 유지했다. 사용자 청취 평가는 남아 있다.

## 전하 순간이동의 출발음과 방전

FR-002의 첫 78ms를 60Hz 전원음과 배음으로 합성했다. 18ms 무음 뒤 0.1초 연결 종료에 접점 방전과 저음 충격을 맞췄다. `.venv/Scripts/python.exe -c "exec(open('.venv/build_warp.py').read())"`로 effects()를 임시 출력해 다른 19개 음원의 일치를 확인하고 warp.wav만 교체했다. 같은 방식으로 `.venv/check_warp.py`를 실행해 재합성 일치와 무음 구간을 확인했다. `.venv/Scripts/python.exe -m tests.smoke.audio_smoke`의 WASAPI 재생과 공백 검사 통과. 재생 코드와 기술 구조는 유지했다. 실제 청감은 사용자 확인 전이다.

## FR-004 보스의 예고와 공격

- `.venv/Scripts/python.exe .venv/boss_rebuild.py`로 임시 폴더에서 scripts/bake_audio.py를 실행해 전체 WAV 31개의 바이트 일치를 확인했다. 공격음 7개 추가, 2개 교체다. `.venv/Scripts/python.exe -m tests.smoke.audio_smoke`로 WASAPI에서 음악 4곡과 효과음 27개를 확인했다.
- 첫 과부하 검사에서는 무적 상태여도 투사체 접촉 시 후속 발사가 중단돼 2발만 재생됐다. 방향 고정 후 건너가는 사례와 접촉으로 취소되는 사례를 분리했다. 아래 표적 6개가 통과했다.

```powershell
.venv/Scripts/python.exe -m unittest tests.integration.test_audio.SceneAudioTests.test_boss_patterns_and_overloaded_volley tests.integration.test_audio.SceneAudioTests.test_contact_cancels_followup_shot_sound tests.integration.test_audio.SceneAudioTests.test_boss_pause_death_and_release tests.unit.test_enemy_combat_quality.EnemyCombatQualityTests.test_overloaded_volley_uses_locked_height_order_and_exact_launch_offsets tests.unit.test_enemy_combat_quality.EnemyCombatQualityTests.test_threshold_waits_for_locked_attack_and_opens_once tests.unit.test_enemy_combat_quality.EnemyCombatQualityTests.test_waves_move_outward_and_sweep_thin_obstacle_before_stagger
```

- `.venv/Scripts/python.exe -c "exec(open('.venv/boss_mix.py').read().split('for n in (')[0]); add('hurt',6.59,71); print(max(map(abs,dst)))"`로 음악·착지·피격 동시 재생을 모사했다. 최초 최대 진폭 34354에서 착지음 조정 후 31434로 16비트 범위에 들어왔다. 해당 조합만 확인했다.
- 기술 구조와 진행 상태를 갱신하고 `git diff --cached --check`로 공백을 검사했다. 화면·조작 변경이 없어 창 검사와 전체 회귀는 선택하지 않았다. 위압감은 사용자 청취 전이다.
