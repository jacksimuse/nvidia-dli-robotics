# Claude Code 이어서 작업 — 로컬 규칙 맞추기 (한 번만)

`resume_ubuntu.sh` 를 실행한 뒤, `claude` 에서 "tools/local-setup/RESUME_PROMPT.md 를 읽고 그대로 진행해 줘" 라고 하면 이 파일대로 진행한다. 모든 보고는 한국어.

1. `tools/local-setup/UPDATE_LOCAL.md` 의 2절(CLAUDE.md)과 3절(claude-commands/daily.md)을 반영한다.
   - **지금 로컬 파일을 먼저 읽고** 그 위에 더한다. 사용자가 고친 부분은 지우지 않는다. 바꾼 곳을 diff 로 보여 준다.
   - 1절(config/notion.json) · 4절(/visualize) · 5절(도구 설치)은 `resume_ubuntu.sh` 가 이미 했다 — 확인만.
2. 노션 MCP 로 `notion-get-self` → 워크스페이스가 「최재훈님의 워크스페이스」인지 확인.
3. 확인되면 이렇게 보고하고 끝낸다:
   - 저장소 최신 커밋 · 사이트 빌드 상태
   - 오늘 쓸 명령: 작업 중 `/log` `/exp` `/trouble` `/concept` · 일차 노트 손볼 때 `/visualize <번호>` · 마무리 `/daily`
   - 남은 일: 화면 캡처 (Day 07 `assets/` 캡처 자리), 저장소 공개 · Pages 켜기 (사용자가 결정)

이 파일들(`tools/local-setup/`)은 GitHub 에 남아 있어도 되는 안내용이다. 실제 로컬 도구(`claude-commands/` · `config/` · `CLAUDE.md`)는 계속 로컬 전용.
