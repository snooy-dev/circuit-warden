# Verification: 플레이와 제작 도구의 경계 동작

## 제작 도구

- 도구 Python으로 `-m unittest`에 `tests.test_comfy_media.ComfyMediaTests`의 `test_failed_video_validation_and_crash_recovery_keep_only_verified_output`, `test_cached_result_integrity_and_existing_sprite_caller`, `test_timeout_then_resume_uses_only_existing_prompt_id`를 지정해 3개 통과. 실제 FFmpeg 9프레임 영상을 사용했다. 작업 상태 쓰기 실패, 이전 저장 순서의 완료 파일, 손상 파일과 시간초과를 검사했다. 새 GPU 생성은 실행하지 않았다.
- 도구 Python으로 `scripts/bake-power-supply-art/build.py`의 출력을 임시 디렉터리에 지정해 투명 릴레이와 PCB 원본 누락을 각각 주입했다. 두 실패에서 기존 출력 바이트가 보존됐다. 정상 입력으로 생성한 PNG 8개와 제작 정보 1개의 SHA-256은 기존 자산과 일치했다. 최종 파일 교체 도중의 OS 강제 종료는 검사하지 않았다.
- 게임 Python 별도 프로세스에서 `scripts/survey-levels.py`, `scripts/check-level-art.py`, `tests/smoke/environment_opacity_smoke.py`를 불러오기 전후의 SDL 드라이버 환경 변수와 명령행 인수가 일치했다.
