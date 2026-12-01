# 처음 설정하고 GitHub에 올리기

## 0. 준비물 (Linux 기준, 처음 한 번)
```bash
sudo apt install -y git git-lfs gh python3
git config --global user.name  "최재훈"
git config --global user.email "<GitHub 이메일>"
gh auth login            # GitHub.com → HTTPS → 브라우저 로그인
git lfs install
```

## 1. 저장소 만들기
```bash
# 압축을 홈 폴더에 풀었다면
cd ~/physical-ai-lab
git init -b main
git add .
git commit -m "chore: 기록 저장소 구조 초기 구성"

# 비공개로 시작 → 정리되면 공개로 전환 추천 (Settings ▸ General ▸ Danger Zone ▸ Change visibility)
gh repo create physical-ai-lab --private --source=. --remote=origin --push
```
> 실습 페이지(`labs/`)를 GitHub Pages로 공개하려면 저장소가 **공개(public)** 여야 합니다(무료 요금제 기준).
> 공개 후 Settings ▸ Pages ▸ Source 를 **GitHub Actions** 로 바꾸면 `labs/`가 자동 배포됩니다.

## 2. Claude Code 명령 설치 (어느 폴더에서든 기록 가능하게)
```bash
python3 scripts/install_claude.py
source ~/.bashrc         # PAI_REPO 환경변수 적용
```
- `~/.claude/commands/` 에 `/log` `/exp` `/trouble` `/concept` `/part` `/weekly` `/migrate` `/ship` 이 연결됩니다.
- `~/twin_ws` 같은 다른 폴더에서 Claude Code로 작업하다가 `/log` 를 치면 기록은 이 저장소에 쌓입니다.
- Windows(멀티부팅 윈도우 쪽)에서도 쓰려면 같은 저장소를 clone 한 뒤 PowerShell에서 `python scripts\install_claude.py` (명령 파일이 복사되므로 `git pull` 후 다시 실행).

## 3. 지금까지 한 작업 옮기기
기존 자료를 `_inbox/` 에 모은 뒤 Claude Code에게 분류를 맡깁니다. (`_inbox/`는 Git에 올라가지 않는 임시 폴더)

| 자료 | 옮기는 방법 |
|---|---|
| 윈도우 쪽 실습 폴더 (`deux_lab_sim` 등) | 리눅스에서 윈도우 파티션 마운트 후 복사: `cp -r /media/$USER/<윈도우파티션>/Users/user/.../deux_lab_sim _inbox/` |
| Isaac Sim 성공·실패 기록 문서 | `_inbox/isaac-sim/` 에 복사 |
| Claude.ai 프로젝트 문서·아티팩트 (회전행렬 실험실, 부품 카드, 로드맵 등) | 각 화면에서 다운로드 → `_inbox/claude-ai/` |
| Unity 디지털트윈 | 별도 저장소로 (아래 4번) |

```bash
cd ~/physical-ai-lab
claude
> /migrate _inbox
```
`/migrate` 는 **먼저 이동 계획 표만 보여 주고**, 승인하면 복사 → frontmatter 추가 → 목차 갱신까지 합니다. 원본은 건드리지 않습니다.

## 4. 큰 코드 프로젝트는 별도 저장소로
Unity 프로젝트·ROS2 워크스페이스는 빌드 산출물이 커서 따로 둡니다.
```bash
# 예: Unity 프로젝트 (윈도우 쪽 C:\Users\user\Documents\PhysicalAITwin)
cd PhysicalAITwin
curl -o .gitignore https://raw.githubusercontent.com/github/gitignore/main/Unity.gitignore
git init -b main && git lfs install
git lfs track "*.fbx" "*.dae" "*.stl" "*.obj" "*.png" "*.tga" "*.psd"
git add . && git commit -m "chore: Unity 디지털트윈 프로젝트 초기 커밋"
gh repo create physical-ai-twin --private --source=. --push
```
그다음 이 저장소의 `projects/unity-digital-twin/README.md` frontmatter `code_repo:` 에 주소를 적습니다.
> 서드파티 모델(AWS 창고 MIT-0, UR 공식 메시)은 라이선스 파일을 같은 폴더에 함께 올립니다.

## 5. 매일 쓰는 흐름
```
작업 중 문제 해결   → /trouble
수치가 나오는 시도   → /exp
개념 공부           → /concept   (실습 페이지까지)
부품 조사           → /part
캡스톤 월요일·목요일 → /weekly
작업 끝             → /log  →  /ship (검사 → 커밋 → 푸시)
```
