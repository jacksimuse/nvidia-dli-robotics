---
description: 방금 해결한(또는 막힌) 문제를 문제 해결 기록(TS-번호)으로 남김
argument-hint: "[제목]"
---

# 문제 해결 기록

`REPO="${PAI_REPO:-$HOME/physical-ai-lab}"`. 먼저 `$REPO/docs/CONVENTIONS.md` 를 읽는다. 모든 내용은 한국어.

1. **중복 확인** — 에러 메시지의 핵심 문구로 `grep -ril "<핵심 문구>" $REPO/troubleshooting/` 를 실행한다. 같은 문제가 있으면 새로 만들지 말고 그 문서에 "재발 기록" 절을 추가한다.
2. 생성:
   ```bash
   REPO="${PAI_REPO:-$HOME/physical-ai-lab}"; python3 "$REPO/scripts/new_doc.py" ts "<제목>" --slug <영문-슬러그> --project <프로젝트|general> --tags <태그>
   ```
   제목은 `$ARGUMENTS` 가 있으면 그것, 없으면 "증상 — 원인" 형태로 짓는다. 예: `WSL ROS2 노드 목록 비어 있음 — 탐색 범위 설정`.
3. 채우기
   - 증상: 에러·로그 **원문 그대로** (자르지 말고 핵심 줄 포함).
   - 해결: 실제로 실행한 명령·바꾼 설정을 그대로. 효과 없던 시도는 "시도했지만 안 된 것"으로.
   - `status`: 해결 확인 → `solved`, 우회만 → `workaround`, 아직 → `open`.
   - 검색 키워드: 다음에 같은 에러를 grep으로 찾을 수 있는 문구.
4. 이번 세션 로그가 있으면 그 로그의 "막힌 것 · 해결"에 TS 링크를 추가한다.
5. `python3 "$REPO/scripts/build_index.py" && python3 "$REPO/scripts/check_docs.py"` 후 경로와 커밋 메시지 제안(`ts(<범위>): TS-번호 <요약>`).
