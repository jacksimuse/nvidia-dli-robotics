---
description: 이론 개념을 상세 개념 노트 + 실습 페이지(labs)로 정리
argument-hint: "<개념 이름>"
---

# 개념 노트 + 실습 페이지

`REPO="${PAI_REPO:-$HOME/physical-ai-lab}"`. 먼저 `$REPO/CLAUDE.md` 를 읽는다. 모든 내용은 한국어.

개념: `$ARGUMENTS`

1. `ls $REPO/docs/concepts/` 로 같은 개념 노트가 있는지 본다. 있으면 그 문서를 보강하고, 없으면 생성:
   ```bash
   REPO="${PAI_REPO:-$HOME/physical-ai-lab}"; python3 "$REPO/scripts/new_doc.py" concept "<개념 이름>" --slug <영문-슬러그> --tags <태그>
   ```
2. **설명 방식 (반드시 지킬 것)**
   1. 의미 정의부터 시작해 번호 붙인 단계로 차근차근 유도한다.
   2. 중간 계산(대입·전개)을 생략하지 않고 한 줄씩 보여 준다. 수식은 `$...$` / `$$...$$` (GitHub 수식 문법).
   3. 같은 결과를 다른 방법으로도 증명해 연결한다.
   4. 부호·순서·좌표계 방향처럼 헷갈리는 부분은 "왜 그런지" 따로 짚는다.
   5. 구체적인 숫자 예시로 직접 확인한다.
   6. 로봇 제어(DEUX · ROS2 · MoveIt2)에서 어디에 쓰이는지 연결한다.
   7. 끝에 이해도 확인 문제(정답은 접어 두기)와 다음 주제를 제안한다.
   - 약어는 전체 이름을 괄호로 병기한다.
3. **실습 페이지** — `$REPO/labs/<slug>/index.html` 을 만들거나 업데이트한다.
   - 외부 라이브러리 없이 HTML 한 파일 (CSS·JS 포함). 슬라이더로 값을 바꾸면 그림·숫자가 바로 바뀌는 형태.
   - 개념 노트의 숫자 예시를 기본값으로 넣어 문서와 같은 결과가 나오게 한다.
   - 페이지 위쪽에 개념 노트로 가는 링크를 둔다.
4. `python3 "$REPO/scripts/build_index.py" && python3 "$REPO/scripts/check_docs.py"` 후 파일 경로와 커밋 메시지 제안(`concept: <개념> 노트·실습 페이지`).
