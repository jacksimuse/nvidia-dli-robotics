"""기록 문서의 frontmatter를 읽는 공용 함수 (외부 라이브러리 없이)."""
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


def iter_docs():
    """(상대경로 문자열, meta, 경로) — frontmatter가 있는 마크다운만."""
    for p in sorted(ROOT.rglob("*.md")):
        rel = p.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        meta = parse(p.read_text(encoding="utf-8", errors="replace"))
        if meta is not None:
            yield rel.as_posix(), meta, p
