# Quickstart

프로젝트 루트에서 `.\.venv\Scripts\python.exe main.py` 실행. A/D 방향 이동 후 J 또는 커서 좌우 클릭, Space 공중에서 좌우 클릭, 공중 S+J 또는 아래 클릭으로 확인한다. 청록·흰 검광에 붙은 짧은 연보라 방전이 한 번 표시되고 사라져야 한다.

자동 재생 검사는 `.\.venv\Scripts\python.exe -m unittest tests.integration.test_electric_slash`, SDL 화면은 `.\.venv\Scripts\python.exe -m tests.smoke.electric_slash_smoke --output-dir docs/figures/electric-slash`.
