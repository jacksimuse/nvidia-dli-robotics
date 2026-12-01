---
description: 이번 작업 세션을 정형화된 작업 로그로 Physical AI Lab 저장소에 정리
argument-hint: "[제목(선택)]"
---

# 작업 세션 로그 정리

기록 저장소 위치는 `${PAI_REPO:-$HOME/physical-ai-lab}` 이다. 모든 Bash 명령 앞에 `REPO="${PAI_REPO:-$HOME/physical-ai-lab}";` 를 붙여 쓴다.
먼저 `$REPO/CLAUDE.md` 와 `$REPO/docs/CONVENTIONS.md` 를 읽고 규칙을 따른다. 답변과 문서는 모두 한국어.

## 순서

1. **돌아보기** — 이번 대화에서 한 작업을 정리한다. 지금 작업 폴더가 git 저장소면 `git status --short` 와 `git diff --stat` 으로 바뀐 파일을 확인한다.
2. **제목·프로젝트 정하기** — 제목은 `$ARGUMENTS` 가 있으면 그대로, 없으면 작업 내용으로 짓는다. 프로젝트는 `ls $REPO/projects` 의 폴더 이름 중 하나, 해당 없으면 `general`.
3. **같은 날 로그 확인** — `ls $REPO/logs/$(date +%Y/%m)/` 에 오늘 같은 주제 로그가 있으면 새로 만들지 말고 그 파일에 이어 쓴다.
4. **문서 생성**
   ```bash
   REPO="${PAI_REPO:-$HOME/physical-ai-lab}"; python3 "$REPO/scripts/new_doc.py" log "<제목>" --slug <영문-슬러그> --project <프로젝트> --tags <태그1,태그2>
   ```
   출력된 경로의 템플릿 칸을 모두 채운다. 빈 칸은 지운다.
5. **작성 원칙**
   - 결과 표: 실제로 실행해 확인한 것만 `✅ 확인됨`, 코드만 쓴 것은 `⚠️ 작성만 함(미확인)`, 실패는 `❌`.
   - 명령어·에러 메시지·파라미터 값·버전은 원문 그대로 코드 블록에.
   - 약어는 처음 나올 때 전체 이름을 괄호로.
   - 30분 이상 막힌 문제가 있었으면 `/trouble` 과 같은 방식으로 TS 문서를 따로 만들고 로그에서 링크.
   - 수치 결과가 나온 시도가 있었으면 EXP 문서를 따로 만들고 로그에서 링크.
   - 프로젝트 README의 "진행 현황" 표에 한 줄 추가한다.
6. **검사**
   ```bash
   REPO="${PAI_REPO:-$HOME/physical-ai-lab}"; python3 "$REPO/scripts/build_index.py" && python3 "$REPO/scripts/check_docs.py"
   ```
7. **보고** — 만들거나 고친 파일 목록과 제안 커밋 메시지(`log: YYYY-MM-DD <요약>`)를 보여 준다. 커밋·푸시는 하지 않는다 (`/ship` 에서 한다).
