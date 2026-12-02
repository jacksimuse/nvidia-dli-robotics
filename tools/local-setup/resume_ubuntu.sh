#!/usr/bin/env bash
# Ubuntu 에서 이어서 작업할 준비 — 저장소 최신화 · 사이트/차트 도구 · /visualize 명령 · 노션 설정
#   cd ~/physical-ai-lab && bash tools/local-setup/resume_ubuntu.sh
set -u
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$REPO" || exit 1
ok(){ echo "  ✅ $*"; }; warn(){ echo "  ⚠️  $*"; }

echo "== 1. 저장소 최신화 ($REPO)"
git remote set-url origin https://github.com/jacksimuse/nvidia-dli-robotics.git && ok "원격 주소 → nvidia-dli-robotics"
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  warn "커밋 안 된 변경이 있어 pull 을 건너뜀:"; git status --short --untracked-files=no | sed 's/^/     /'
else
  if git pull --rebase -q; then ok "최신 커밋: $(git log --oneline -1)"; else warn "pull 실패 — gh auth login (GitHub 로그인) 후 다시 실행"; fi
fi

echo "== 2. 사이트 · 차트 도구"
python3 -m pip install --user --break-system-packages -q mkdocs-material mkdocs-callouts matplotlib 2>/dev/null \
  || python3 -m pip install --user -q mkdocs-material mkdocs-callouts matplotlib
python3 -c "import mkdocs, material, matplotlib" 2>/dev/null && ok "mkdocs-material · callouts · matplotlib" || warn "파이썬 패키지 설치 실패 — 위 오류 확인"
if fc-list | grep -qi "Noto Sans CJK"; then ok "한글 글꼴"; else warn "한글 글꼴 없음 → sudo apt install -y fonts-noto-cjk  (차트 글자가 깨짐)"; fi
python3 tools/make_charts.py >/dev/null 2>&1
if [ -z "$(git status --porcelain -- '*.svg')" ]; then ok "차트 다시 만들어도 변경 없음"; else warn "차트가 다르게 생성됨 (글꼴 차이?) — 커밋하지 말고 확인"; git checkout -q -- '*.svg'; fi
if python3 tools/build_site.py > /tmp/pai_site.log 2>&1; then ok "사이트 빌드 (미리보기: python3 tools/build_site.py serve)"; else warn "사이트 빌드 실패 — /tmp/pai_site.log"; fi

echo "== 3. /visualize 명령 (로컬 전용 도구)"
if [ -d claude-commands ]; then
  cp tools/local-setup/visualize.md claude-commands/visualize.md && ok "claude-commands/visualize.md"
  [ -f scripts/install_claude.py ] && python3 scripts/install_claude.py >/dev/null && ok "전역 명령 연결 (/visualize)"
else
  warn "claude-commands/ 가 없음 — 기록 도구가 설치된 저장소인지 확인"
fi

echo "== 4. 노션 설정 (config/notion.json)"
if [ -f config/notion.json ]; then
  python3 - <<'PY'
import json, pathlib
p = pathlib.Path("config/notion.json"); d = json.loads(p.read_text(encoding="utf-8"))
d["github_repo_url"] = "https://github.com/jacksimuse/nvidia-dli-robotics"
d["site_url"] = "https://jacksimuse.github.io/nvidia-dli-robotics/"
d.setdefault("type_map", {}).update({"day_note": "일차 노트", "practice": "자습 예제"})
p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
PY
  ok "github_repo_url · site_url · 일차 노트/자습 예제 종류"
else
  warn "config/notion.json 없음"
fi

echo "== 5. 남은 한 단계"
if grep -q "일차 노트 시각화" CLAUDE.md 2>/dev/null; then
  ok "CLAUDE.md · /daily 이미 새 구조 — 바로 작업 시작"
else
  echo "  👉 claude 를 열고 아래 한 줄을 붙여 넣기:"
  echo "     tools/local-setup/RESUME_PROMPT.md 를 읽고 그대로 진행해 줘"
fi
