---
description: 저장소 기록 전체를 노션 학습 기록과 맞춤 — 처음 한 번, 또는 /daily 를 며칠 건너뛰었을 때
argument-hint: "[--since YYYY-MM-DD]"
---

# 노션 전체 동기화 (/notion-sync)

`REPO="${PAI_REPO:-$HOME/physical-ai-lab}"`. `$REPO/config/notion.json` 을 읽는다. 모든 내용은 한국어.
**GitHub가 원본**이다. 이 명령은 노션만 고치고 저장소 파일·커밋은 건드리지 않는다.

1. `notion-get-self` 로 워크스페이스 이름이 `workspace_name` 과 같은지 확인한다. 다르면 즉시 멈춘다.
2. 저장소의 기록 문서 목록을 만든다:
   ```bash
   cd "$REPO" && python3 -c "
   import sys; sys.path.insert(0,'scripts')
   from frontmatter import iter_docs
   for rel, m, _ in iter_docs(): print(rel, '|', m.get('type'), '|', m.get('date'), '|', m.get('status'), '|', m.get('title'))"
   ```
   `$ARGUMENTS` 에 `--since 날짜` 가 있으면 그 날짜 이후 문서만.
3. 노션 `📚 학습 기록` 전체 행의 `GitHub 경로` 를 가져와 비교한다.
   | 경우 | 처리 |
   |---|---|
   | 저장소에만 있음 | 새 행 (`/daily` 5-1단계 규칙과 같은 속성) |
   | 둘 다 있음, 제목·상태가 다름 | 노션 행 속성 갱신 (복습 단계·다음 복습일은 건드리지 않음) |
   | 노션에만 있음, 깃 반영 = ✅ 반영됨 | 파일이 지워졌거나 옮겨진 것 — 목록으로만 보고 (지우지 않음) |
   | 깃 반영 = 📥 반영 대기 | 건드리지 않음 — `/daily` 에서 처리한다고 안내 |
4. 바꿀 내용을 표로 먼저 보여 주고(새 행 n · 갱신 n · 확인 필요 n) 확인 후 반영한다. 행이 많으면 한 번에 최대 50개씩.
5. `logs/*/*/*_daily.md` 가 있는 날 중 `📅 데일리` 행이 없는 날은 데일리 행도 만든다 (공부 시간은 그 날 데일리 로그의 값).
6. 결과를 보고한다.
