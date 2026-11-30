# Data Model

두 Aseprite frames의 rect·duration과 meta.pixelfx.pivot을 SpriteClip으로 읽는다. 효과만 기존 공격 준비·타격·복귀 경계로 시간 매핑한다. Character의 보조 SpritePlayer는 그리기 시 현재 공격 elapsed를 샘플링한다. 별도 수명 상태는 없으며 ImageStore가 텍스처를 소유한다. 아래 적중 정지에는 F2를 사용한다.
