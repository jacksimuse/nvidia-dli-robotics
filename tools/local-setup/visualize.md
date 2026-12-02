---
description: 일차 노트를 "한눈에" 보이게 고침 — 숫자 카드 · 차트 · 강조 박스 · 실험실 · 노션 일차 페이지 (Day 07 이 기준 예시)
argument-hint: "<일차 폴더 또는 번호, 예: 06 / 02-sil-hil/day06-isaac-ros-segmentation>"
---

# 일차 노트 시각화 (/visualize)

`REPO="${PAI_REPO:-$HOME/physical-ai-lab}"`. 먼저 `$REPO/tools/VISUAL_RULES.md` 와 기준 예시 `$REPO/02-sil-hil/day07-hil-sdg/README.md` 를 읽는다. 모든 내용은 한국어.

대상: `$ARGUMENTS` — 번호만 오면 `ls -d $REPO/*/day<번호>-*` 로 폴더를 찾는다.

## 1. 진단 (아무것도 고치지 않음)
대상 폴더의 `README.md`(와 `practice/README.md`)에서 세어 보고 표로 보여 준다:
- 숫자 카드 유무 · 차트 수 · 캡처 수 · 강조 박스 수 · 제목 이모지 수 · 실험실 유무
- **차트로 바꿀 후보**: 3행 이상 숫자 표, `practice/results/*.json`, 코드가 남긴 결과 파일
- **카드 후보 숫자 3개**: 그날 가장 중요한 결과 (내가 잰 값 우선, 없으면 강사 PC 값으로 표시)
- **실험실 후보**: 값을 바꿔 보면 이해가 쉬운 개념 1개 (없으면 "없음")
확인을 받는다.

## 2. 적용
1. `assets/charts.json` 작성 → `python3 "$REPO/tools/make_charts.py" <폴더>` → SVG 확인 (그림을 열어 글자 겹침 · 잘림이 없는지 본다).
2. 노트 맨 위에 「한눈에」 (카드 · 대표 차트 · 오늘의 함정), 나머지 차트는 해당 절에.
3. "함정" 목록 → `> [!WARNING]`, 결과를 뒤집는 문제 → `> [!CAUTION]`. 제목 이모지 제거 (상태 표시는 유지).
4. 캡처가 없으면 `> [!NOTE]` 캡처 자리. **숫자는 원문에 있는 것만** 쓴다 — 새로 지어내지 않는다.
5. 실험실을 만들기로 했으면 `lab/index.html` (Day 07 실험실과 같은 구조 · 스타일).
6. `python3 "$REPO/tools/build_site.py"` 로 사이트가 오류 없이 빌드되는지 확인.

## 3. 노션 (워크스페이스 이름이 config/notion.json 의 workspace_name 일 때만)
`VISUAL_RULES.md` 7절대로 📚 학습 기록에 **종류 = 일차 노트** 페이지를 만들거나 (`GitHub 경로` 로 찾아) 갱신한다.
- 차트 SVG 는 PNG 로 바꿔 `notion-create-file-upload` 로 올린다:
  `google-chrome --headless --hide-scrollbars --force-device-scale-factor=2 --screenshot=x.png --window-size=720,340 file://…/x.svg`
  (크롬이 없으면 `rsvg-convert -z 2 x.svg -o x.png`)
- 실험실 HTML 은 업로드 후 `<embed source="file-upload://…" />`.

## 4. 보고
바꾼 것 표 (카드 · 차트 · 박스 · 실험실 · 노션) + 남은 할 일 (캡처 등). 커밋은 `/ship` 또는 `/daily` 에서.
