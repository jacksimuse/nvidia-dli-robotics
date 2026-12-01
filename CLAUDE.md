# Physical AI Lab — Claude Code 작업 규칙

이 저장소는 최재훈의 Physical AI · 로봇 제어 학습/프로젝트 기록 저장소다.
문서 종류·파일 이름·frontmatter 규칙은 아래 파일이 기준이다.

@docs/CONVENTIONS.md

## 언어와 설명 방식
- 모든 문서와 답변은 **한국어**로 쓴다. 작업 완료 보고·요약·안내도 한국어.
- 약어는 처음 나올 때 괄호 안에 전체 이름을 적는다. 예: BLDC(Brushless DC), IK(Inverse Kinematics, 역기구학).
- 개념 문서는 `templates/concept.md`의 순서(정의 → 단계별 유도 → 다른 방법 증명 → 헷갈리는 부분 → 숫자 예시 → 확인 문제 → 다음 주제)를 지키고, 중간 계산을 생략하지 않는다.
- 개념 문서를 추가·수정하면 짝이 되는 `labs/<slug>/index.html` 실습 페이지도 함께 만들거나 업데이트한다.
- 부품 카드는 그림을 반드시 포함한다 (`docs/parts/<분류>/img/`, 출처 표기).

## 새 문서 만들기
- 새 기록 문서는 직접 파일을 만들지 말고 **반드시** `python3 scripts/new_doc.py`로 만든다 (번호·파일 이름·frontmatter 자동).
- 슬러그(`--slug`)는 영문 소문자와 `-`만 쓴다.
- 같은 내용이 이미 있으면 새로 만들지 말고 기존 문서에 이어 쓴다 (`INDEX.md`에서 먼저 찾는다).

## 기록 원칙 (사실과 추측 구분)
- 실제로 실행해서 확인한 것만 "✅ 확인됨". 코드만 작성했거나 문법 검사만 한 것은 "⚠️ 작성만 함(미확인)".
- 명령어·에러 메시지·파라미터 값·버전은 **원문 그대로** 코드 블록에 남긴다.
- 실패도 기록한다. 실패 실험은 `status: failed`로 남기고 원인 분석을 쓴다.
- 30분 이상 막혔던 문제는 `troubleshooting/TS-번호`로 분리하고 로그에서 링크한다.

## 올리면 안 되는 것
- 토큰·비밀번호·API 키·`.env`·개인 키
- 팀 저장소(`Zero-Iron-J/pickNplace`)의 코드 복사본 — 링크만 건다
- 라이선스 확인이 안 된 3D 모델·메시. 서드파티 자료는 `LICENSE`/출처를 같은 폴더에 둔다
- 50MB 넘는 파일 (영상·USD·메시는 Git LFS 또는 외부 링크)

## 작업이 끝나면
1. `python3 scripts/build_index.py` — `INDEX.md`, README 최근 기록 갱신
2. `python3 scripts/check_docs.py` — 규칙 검사 (오류 0개여야 함)
3. 커밋·푸시는 사용자가 `/ship`을 실행했을 때만, 사용자 확인 후에 한다.

## 하루 마무리 · 노션
- 노션은 **최재훈님의 워크스페이스**만 쓴다. `notion-get-self` 이름이 `config/notion.json` 의 `workspace_name` 과 다르면 노션 작업을 하지 않는다 (회사 공용 워크스페이스 사용 금지).
- 원본은 GitHub 저장소다. 노션 `📚 학습 기록` 은 문서 1개 = 1행 (키: `GitHub 경로`), 본문은 요약 + 링크만.
- claude.ai 대화에서 정리된 내용은 노션 `📥 반영 대기` 로 들어온다 → `/daily` 에서 문서로 옮기고 `✅ 반영됨` 으로 바꾼다.
- 평일 하루 끝에 `/daily` (세션 수집 → 빠진 기록 채우기 → 데일리 로그 → 검사·커밋·푸시 → 노션 반영). 처음이거나 며칠 밀렸으면 `/notion-sync`.
- Claude Code 대화 원문(`~/.claude/projects/*.jsonl`)은 저장소에 올리지 않는다. `scripts/collect_sessions.py` 요약만 쓴다.
