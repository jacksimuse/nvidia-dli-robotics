---
description: 방금 한 시도를 실험 기록(EXP-번호)으로 남김 — 성공·실패 모두
argument-hint: "<프로젝트> [제목]"
---

# 실험 기록

`REPO="${PAI_REPO:-$HOME/physical-ai-lab}"`. 먼저 `$REPO/docs/CONVENTIONS.md` 를 읽는다. 모든 내용은 한국어.

인자: `$ARGUMENTS` — 첫 단어는 프로젝트 폴더 이름(`ls $REPO/projects`), 나머지는 제목. 프로젝트가 없거나 틀리면 목록을 보여 주고 고르게 한다.

1. 이번 대화에서 실험 조건(바꾼 변수·값), 실행 절차, 결과 수치를 모은다. 이전 실험과 비교할 수 있게 `ls $REPO/projects/<프로젝트>/experiments/` 로 직전 EXP를 읽어 기준값을 확인한다.
2. 생성:
   ```bash
   REPO="${PAI_REPO:-$HOME/physical-ai-lab}"; python3 "$REPO/scripts/new_doc.py" exp "<제목>" --slug <영문-슬러그> --project <프로젝트> --tags <태그>
   ```
3. 채우기
   - `status`: `success` / `failed` / `partial` / `wip` 중 하나. **실패도 그대로 기록**한다.
   - 환경 표에 시뮬레이터·ROS2·로봇·그리퍼 버전과 코드 커밋 해시(`git rev-parse --short HEAD`)를 적는다.
   - 결과는 숫자로 (성공률 n/N, 오차 mm, 시간 s). 숫자가 없으면 "측정 안 함"이라고 쓴다.
   - 스크린샷이 있으면 `projects/<프로젝트>/media/<EXP-번호>_*.png` 로 복사하고 문서에 링크.
   - "원인 분석"은 확인된 원인과 추정을 구분해서 쓴다 (추정은 "추정:"으로 시작).
   - `related` 에 이전 EXP·관련 TS 번호를 넣는다.
4. `python3 "$REPO/scripts/build_index.py" && python3 "$REPO/scripts/check_docs.py"`
5. 파일 경로와 제안 커밋 메시지(`exp(<프로젝트>): EXP-번호 <요약>`)를 보여 준다. 커밋은 하지 않는다.
