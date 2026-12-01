---
description: 평일 하루 마무리 — 오늘 Claude Code 세션·claude.ai 정리분을 모아 GitHub에 올리고 노션(학습 기록·데일리)에 반영
argument-hint: "[YYYY-MM-DD (지난 날 정리할 때만)]"
---

# 하루 마무리 (/daily)

`REPO="${PAI_REPO:-$HOME/physical-ai-lab}"`. 모든 git 명령은 `git -C "$REPO" ...`.
먼저 `$REPO/CLAUDE.md`, `$REPO/docs/CONVENTIONS.md`, `$REPO/config/notion.json` 을 읽는다. 모든 내용은 한국어.

대상 날짜 `DAY` = `$ARGUMENTS` 가 있으면 그 날짜, 없으면 오늘(`TZ=Asia/Seoul date +%F`).

## 0단계 — 노션 연결 확인
1. 노션 MCP 도구(`notion-get-self`)로 연결된 워크스페이스 이름을 확인한다.
   - 이름이 `config/notion.json` 의 `workspace_name` 과 **다르면 노션 작업(1-B, 5단계)은 모두 건너뛰고** GitHub 작업만 한 뒤, 마지막에 "노션이 다른 워크스페이스에 연결되어 있음 — `/mcp` 에서 notion 재인증 필요"라고 알린다. 회사 공용 워크스페이스에는 절대 쓰지 않는다.
   - 노션 도구가 아예 없으면 같은 방식으로 건너뛰고 `claude mcp add --transport http --scope user notion https://mcp.notion.com/mcp` 설치를 안내한다.

## 1단계 — 오늘 한 일 모으기 (아무것도 쓰지 않음)
A. **터미널 세션**: `python3 "$REPO/scripts/collect_sessions.py" --date DAY` — 모든 폴더에서 한 Claude Code 세션의 요청·명령어·바뀐 파일·활동 시간.
B. **claude.ai 정리분**: 노션 `📚 학습 기록` 데이터 소스(`records.data_source_id`)에서 `깃 반영 = 📥 반영 대기` 인 행을 모두 가져와 각 페이지 본문까지 읽는다.
C. **저장소 변화**: `git -C "$REPO" status --short`, `git -C "$REPO" log --since="DAY 00:00" --until="DAY 23:59" --oneline`, 그리고 DAY 날짜로 만들어진 문서(`grep -rl "^date: DAY" "$REPO" --include=*.md`).
D. 세션 요약에 나온 다른 작업 폴더(`~/twin_ws` 등)가 git 저장소면 그 폴더의 DAY 커밋도 `git -C <폴더> log --since ... --oneline` 으로 본다 (그 저장소에는 아무것도 하지 않는다).

## 2단계 — 빠진 기록 채우기 (계획 → 확인 → 작성)
1. A·C를 비교해 **기록 문서가 없는 작업**을 찾는다. 예: 세션에서 에러를 30분 넘게 붙잡았는데 TS 문서가 없음, 수치 결과가 나왔는데 EXP가 없음, `/log` 를 안 한 세션.
2. B의 각 행을 어느 종류로 옮길지 정한다 (`config/notion.json` 의 `inbox_type_map` 기준: 개념 설명 → concept, 실험·수치 → exp, 에러 해결 → ts, 부품 → part, 그 밖 → log). 같은 주제 문서가 이미 있으면 새로 만들지 않고 이어 쓴다.
3. 아래 형식의 **계획 표**를 보여 주고 사용자 확인을 받는다.
   ```
   | # | 출처 | 내용 | 할 일 | 파일 |
   | 1 | 터미널 세션 2 (~/twin_ws) | WSL 노드 탐색 실패 해결 | 새 TS | troubleshooting/TS-004_… |
   | 2 | claude.ai 대화 정리 | MPC vs PID 비교 | 새 concept + labs | docs/concepts/mpc-vs-pid.md |
   ```
4. 승인되면 `python3 "$REPO/scripts/new_doc.py" <종류> ... --date DAY` 로 만들고 채운다.
   - claude.ai 정리분은 노션 본문을 옮기되 **본문에 없는 내용은 지어내지 않는다**. 확인 여부 표시(✅/⚠️)는 노션 본문을 따르고, 표시가 없으면 `⚠️ 대화에서 정리(실행 미확인)` 로 둔다. 문서 끝에 `> 출처: claude.ai 대화 정리 (노션 <페이지 URL>)` 를 남긴다.
   - 개념 노트면 `/concept` 규칙대로 `labs/<slug>/index.html` 실습 페이지도 만든다 (노션 본문에 아티팩트 링크가 있으면 링크도 남긴다).

## 3단계 — 데일리 로그 작성
`logs/YYYY/MM/DAY_daily.md` 가 없으면 `python3 "$REPO/scripts/new_doc.py" log "DAY 데일리" --slug daily --date DAY --tags daily` 로 만들고, 있으면 이어 쓴다. 내용:
```
## 오늘 한 일 (요약 3~5줄)
## 세션별 기록      ← collect_sessions 요약을 사람이 읽기 좋게 정리 (명령어 전체 목록은 넣지 않음, 핵심만)
## 오늘 만든·고친 기록  ← 문서 링크 목록 (EXP/TS/concept …)
## 공부 시간        ← 세션 활동 시간 합계(분). claude.ai 대화 시간은 사용자에게 물어 더함 (모르면 생략)
## 막힌 것 · 질문
## 내일 할 일 (1~3개)
```
`status: done`. 결과 표 원칙(✅/⚠️/❌)은 다른 로그와 같다.

## 4단계 — 검사 · 커밋 · 푸시
1. `python3 "$REPO/scripts/build_index.py" && python3 "$REPO/scripts/check_docs.py"` — 오류 0개까지 고친다.
2. `/ship` 과 같은 절차로 커밋 계획(성격별 묶음, 마지막에 `log: DAY 데일리`)을 보여 주고 **확인 후** 커밋 → `pull --rebase` → `push`.
3. 푸시한 커밋 해시 목록을 기억해 둔다. 커밋 링크 = `<github_repo_url>/commits/main?since=DAY&until=DAY` (원격 주소는 `git remote get-url origin` 으로 확인해 `config/notion.json` 값이 비어 있으면 대신 쓴다).

## 5단계 — 노션 반영 (0단계 통과 시에만)
1. **학습 기록 등록/갱신** — DAY 에 만들거나 바뀐 모든 기록 문서(데일리 포함)에 대해 `GitHub 경로` 로 기존 행을 찾고, 있으면 갱신·없으면 새로 만든다.
   - 제목 = frontmatter title (EXP/TS는 `EXP-004 · 제목`), 종류 = `type_map`, 상태 = `status_map`, 날짜, 프로젝트, 태그(없는 태그는 새 옵션으로), 출처 = `Claude Code 터미널`(claude.ai에서 옮긴 것은 `claude.ai 대화`), 깃 반영 = `✅ 반영됨`, GitHub 링크 = `<repo>/blob/main/<경로>`, 요약 = 문서 핵심 1~2문장.
   - 복습: 개념 노트·문제 해결·실험은 새로 만들 때 `복습 = 미복습`, `다음 복습일 = DAY + 1일`. 데일리·로그는 비워 둔다.
   - 본문은 문서 핵심 요약(10줄 이내) + GitHub 링크만 쓴다. 원문 전체를 복사하지 않는다 (원본은 GitHub).
2. **반영 대기 행 정리** — 2단계에서 옮긴 `📥 반영 대기` 행은 `깃 반영 = ✅ 반영됨`, `GitHub 경로/링크` 를 채운다. 옮기지 않기로 한 행은 그대로 두고 이유를 보고한다.
3. **데일리 행** — `📅 데일리` 에서 날짜 = DAY 행을 찾아 없으면 만든다: 제목 `DAY (요일)`, 업로드 `✅ 완료`, 한 줄 요약, 공부 시간(분), Claude Code 세션 수, 커밋 수, 커밋 링크, 내일 할 일, 관련 기록 = 1번의 행들.
4. **복습 알림** — `다음 복습일 ≤ DAY` 인 학습 기록 행을 찾아 목록으로 보여 준다. 사용자가 "복습함"이라고 하면 단계를 올린다: 미복습 → 1회 (다음날, 다음 복습일 +7일) → 2회 (1주 뒤, +30일) → 완료 (1달 뒤, 다음 복습일 비움).

## 6단계 — 보고 (짧게)
- GitHub: 커밋 n개, 새 문서 목록
- 노션: 학습 기록 n행 등록·갱신, 반영 대기 n건 처리, 데일리 행 링크
- 오늘 복습할 것 n개, 내일 할 일
- 확인 못 한 것(⚠️)이 있으면 마지막에 따로
