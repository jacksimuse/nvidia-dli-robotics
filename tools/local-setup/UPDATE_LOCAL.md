# 로컬 전용 기록 도구 고치기 (GitHub 에 안 올라가는 파일)

저장소가 「DLI 과정 전용 · 모듈/dayNN 구조」로 바뀐 뒤 `/daily` 와 설정이 예전 구조(`logs/` · `projects/` 링크)를 가정하고 있다.
아래를 **지금 로컬 파일 내용을 읽은 뒤** 그 위에 반영한다 (사용자가 고친 부분은 지우지 않는다).

## 1. `config/notion.json`
- 추가: `"site_url": "https://jacksimuse.github.io/nvidia-dli-robotics/"`
- `github_repo_url` 을 `https://github.com/jacksimuse/nvidia-dli-robotics` 로 바꿈 (저장소 이름 변경).
- `type_map` 에 추가: `"day_note": "일차 노트"`, `"practice": "자습 예제"`

## 2. `CLAUDE.md` — 맨 아래에 절 추가
```
## 일차 노트 시각화
@tools/VISUAL_RULES.md
- 일차 노트(모듈/dayNN-*/README.md)를 새로 쓰거나 크게 고치면 VISUAL_RULES.md 1~6절을 지킨다 (숫자 카드 · 차트 · 강조 박스 · 캡처 · 제목 이모지 금지).
- 차트는 손으로 그리지 말고 assets/charts.json + tools/make_charts.py 로 만든다.
- 직접 잰 값(✅)과 강의·강사 PC 값은 항상 구분해 표시한다.
```

## 3. `claude-commands/daily.md` — 바꿀 곳
1. **1단계 C (저장소 변화)** 에 추가: 그날 바뀐 일차 폴더 목록 = `git diff --name-only` · 그날 커밋에서 `*/day[0-9][0-9]-*/` 로 시작하는 경로.
2. **2단계 계획 표** 에 행 추가: 바뀐 일차 노트마다 "시각화 점검" — 숫자 카드 · 대표 차트 · 함정 박스가 없으면 `/visualize <폴더>` 절차를 계획에 넣는다.
3. **3단계 데일리 로그** 는 로컬 `logs/` 에 그대로 쓴다 (GitHub 에 안 올라감). 데일리 로그 맨 위에도 "오늘의 숫자 3개" 줄을 둔다.
4. **5단계 노션 반영** 규칙 교체:
   - `GitHub 링크` 는 **git 이 추적하는 파일만** (`git ls-files --error-unmatch <경로>` 성공할 때). 아니면 `GitHub 경로 = "로컬 전용 · <경로>"`, 링크 비움, `깃 반영 = ➖ 해당 없음`.
   - 추적 파일이면 `사이트 링크 = site_url + <폴더 경로>/` (README 는 폴더 주소, 다른 .md 는 확장자를 뺀 주소 + `/`).
   - 일차 노트(`*/dayNN-*/README.md`)는 **종류 = 일차 노트** 로, 본문은 VISUAL_RULES.md 7절 형식 (콜아웃 · 3단 카드 · 차트 이미지 · Mermaid · 실험실 embed). `한눈에` 속성 = 카드 3개를 한 줄로.
   - 자습(`*/practice/README.md`)은 **종류 = 자습 예제**.
   - 작업 로그 · 데일리 본문 끝 링크도 위 규칙을 따른다 (로컬 전용이면 링크 대신 경로 글자만).
5. **6단계 보고** 에 "시각화 점검 결과" 한 줄 추가 (카드·차트·박스 없는 일차 노트 목록).

## 4. 명령 연결
`claude-commands/visualize.md` 를 로컬 `claude-commands/` 에 복사한 뒤 `python3 scripts/install_claude.py` (전역 명령 링크).

## 5. 사이트 미리보기 도구 설치 (한 번)
```bash
pip install --user mkdocs-material mkdocs-callouts     # 또는 venv
sudo apt install -y fonts-noto-cjk                      # 차트 한글 글꼴
python3 tools/build_site.py serve                       # http://127.0.0.1:8000
```
