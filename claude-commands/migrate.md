---
description: 기존 작업 자료(폴더·문서)를 분류해 저장소 구조로 옮김 — 계획 표를 먼저 보여 주고 승인 후 실행
argument-hint: "<원본 경로>"
---

# 기존 자료 이관

`REPO="${PAI_REPO:-$HOME/physical-ai-lab}"`. 먼저 `$REPO/CLAUDE.md`, `$REPO/docs/CONVENTIONS.md`, `$REPO/INDEX.md` 를 읽는다. 모든 내용은 한국어.

원본: `$ARGUMENTS` (없으면 `$REPO/_inbox`)

## 1단계 — 조사 (아무것도 옮기지 않음)
1. `find <원본> -type f | head -300` 과 파일 크기(`du -sh`)로 내용을 파악한다. 문서는 앞부분을 읽어 무엇인지 판단한다.
2. 각 자료를 분류한다.
   | 자료 | 가는 곳 |
   |---|---|
   | 성공·실패가 있는 시도 기록 | `projects/<p>/experiments/EXP-번호` (날짜 순으로 번호 매김) |
   | 에러 해결 메모 | `troubleshooting/TS-번호` |
   | 날짜별 작업 메모 | `logs/YYYY/MM/` (원래 날짜 유지 — `new_doc.py --date`) |
   | 이론 정리 · 실습 HTML | `docs/concepts/` + `labs/<slug>/` |
   | 부품 조사 | `docs/parts/<분류>/` |
   | 캡스톤 주간 발표 자료 | `capstone/weekly/` (해당 주차) |
   | 스크립트 몇 개 수준 코드 | `projects/<p>/src/` |
   | Unity 프로젝트 · ROS2 워크스페이스 · 대용량 데이터 | **옮기지 않음** — 별도 저장소 권장으로 표시 |
   | 팀 저장소 코드 · 비밀 정보 · 라이선스 불명 모델 | **옮기지 않음** |
3. **이동 계획 표**를 보여 준다: `원본 경로 | 새 경로 | 종류 | 날짜 | 비고(분할·병합·제외 이유)`. 50MB 넘는 파일과 날짜를 알 수 없는 파일은 따로 표시한다.
4. 사용자의 승인을 기다린다. 승인 전에는 파일을 만들거나 옮기지 않는다.

## 2단계 — 실행 (승인 후)
1. 원본은 **복사**만 한다 (지우거나 옮기지 않음).
2. 기록 문서는 `python3 "$REPO/scripts/new_doc.py" <종류> ... --date <원래 날짜>` 로 만들고 원래 내용을 템플릿 칸에 맞춰 옮긴다. 원문에 없는 내용은 지어내지 않는다 — 비는 칸은 "원본에 기록 없음".
3. 문서 끝에 `> 이관: <원본 경로> (YYYY-MM-DD)` 한 줄을 남긴다.
4. 프로젝트가 없으면 `new_doc.py project` 로 먼저 만든다.
5. `python3 "$REPO/scripts/build_index.py" && python3 "$REPO/scripts/check_docs.py"` — 오류가 0개가 될 때까지 고친다.
6. 옮긴 개수(종류별), 제외한 것과 이유, 제안 커밋 메시지(`chore: 기존 자료 이관 — <원본 이름>`)를 보고한다.
