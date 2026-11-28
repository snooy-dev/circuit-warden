# 프로젝트 문서

이 폴더는 Circuit Warden의 장기 유지 문서다. main에는 실행 기반·게임프레임워크·스프라이트 실행·캐릭터 표시와 좌우 이동 검사가 포함돼 있다. 초기 실행 기반의 사용자 키 조작 확인과 현재 캐릭터의 사용자 직접 조작·품질 미확인을 구분하며 [진행 상태](progress.md)를 따른다.

## 읽는 순서

1. [진행 상태](progress.md): 목표, 구현 허가 여부, 다음 작업.
2. [게임 설계](game-design.md), [시스템 설계](systems/README.md): 의도와 규칙.
3. [기술 구조](architecture.md), [아트 기준](art-direction.md): 필요한 부분만.
4. 게임 기능 개발일 때만 활성 기능의 `specs/<feature>/spec.md`, `plan.md`, `tasks.md`, `verification.md`.

위 목록은 문서 탐색 순서다. 작업별 필수 문서는 [AGENTS.md](../AGENTS.md#작업-시작과-문서-선택)에서 선택한다.

레벨 환경 미술 작업은 [승인 시안 원본과 다섯 거리층 기준](level-depth-reference.md)을 먼저 참조한다. 원경·중간층·근경·플레이 면·초근경의 초점·명암·가림을 설명하며, 승인 원본 이미지를 Git에 함께 보관한다.

반복 스프라이트 생성·보정은 Spec Kit 문서를 작성하지 않는다. [아트 기준](art-direction.md)과 사용자 요청으로 작업하고 결과·검사는 채팅으로 보고한다. 워든 작업은 [파일 없이 읽는 비율·형태·명암·변형 규격](art-direction.md#워든-원화-기준) → [동작별 적용 범위](art-direction.md#동작별-적용-범위) → [현재 후보 상태](art-direction.md#현재-제작-상태)를 확인한다. 제작 지시에 문서 규격을 명시하며 과거 후보별 지시를 공통 디자인 기준으로 확대하지 않는다.

엔진·게임 구현은 PR #3 병합 커밋 `1e3b6ad`를 통해 main에 포함됐다. [008 계획](../specs/008-game-framework/plan.md)의 P1~P5 구현·검증을 통합했으며, 과거 구현 근거는 [008 검증 결과](../specs/008-game-framework/verification.md), 현재 실행·검사는 [tests 안내](../tests/README.md)를 따른다. main에는 idle·Run 기반 표시·이동이 연결돼 있으며 최종 게임 규칙은 별도다. 승인된 엔진/게임 API 경계와 game·tests 분류는 [기술 구조](architecture.md#코드-폴더-구조)를 따른다.

## 운영 원칙

- docs는 현재 기준, specs는 진행 중인 변경의 작업 문서다. 변경 이력은 Git 로그·diff로 확인한다.
- 제안·가정·미정·확정·대체·폐기와 미구현·구현 중·검증 완료를 구분한다.
- 승인된 규칙은 한 문서에서 소유하고 다른 곳은 참조한다.
- 결정 직후 기록 → 계획에 문서 영향 포함 → 구현 후 docs 갱신 → 증거와 함께 완료 판정한다.
- PPTX는 제안 자료다. 이번 설정은 원본 내용의 승인이나 재작성 작업이 아니다.
- 이전 내용을 수정·대체하고 폐기된 규칙과 해결된 질문은 제거한다. 현재 선택의 이유는 짧게 남기되 별도 결정 연표·변경일지를 쌓지 않는다.
- 완료 specs의 정리 조건과 미커밋 근거 보호는 [작업 규칙](../AGENTS.md)을 따른다.

[워크플로우](workflow.md), [도구 구성](tooling.md), [AGENTS.md](../AGENTS.md), [Constitution](../.specify/memory/constitution.md)를 함께 따른다.

스프라이트 표시·재생·이미지 수명은 [009 명세](../specs/009-sprite-runtime/spec.md)와 [통합 검증](../specs/009-sprite-runtime/verification.md)을 따른다.

캐릭터 출력·좌우 이동은 [010 명세](../specs/010-character-movement/spec.md)·[실행법](../specs/010-character-movement/quickstart.md)·[검증](../specs/010-character-movement/verification.md)을 따른다.

현재 기본 조작은 [시스템 규칙](systems/basic-gameplay.md), 기능 브랜치의 구현·검증은 [011 명세](../specs/011-basic-gameplay/spec.md)·[검증](../specs/011-basic-gameplay/verification.md)을 따른다. GameplayMode·A/D 이동·클릭 공격은 로컬 구현 상태이며 원격 게시/병합과 구분한다.
