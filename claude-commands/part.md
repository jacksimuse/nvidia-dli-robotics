---
description: 로봇 부품을 그림이 포함된 부품 카드로 정리
argument-hint: "<분류> <부품 이름>"
---

# 부품 카드

`REPO="${PAI_REPO:-$HOME/physical-ai-lab}"`. 먼저 `$REPO/docs/CONVENTIONS.md` 를 읽는다. 모든 내용은 한국어.

인자: `$ARGUMENTS` — 첫 단어는 분류(`actuator` `sensor` `gripper` `compute` `drive` `mechanical` 또는 새 분류), 나머지는 부품 이름.

1. `ls $REPO/docs/parts/*/` 로 중복 확인 후 생성:
   ```bash
   REPO="${PAI_REPO:-$HOME/physical-ai-lab}"; python3 "$REPO/scripts/new_doc.py" part "<부품 이름 (약어 → 전체 이름)>" --slug <영문-슬러그> --category <분류> --tags <태그>
   ```
2. **그림은 필수** — 글만으로는 이해가 어렵다.
   - 구조·동작 원리 그림은 직접 SVG로 그려 `docs/parts/<분류>/img/<slug>_principle.svg` 로 저장한다 (텍스트 라벨은 한국어).
   - 제조사 사진을 쓸 때는 라이선스를 확인할 수 없으면 파일로 넣지 말고 링크로만 남긴다.
   - 모든 그림 아래에 `*출처: ...*` 를 적는다 (직접 그린 그림은 "직접 작성").
3. 사양 표는 "사양 / 의미 / 보통 범위" 세 칸으로, 데이터시트를 처음 보는 사람이 읽을 수 있게 쓴다.
4. "로봇에서 어디에 쓰이나"에 DEUX · 협동로봇 · AMR(Autonomous Mobile Robot) 중 해당 예시를 넣는다.
5. `python3 "$REPO/scripts/build_index.py" && python3 "$REPO/scripts/check_docs.py"` 후 경로와 커밋 메시지 제안(`part(<분류>): <부품>`).
