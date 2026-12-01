#!/usr/bin/env bash
# Claude Code 세션 시작 때 저장소 상태를 요약해 Claude에게 알려 준다 (.claude/settings.json 의 SessionStart 훅).
REPO="${CLAUDE_PROJECT_DIR:-${PAI_REPO:-$(cd "$(dirname "$0")/.." && pwd)}}"
cd "$REPO" || exit 0

echo "## Physical AI Lab 상태 ($(date '+%Y-%m-%d %a'))"

if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  changes=$(git status --short | wc -l)
  echo "- 커밋 안 된 변경: ${changes}개"
  git status --short | head -10 | sed 's/^/    /'
  ahead=$(git rev-list --count "@{u}..HEAD" 2>/dev/null || echo "원격 미설정")
  echo "- 푸시 안 된 커밋: ${ahead}개"
fi

echo "- 최근 로그:"
find logs -name '*.md' 2>/dev/null | sort | tail -3 | sed 's/^/    /'

echo "- 진행 중·막힌 기록:"
grep -rlE '^status: (wip|blocked|open)$' logs troubleshooting capstone docs projects 2>/dev/null \
  | grep -v '/README.md$' | head -10 | sed 's/^/    /'

echo "- 기록 명령: /log /exp /trouble /concept /part /weekly /migrate /ship"
