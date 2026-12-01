---
description: 기록 저장소를 검사하고 규칙에 맞는 메시지로 커밋·푸시 (사용자 확인 후)
argument-hint: "[커밋 메시지(선택)]"
---

# 검사 → 커밋 → 푸시

`REPO="${PAI_REPO:-$HOME/physical-ai-lab}"`. 모든 명령은 `git -C "$REPO" ...` 로 실행한다. 모든 내용은 한국어.

1. `python3 "$REPO/scripts/build_index.py"` 후 `python3 "$REPO/scripts/check_docs.py"`. **오류가 있으면 여기서 멈추고** 오류 목록과 고칠 방법을 보여 준다.
2. `git -C "$REPO" status --short` 와 `git -C "$REPO" diff --stat` 으로 바뀐 내용을 확인한다.
   - `.env`, 키 파일, 50MB 넘는 파일, `_inbox/` 가 들어 있으면 멈추고 알린다.
3. 변경을 성격별로 묶어 커밋 계획을 만든다 (`docs/CONVENTIONS.md` 6절 형식). 예:
   ```
   1) exp(isaac-sim-franka-pick-place): EXP-004 큐브 질량 0.05kg 파지 실패   ← projects/.../EXP-004_*.md, media/EXP-004_*.png
   2) log: 2026-12-01 파지 마찰 튜닝                                        ← logs/2026/12/...
   3) chore: 목차 갱신                                                    ← INDEX.md, README.md
   ```
   `$ARGUMENTS` 가 있으면 한 커밋으로 그 메시지를 쓴다.
4. 계획을 보여 주고 **사용자 확인을 받은 뒤** 커밋한다.
5. `git -C "$REPO" pull --rebase` 후 `git -C "$REPO" push`. 충돌이 나면 멈추고 충돌 파일을 보여 준다.
6. 푸시한 커밋 목록과 GitHub 주소(`gh browse -n` 또는 `git remote get-url origin`)를 보고한다.
