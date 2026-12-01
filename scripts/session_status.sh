#!/usr/bin/env bash
# Claude Code 세션 시작 때 저장소 상태를 요약해 Claude에게 알려 준다 (.claude/settings.json 의 SessionStart 훅).
# (데일리 추가본) 평일에 오늘 /daily 를 아직 안 했으면 알림 + 어제 /daily 를 건너뛰었으면 알림.
REPO="${PAI_REPO:-${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "$0")/.." && pwd)}}"
cd "$REPO" || exit 0

today=$(TZ=Asia/Seoul date +%F)
dow=$(TZ=Asia/Seoul date +%u)        # 1=월 … 7=일
echo "## Physical AI Lab 상태 ($(TZ=Asia/Seoul date '+%Y-%m-%d %a'))"

if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  changes=$(git status --short | wc -l)
  echo "- 커밋 안 된 변경: ${changes}개"
  git status --short | head -10 | sed 's/^/    /'
  if ahead=$(git rev-list --count "@{u}..HEAD" 2>/dev/null); then
    echo "- 푸시 안 된 커밋: ${ahead}개"
  else
    echo "- 푸시 안 된 커밋: 원격 저장소 미설정"
  fi
fi

# ── 데일리 업로드 점검 (평일만) ──
daily_file() { echo "logs/${1:0:4}/${1:5:2}/${1}_daily.md"; }
if [ "$dow" -le 5 ]; then
  if [ -f "$(daily_file "$today")" ]; then
    echo "- 오늘 데일리: ✅ 완료"
  else
    echo "- 오늘 데일리: ⏳ 아직 — 작업을 마치면 /daily 실행"
  fi
  # 직전 평일 확인 (월요일이면 금요일)
  back=1; [ "$dow" -eq 1 ] && back=3
  prev=$(TZ=Asia/Seoul date -d "$today -$back day" +%F 2>/dev/null)
  if [ -n "$prev" ] && [ ! -f "$(daily_file "$prev")" ]; then
    echo "- ⚠️ 직전 평일(${prev}) 데일리가 없습니다 → /daily ${prev} 로 지난 날 정리 가능"
  fi
fi

echo "- 최근 로그:"
find logs -name '*.md' 2>/dev/null | sort | tail -3 | sed 's/^/    /'

echo "- 진행 중·막힌 기록:"
grep -rlE '^status: (wip|blocked|open)$' logs troubleshooting capstone docs projects 2>/dev/null \
  | grep -v '/README.md$' | head -10 | sed 's/^/    /'

echo "- 기록 명령: /log /exp /trouble /concept /part /weekly /migrate /ship · 하루 마무리 /daily · 노션 맞추기 /notion-sync"
