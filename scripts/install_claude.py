#!/usr/bin/env python3
"""Claude Code 슬래시 명령(claude-commands/*.md)을 사용자 전역(~/.claude/commands)에 설치하고
PAI_REPO 환경변수를 설정한다. 어느 폴더에서 Claude Code를 쓰든 /log 등으로 이 저장소에 기록하기 위함.

  python3 scripts/install_claude.py           # 설치 (Linux: 심볼릭 링크, Windows: 복사)
  python3 scripts/install_claude.py --force   # 같은 이름의 기존 명령을 덮어쓰기
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "claude-commands"
DST = Path.home() / ".claude" / "commands"
FORCE = "--force" in sys.argv
WINDOWS = os.name == "nt"


def install_commands():
    DST.mkdir(parents=True, exist_ok=True)
    for f in sorted(SRC.glob("*.md")):
        target = DST / f.name
        if target.is_symlink() and target.resolve() == f.resolve():
            print(f"  = /{f.stem} (이미 연결됨)")
            continue
        if target.exists() or target.is_symlink():
            if not FORCE:
                print(f"  ! /{f.stem}: 같은 이름의 명령이 이미 있어 건너뜀 (--force 로 덮어쓰기)")
                continue
            target.unlink()
        if WINDOWS:
            shutil.copy2(f, target)
            print(f"  + /{f.stem} (복사)")
        else:
            target.symlink_to(f)
            print(f"  + /{f.stem} (링크)")


def set_env():
    repo = str(ROOT)
    if WINDOWS:
        subprocess.run(["setx", "PAI_REPO", repo], check=False, capture_output=True)
        print(f"\nPAI_REPO={repo} 를 사용자 환경변수로 설정했습니다. 새 터미널부터 적용됩니다.")
        return
    line = f'export PAI_REPO="{repo}"'
    rc = Path.home() / ".bashrc"
    text = rc.read_text() if rc.exists() else ""
    if line in text:
        print(f"\n~/.bashrc 에 PAI_REPO 가 이미 있습니다.")
        return
    lines = [ln for ln in text.splitlines() if not ln.startswith("export PAI_REPO=")]
    lines += ["# Physical AI Lab 기록 저장소 (Claude Code /log 등)", line]
    rc.write_text("\n".join(lines) + "\n")
    print(f"\n~/.bashrc 에 추가: {line}\n→ 'source ~/.bashrc' 또는 새 터미널에서 적용됩니다.")


if __name__ == "__main__":
    print(f"Claude Code 명령 설치 → {DST}")
    install_commands()
    set_env()
    if WINDOWS:
        print("\n(Windows는 복사 방식이라 git pull 로 명령이 바뀌면 이 스크립트를 다시 실행하세요.)")
