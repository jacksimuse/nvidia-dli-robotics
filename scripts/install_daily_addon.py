#!/usr/bin/env python3
"""데일리·노션 추가본 설치 (압축을 저장소 위에 풀고 한 번 실행).

하는 일
 1. CLAUDE.md 에 '하루 마무리 · 노션' 규칙 절 추가 (이미 있으면 건너뜀)
 2. 저장소 .claude/settings.json 에 collect_sessions.py 실행 허용 추가
 3. 사용자 전역 ~/.claude/settings.json 에 SessionStart 훅 등록
    → 어느 폴더에서 Claude Code를 열어도 "오늘 /daily 아직" 알림이 보임 (백업 파일 남김)
 4. scripts/install_claude.py 실행 → /daily, /notion-sync 명령 연결

  python3 scripts/install_daily_addon.py
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARK = "## 하루 마무리 · 노션"
SECTION = f"""
{MARK}
- 노션은 **최재훈님의 워크스페이스**만 쓴다. `notion-get-self` 이름이 `config/notion.json` 의 `workspace_name` 과 다르면 노션 작업을 하지 않는다 (회사 공용 워크스페이스 사용 금지).
- 원본은 GitHub 저장소다. 노션 `📚 학습 기록` 은 문서 1개 = 1행 (키: `GitHub 경로`), 본문은 요약 + 링크만.
- claude.ai 대화에서 정리된 내용은 노션 `📥 반영 대기` 로 들어온다 → `/daily` 에서 문서로 옮기고 `✅ 반영됨` 으로 바꾼다.
- 평일 하루 끝에 `/daily` (세션 수집 → 빠진 기록 채우기 → 데일리 로그 → 검사·커밋·푸시 → 노션 반영). 처음이거나 며칠 밀렸으면 `/notion-sync`.
- Claude Code 대화 원문(`~/.claude/projects/*.jsonl`)은 저장소에 올리지 않는다. `scripts/collect_sessions.py` 요약만 쓴다.
"""


def add_claude_md():
    p = ROOT / "CLAUDE.md"
    text = p.read_text(encoding="utf-8") if p.exists() else ""
    if MARK in text:
        print("  = CLAUDE.md: 이미 있음")
        return
    p.write_text(text.rstrip() + "\n" + SECTION, encoding="utf-8")
    print("  + CLAUDE.md: '하루 마무리 · 노션' 절 추가")


def load_json(p: Path):
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        print(f"  ! {p} 가 올바른 JSON이 아니라 건너뜀 — 직접 확인하세요")
        return None


def add_repo_permission():
    p = ROOT / ".claude" / "settings.json"
    data = load_json(p)
    if data is None:
        return
    allow = data.setdefault("permissions", {}).setdefault("allow", [])
    rule = "Bash(python3 scripts/collect_sessions.py:*)"
    if rule not in allow:
        allow.append(rule)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("  + .claude/settings.json: collect_sessions.py 실행 허용")
    else:
        print("  = .claude/settings.json: 이미 허용됨")


def add_user_hook():
    p = Path.home() / ".claude" / "settings.json"
    data = load_json(p)
    if data is None:
        return
    cmd = f'bash "{ROOT / "scripts" / "session_status.sh"}"'
    groups = data.setdefault("hooks", {}).setdefault("SessionStart", [])
    if any(h.get("command") == cmd for g in groups for h in g.get("hooks", [])):
        print("  = ~/.claude/settings.json: 훅 이미 등록됨")
        return
    if p.exists():
        shutil.copy2(p, p.with_suffix(".json.bak"))
    groups.append({"hooks": [{"type": "command", "command": cmd}]})
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"  + ~/.claude/settings.json: SessionStart 훅 등록 (백업: settings.json.bak)")
    print("    ※ 저장소 폴더에서 열면 저장소 훅과 전역 훅이 둘 다 실행돼 요약이 두 번 보일 수 있습니다."
          "\n      거슬리면 저장소 .claude/settings.json 의 SessionStart 항목을 지우세요.")


if __name__ == "__main__":
    print("데일리·노션 추가본 설치")
    add_claude_md()
    add_repo_permission()
    add_user_hook()
    print("\n명령 연결 (install_claude.py):")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "install_claude.py")], check=False)
    print("""
다음 단계
  1) 노션 MCP 추가:  claude mcp add --transport http --scope user notion https://mcp.notion.com/mcp
  2) claude 실행 → /mcp → notion → 브라우저 로그인 (워크스페이스: 최재훈님의 워크스페이스 선택)
  3) config/notion.json 의 github_repo_url 을 내 저장소 주소로 수정
  4) claude 에서 /notion-sync  (기존 기록을 노션에 처음 올림)
""")
