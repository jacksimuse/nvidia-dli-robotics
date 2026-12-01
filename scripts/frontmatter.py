"""기록 문서의 frontmatter를 읽는 공용 함수 (외부 라이브러리 없이)."""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# 기록 문서를 찾지 않을 폴더
SKIP_DIRS = {".git", ".github", "templates", "_inbox", "labs", "node_modules", "claude-commands", ".claude"}


def parse(text: str):
    """'---' 로 둘러싼 맨 위 블록을 dict로. 없으면 None."""
    text = text.replace("\r\n", "\n")
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end == -1:
        return None
    meta = {}
    for raw in text[4:end].split("\n"):
        line = raw.split(" #", 1)[0].rstrip()
        if not line.strip() or ":" not in line or line.startswith(" "):
            continue
        key, val = line.split(":", 1)
        val = val.strip()
        if val.startswith("[") and val.endswith("]"):
            meta[key.strip()] = [x.strip().strip("'\"") for x in val[1:-1].split(",") if x.strip()]
        else:
            meta[key.strip()] = val.strip("'\"")
    return meta


def _git_ignored(rels):
    """.gitignore 로 GitHub 에서 뺀 파일(로컬 전용) 집합. git 이 없으면 빈 집합."""
    try:
        out = subprocess.run(["git", "check-ignore", "--stdin"], cwd=ROOT, input="\n".join(rels),
                             capture_output=True, text=True).stdout
        return set(out.split())
    except OSError:
        return set()


def iter_docs():
    """(상대경로 문자열, meta, 경로) — frontmatter가 있는 마크다운만. 로컬 전용(git-ignore) 문서는 뺀다
    → 목차(INDEX·README)와 노션 동기화에 GitHub 에 없는 문서가 들어가지 않는다."""
    paths = [p for p in sorted(ROOT.rglob("*.md"))
             if not any(part in SKIP_DIRS for part in p.relative_to(ROOT).parts)]
    ignored = _git_ignored([p.relative_to(ROOT).as_posix() for p in paths])
    for p in paths:
        rel = p.relative_to(ROOT)
        if rel.as_posix() in ignored:
            continue
        meta = parse(p.read_text(encoding="utf-8", errors="replace"))
        if meta is not None:
            yield rel.as_posix(), meta, p
