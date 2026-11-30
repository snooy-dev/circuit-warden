# 검증: 배포 에셋 정리

검증일: 2026-11-29

## 변경과 판정

- 게임·제작 입력·승인 근거와 무관한 레벨 PNG 366개, 12,930,870바이트(약 12.3MiB)를 제거했다. 삭제 경로는 이 변경의 Git diff에 보존한다.
- 환경 버전 폴더와 시작 연출 파일 49개를 용도별 경로로 옮겼다. 이동 직후 49개 모두 SHA-256 일치. 그 뒤 `board-opening-art.json`의 현재 이미지 참조만 갱신했다. PNG 42개는 모두 바이트 동일하다.
- 현행 이름은 `assets/levels/environment/{components,structure,backgrounds,provenance}` 및 `power-supply/power-inlet-terminals.png`, `board-opening-art.json`이다. 구형 `power-inlet.png`·`opening-art.json`은 별도 원본·출처이므로 덮어쓰지 않았다.
- `*-fix.*`는 Git 관리 배포 에셋에 없었다. 과거 승인·검증 자료의 버전명은 비교 식별자이므로 보존했다.

## 자동 검사

1. 정리 전 `ImageStore.load` 추적: 실제 main 타이틀·오프닝, 네 구역 39실·212시점에서 PNG 195개 확인. 정적 Python/JSON 참조와 보관 art/의 제작 입력을 함께 검토했다.
2. 정리 후 `.\.venv\Scripts\python.exe -B tmp/asset-cleanup/trace.py --output tmp/asset-cleanup/after-trace.json`: SDL dummy/audio dummy/software로 타이틀·오프닝 및 39실·212시점 그리기 통과. 이미지 195개·폰트 2개 총 197개 로드. 변경 매핑을 적용한 전후 이미지 집합이 정확히 일치했다. 재현 코드는 [asset_loading_smoke.py](../../tests/smoke/asset_loading_smoke.py)에 보존했다(동일 코드, 모듈 설명만 한국어 변경).
3. Python 인라인 검사: 이전 `asset_path`와 새 함수의 4구역·198개 경로 조합이 이동 매핑과 일치하고 모든 반환 경로가 존재했다.
4. 삭제 목록에 실사용 추적 파일과 기존 미커밋 파일이 포함되지 않음을 확인. 기존 미커밋 11개 중 9개는 바이트 일치, 문서 2개는 선행 추가 문구를 모두 보존했다.
5. 변경 제작·검사 스크립트 AST 구문 검사와 `git diff --check` 통과. 이동 PNG 42개 해시 재확인 통과.

## 보존 범위와 문서

- 전하·적 원본, 라이선스, 승인 art/, 검증 화면, 제작 입력과 출처 JSON은 유지한다. 오래된 파일도 제작 스크립트가 입력으로 읽으면 남긴다. `map.json`의 제작용 이미지 참조와 관련 fracture 자산도 보존한다.
- 과거 검증 JSON의 파일 목록과 해시는 당시 관찰 기록이다. 현재 배포 목록으로 다시 쓰지 않는다.
- 아트 기준·아키텍처·진행 상태와 환경 감사 문서 및 036의 실제 링크를 새 경로에 맞췄다. 게임 설계·규칙·이미지 내용은 변경하지 않았고 README는 수정하지 않았다.
- 사전 analyze: FR-001~004와 성공 기준이 작업 목록에 모두 대응하며 충돌 없음. 완료 converge: 삭제·이름 변경·보존·검증·문서 요구에 남은 구현 누락 없음.

## 미실행·제한

실제 표시 창의 육안 관찰·사용자 플레이·전체 회귀는 실행하지 않았다. 이번 검사는 경로 누락과 이미지 불변 확인이며 미술 평가나 게임 전체 완료 판정이 아니다. 과거 제작 파이프라인 전체 재생성은 실행하지 않았다.

## art 전체 추적 제외 (2026-11-30)

- 사용자 승인: 게임용 파일을 assets/로 이동하고 art/ 전체 제외. feature/art-git-cleanup에서 정리했다.
- 원인: 로컬 `.git/info/exclude`에 `/art/`가 있으나 이미 추적된 파일에는 효력이 없다. 최초 확인된 추가는 9f59ab1(2026-11-27)이며, 이후 문서에 게임용 경로 추적 예외가 있었다. 실제 최초 add 명령과 당시 exclude 상태는 Git 이력만으로 알 수 없다.
- 게임용 20개 파일을 assets/warden/에 바이트 동일하게 보존했다. 원래 art 파일 315개 모두 로컬에 유지하고 `git rm -r --cached --quiet -- art`로 추적만 해제했다.
- `.gitignore`의 `/art/`, AGENTS의 강제 추가 금지, 아트 기준·도구 구성·아키텍처·progress와 제작 스크립트 8곳을 갱신했다. README와 과거 specs의 당시 경로는 변경하지 않았다. art 문서 링크는 로컬 자료이며 새 checkout에는 제공되지 않는다.
- `.\.venv\Scripts\python.exe -m unittest tests.integration.test_character_scene.CharacterSceneTests.test_real_asset_draw_and_fresh_scene_lifetime`: 1개 통과. 실제 SDL 소프트웨어 렌더러로 새 경로의 클립 로딩·그리기·장면 수명을 확인했다.
- 게임 Python 인라인 검사: 이전 315개 파일 SHA-256 보존, 새 20개 파일 SHA-256 일치, WARDEN_MOTIONS 18종 시트 경로 존재, `git ls-files art` 0개, `git check-ignore -q art/new-file.png` 성공, 변경 Python AST 구문 검사 통과. 첫 검사 스크립트에서 기본 cp949로 JSON을 읽어 실패했고 utf-8 명시 후 전체 검사를 재실행해 통과했다.
- `git diff --check`, `git diff --cached --check`: 통과.
- 사전 대조: FR-005/006과 T009~T012가 보존·경로·추적 정책·검증에 대응한다. 완료 대조: 해당 요구에 누락 없음.
- 실제 표시 창 관찰·사용자 플레이·전체 회귀·제작 스크립트 전체 재생성은 경로와 바이트만 변경한 이번 범위에서 미실행. 과거 커밋의 art 내용은 남으며 이력 재작성과 원격 push·PR·병합은 수행하지 않았다.
