---
description: 캡스톤 주간 정복 주제 기록(월 선언 · 화 공유 · 수 연결 · 목 브리핑 · 금 정리)을 만들거나 이어 씀
argument-hint: "[주제] (없으면 이번 주 문서를 이어 씀)"
---

# 캡스톤 주간 정복 기록

`REPO="${PAI_REPO:-$HOME/physical-ai-lab}"`. 모든 내용은 한국어.

1. 이번 주 ISO 주차(`date +%G-W%V`) 문서가 `$REPO/capstone/weekly/` 에 있는지 확인한다.
   - **없고** `$ARGUMENTS` 에 주제가 있으면 생성:
     ```bash
     REPO="${PAI_REPO:-$HOME/physical-ai-lab}"; python3 "$REPO/scripts/new_doc.py" weekly "<주제>" --slug <영문-슬러그> --project general --tags <태그>
     ```
   - **있으면** 그 문서를 연다.
2. 오늘 요일에 맞는 칸을 채운다 (`date +%u`: 1 월 ~ 5 금).
   - 월: 주제 · 선택 이유 · 캡스톤 연결점 · 완료 기준 → `status: wip`
   - 화: 새로 안 것 · 막힌 것 · 질문
   - 수: 다른 파트(Vision · Sim · RL · Data · 조장)와의 연결점 · 논의 질문
   - 목: 문제 → 기존 해법 → 한계 → 새 해법 → 새 한계 → 캡스톤 연결 (발표용으로 간결하게)
   - 금: 완료 기준 달성 여부 · 다음 정복 과제 후보 1~3개 → 달성 시 `status: done`
3. 이번 주에 쓴 로그·실험·개념 노트를 `INDEX.md` 에서 찾아 "관련 기록"에 링크한다.
4. `python3 "$REPO/scripts/build_index.py" && python3 "$REPO/scripts/check_docs.py"` 후 커밋 메시지 제안(`weekly: <주차> <주제>`).
