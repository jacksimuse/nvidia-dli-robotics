#!/usr/bin/env python3
"""기록 규칙 검사: frontmatter · 파일 이름 · 번호 · 깨진 링크 · 큰 파일 · 비밀 정보.

  python3 scripts/check_docs.py      # 오류가 있으면 종료 코드 1
"""
import datetime as dt
import fnmatch
import re
import subprocess
import sys
from urllib.parse import unquote

from frontmatter import ROOT, SKIP_DIRS, _git_ignored, iter_docs, parse

RULES = {
    "log": ({"done", "wip", "blocked"}, r"logs/\d{4}/\d{2}/\d{4}-\d{2}-\d{2}_[a-z0-9-]+\.md"),
    "experiment": ({"success", "failed", "partial", "wip"}, r"projects/[a-z0-9-]+/experiments/EXP-\d{3}_[a-z0-9-]+\.md"),
    "troubleshooting": ({"solved", "workaround", "open"}, r"troubleshooting/TS-\d{3}_[a-z0-9-]+\.md"),
    "concept": ({"wip", "done"}, r"docs/concepts/[a-z0-9-]+\.md"),
    "part": ({"wip", "done"}, r"docs/parts/[a-z0-9-]+/[a-z0-9-]+\.md"),
    "weekly": ({"planned", "wip", "done"}, r"capstone/weekly/\d{4}-W\d{2}_[a-z0-9-]+\.md"),
    "project": ({"planned", "wip", "paused", "done"}, r"projects/[a-z0-9-]+/README\.md"),
    "roadmap": ({"wip", "done"}, r"roadmap/[a-z0-9-]+\.md"),
}
# 이 폴더 안의 .md 는 (README.md 제외) frontmatter가 반드시 있어야 함
MANAGED = ("logs/", "troubleshooting/", "docs/concepts/", "docs/parts/", "capstone/weekly/", "roadmap/")
SECRET_PATTERNS = [
    r"ghp_[A-Za-z0-9]{36}", r"github_pat_[A-Za-z0-9_]{40,}", r"sk-(?:ant-)?[A-Za-z0-9_-]{30,}",
    r"AKIA[0-9A-Z]{16}", r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", r"xox[bap]-[A-Za-z0-9-]{20,}",
]
WARN_MB, ERROR_MB = 20, 50

errors, warnings = [], []


def tracked_files():
    try:
        out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-co", "--exclude-standard"],
                             capture_output=True, text=True, check=True).stdout
        return [ROOT / f for f in out.splitlines() if f]
    except Exception:
        return [p for p in ROOT.rglob("*") if p.is_file()
                and not any(x in SKIP_DIRS - {"labs", "templates", ".github", "claude-commands", ".claude"}
                            for x in p.relative_to(ROOT).parts)]


def lfs_patterns():
    ga = ROOT / ".gitattributes"
    if not ga.exists():
        return []
    return [ln.split()[0] for ln in ga.read_text().splitlines() if "filter=lfs" in ln]


def check_docs():
    seen_ids = {}
    with_meta = set()
    for rel, m, path in iter_docs():
        with_meta.add(rel)
        t = m.get("type")
        if t not in RULES:
            errors.append(f"{rel}: type '{t}' 는 허용되지 않음 ({', '.join(RULES)})")
            continue
        statuses, pattern = RULES[t]
        for key in ("title", "date", "status"):
            if not m.get(key):
                errors.append(f"{rel}: '{key}' 가 비어 있음")
        if m.get("status") and m["status"] not in statuses:
            errors.append(f"{rel}: status '{m['status']}' → {sorted(statuses)} 중 하나여야 함")
        try:
            dt.date.fromisoformat(m.get("date", ""))
        except ValueError:
            errors.append(f"{rel}: date '{m.get('date')}' 형식 오류 (YYYY-MM-DD)")
        if not re.fullmatch(pattern, rel):
            errors.append(f"{rel}: 파일 위치·이름이 규칙과 다름 (기대 형식: {pattern})")
        if not isinstance(m.get("tags", []), list):
            errors.append(f"{rel}: tags 는 [a, b] 형식이어야 함")
        proj = m.get("project", "general")
        if t != "project" and proj != "general" and not (ROOT / "projects" / proj).is_dir():
            errors.append(f"{rel}: project '{proj}' 폴더가 없음")
        if t == "experiment" and rel.split("/")[1] != proj:
            errors.append(f"{rel}: project '{proj}' 가 들어 있는 폴더와 다름")
        if t in ("experiment", "troubleshooting"):
            doc_id = m.get("id", "")
            if not path.name.startswith(doc_id + "_") or not doc_id:
                errors.append(f"{rel}: id '{doc_id}' 가 파일 이름 번호와 다름")
            key = (t, rel.split("/")[1] if t == "experiment" else "", doc_id)
            if key in seen_ids:
                errors.append(f"{rel}: 번호 {doc_id} 중복 ({seen_ids[key]})")
            seen_ids[key] = rel
        check_links(rel, path)

    all_md = list(ROOT.rglob("*.md"))
    ignored = _git_ignored([q.relative_to(ROOT).as_posix() for q in all_md])
    for p in all_md:
        rel = p.relative_to(ROOT).as_posix()
        if rel in ignored:
            continue
        if rel.startswith(MANAGED) and p.name != "README.md" and rel not in with_meta:
            errors.append(f"{rel}: frontmatter 없음 — scripts/new_doc.py 로 만들어야 함")


LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def check_links(rel, path):
    text = path.read_text(encoding="utf-8", errors="replace")
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    for target in LINK_RE.findall(text):
        if re.match(r"^(https?:|mailto:|#)", target):
            continue
        dest = (path.parent / unquote(target.split("#")[0])).resolve()
        if not dest.exists():
            warnings.append(f"{rel}: 링크 대상 없음 → {target}")


def check_files():
    lfs = lfs_patterns()
    me = (ROOT / "scripts" / "check_docs.py").resolve()
    for f in tracked_files():
        if not f.is_file():
            continue
        rel = f.relative_to(ROOT).as_posix()
        size_mb = f.stat().st_size / 1_048_576
        in_lfs = any(fnmatch.fnmatch(f.name, pat) for pat in lfs)
        if size_mb > ERROR_MB and not in_lfs:
            errors.append(f"{rel}: {size_mb:.0f}MB — Git LFS 등록 또는 외부 링크 필요")
        elif size_mb > WARN_MB and not in_lfs:
            warnings.append(f"{rel}: {size_mb:.0f}MB — 큰 파일")
        if f.name.startswith(".env") or f.suffix in (".pem", ".key"):
            errors.append(f"{rel}: 비밀 정보 파일로 보임 — 올리면 안 됨")
        if f.resolve() == me or size_mb > 1 or in_lfs:
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for pat in SECRET_PATTERNS:
            if re.search(pat, text):
                errors.append(f"{rel}: 토큰·키로 보이는 문자열 발견 ({pat[:12]}…)")


def main():
    check_docs()
    check_files()
    for w in warnings:
        print(f"⚠️  {w}")
    for e in errors:
        print(f"❌ {e}")
    print(f"\n검사 결과: 오류 {len(errors)}개, 경고 {len(warnings)}개")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
