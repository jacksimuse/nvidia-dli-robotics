# 데일리 · 노션 추가본 (physical-ai-lab 용)

오전에 만든 `physical-ai-lab` 저장소에 **평일 하루 마무리(`/daily`)와 노션 동기화**를 더하는 파일 묶음입니다.
압축을 저장소 위에 그대로 풀면 같은 경로로 들어갑니다.

| 파일 | 새로 / 교체 | 내용 |
|---|---|---|
| `claude-commands/daily.md` | 새로 | `/daily` — 세션 수집 → 빠진 기록 → 데일리 로그 → 커밋·푸시 → 노션 반영 |
| `claude-commands/notion-sync.md` | 새로 | `/notion-sync` — 저장소 전체를 노션 학습 기록과 맞춤 (처음 한 번 · 밀렸을 때) |
| `scripts/collect_sessions.py` | 새로 | 그날 모든 폴더의 Claude Code 세션(`~/.claude/projects/*.jsonl`)을 요약 |
| `scripts/session_status.sh` | **교체** | 기존 상태 요약 + 평일 "오늘 데일리 아직" · "어제 건너뜀" 알림 |
| `scripts/install_daily_addon.py` | 새로 | CLAUDE.md 규칙 추가 · 권한 추가 · 전역 훅 등록 · 명령 연결 |
| `config/notion.json` | 새로 | 노션 허브·데이터베이스 ID, 종류·상태 이름 대응표 |
| `docs/DAILY_GUIDE.md` | 새로 | 평일 매일 업로드 가이드 (노션 허브에도 같은 내용) |

## 설치
```bash
cd ~ && unzip -o pai-daily-addon.zip -d physical-ai-lab   # 저장소 폴더에 같은 경로로 풀림
cd ~/physical-ai-lab && python3 scripts/install_daily_addon.py
claude mcp add --transport http --scope user notion https://mcp.notion.com/mcp
claude            # → /mcp → notion 로그인 (최재훈님의 워크스페이스) → /notion-sync
```
그다음 `config/notion.json` 의 `github_repo_url` 을 내 저장소 주소로 고치고, 이 변경을 `/ship` 으로 올립니다
(커밋 예: `chore: 데일리·노션 동기화 추가`).
