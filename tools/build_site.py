#!/usr/bin/env python3
"""저장소의 공개 파일(git ls-files)을 _site_src/ 로 모아 MkDocs 사이트를 만든다.

  python3 tools/build_site.py          # _site/ 에 빌드
  python3 tools/build_site.py serve    # 로컬 미리보기 http://127.0.0.1:8000

로컬 전용 파일(.gitignore 대상: logs/ · projects/ · 기록 도구)은 git 에 없으므로 사이트에도 안 들어간다.
필요: pip install mkdocs-material mkdocs-callouts
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "_site_src"
SKIP = (".github/", "tools/", "mkdocs.yml", ".gitignore", ".gitattributes")
GEN = ROOT / "_mkdocs.gen.yml"
# GitHub 알림 → 사이트 강조 박스 제목 (원본은 GitHub 문법 그대로 두고 사이트용 사본에만 제목을 붙임)
CALLOUT_TITLE = {"NOTE": "참고", "TIP": "팁", "IMPORTANT": "중요", "WARNING": "함정", "CAUTION": "주의"}
EMOJI = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]\s*")


def collect():
    if SRC.exists():
        shutil.rmtree(SRC)
    files = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-co", "--exclude-standard"],
                           capture_output=True, text=True, check=True).stdout.split("\n")
    n = 0
    for rel in filter(None, files):
        if rel.startswith(SKIP) or rel.startswith(("_site_src/", "_site/")):
            continue
        src = ROOT / rel
        if not src.is_file():
            continue
        dst = SRC / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if rel.endswith(".md"):
            text = src.read_text(encoding="utf-8")
            text = re.sub(r"^(\s*>\s*)\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*$",
                          lambda m: f"{m.group(1)}[!{m.group(2)}] {CALLOUT_TITLE[m.group(2)]}", text, flags=re.M)
            dst.write_text(text, encoding="utf-8")
        else:
            shutil.copy2(src, dst)
        n += 1
    (SRC / "assets").mkdir(exist_ok=True)
    for f in ("site.css", "map.js", "mathjax.js"):
        shutil.copy2(ROOT / "tools" / "site" / f, SRC / "assets" / f)
    interactive_map()
    print(f"파일 {n}개 → {SRC.relative_to(ROOT)}/")


def interactive_map():
    """첫 화면(README)의 지도 그림을 누를 수 있는 지도 + 오른쪽 요약 창으로 바꾼다 (GitHub 에서는 그림 그대로)."""
    sys.path.insert(0, str(ROOT / "tools"))
    import make_map
    readme = SRC / "README.md"
    text = readme.read_text(encoding="utf-8").replace('<div align="center">', '<div align="center" markdown>', 1)
    block = ('<div class="cmap">\n<div class="cmap-stage">\n' + make_map.svg(interactive=True) +
             '\n</div>\n<aside class="cmap-panel"><p class="cmap-hint">원을 누르면 그 일차의 요약이 여기 열립니다.</p></aside>\n</div>\n'
             '<script type="application/json" id="cmap-data">' + make_map.panel_data().replace("</", "<\\/") + '</script>\n')
    new, n = re.subn(r"^!\[[^\]]*\]\(assets/curriculum-map\.svg\)\s*$", lambda m: block, text, count=1, flags=re.M)
    readme.write_text("---\nhide:\n  - navigation\n  - toc\n---\n" + new, encoding="utf-8")   # 첫 화면은 지도를 넓게


def title(md: Path) -> str:
    """문서 첫 제목에서 메뉴 이름을 만든다: 이모지 제거, ' — ' 앞부분만."""
    for line in md.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            t = EMOJI.sub("", line[2:]).strip()
            return t.split(" — ")[0].strip().replace('"', "'")
    return md.parent.name


def nav_for(folder: Path, depth: int = 0) -> list:
    """폴더 → [README(개요), 하위 문서, 하위 폴더] — 이름은 문서 제목에서."""
    items = []
    readme = folder / "README.md"
    if readme.exists():
        items.append(readme.relative_to(SRC).as_posix())
    seen = set()
    for md in sorted(folder.glob("*.md")):
        if md.name != "README.md":
            t = title(md)
            if t in seen:                     # 제목이 겹치면 ' — ' 뒤까지 살림
                t = EMOJI.sub("", md.read_text(encoding="utf-8").splitlines()[0][2:]).strip()
            seen.add(t)
            items.append({t: md.relative_to(SRC).as_posix()})
    for sub in sorted(p for p in folder.iterdir() if p.is_dir() and p.name not in ("assets", "code", "lab")):
        if any(sub.rglob("*.md")):
            name = title(sub / "README.md") if (sub / "README.md").exists() else {"results": "결과 문서"}.get(sub.name, sub.name)
            items.append({name: nav_for(sub, depth + 1)})
    return items


def write_nav():
    top = [{"처음": "README.md"}]
    if (SRC / "PRACTICE.md").exists():
        top.append({"자습 방법": "PRACTICE.md"})
    for d in sorted(p for p in SRC.iterdir() if p.is_dir() and p.name != "assets"):
        if any(d.rglob("*.md")):
            top.append({title(d / "README.md") if (d / "README.md").exists() else d.name: nav_for(d)})

    def dump(items, ind):
        out = []
        for it in items:
            if isinstance(it, str):
                out.append(f"{ind}- {it}")
            else:
                (k, v), = it.items()
                if isinstance(v, str):
                    out.append(f'{ind}- "{k}": {v}')
                else:
                    out.append(f'{ind}- "{k}":')
                    out += dump(v, ind + "    ")
        return out
    GEN.write_text("INHERIT: mkdocs.yml\nnav:\n" + "\n".join(dump(top, "  ")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    collect()
    write_nav()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    sys.exit(subprocess.run([sys.executable, "-m", "mkdocs", cmd, "-f", str(GEN)], cwd=ROOT).returncode)
