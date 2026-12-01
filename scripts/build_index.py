#!/usr/bin/env python3
"""INDEX.md(전체 목차)와 README.md의 '최근 기록' 칸, labs/index.html 을 다시 만든다.

  python3 scripts/build_index.py          # 갱신
  python3 scripts/build_index.py --check  # 갱신이 필요하면 종료 코드 1 (GitHub Actions용)
"""
import html
import sys
from collections import Counter, defaultdict
from urllib.parse import quote

from frontmatter import ROOT, iter_docs

TYPE_LABEL = {
    "project": "프로젝트", "log": "작업 로그", "experiment": "실험", "troubleshooting": "문제 해결",
    "concept": "개념 노트", "part": "부품 카드", "weekly": "주간 정복", "roadmap": "로드맵",
}
TYPE_ORDER = list(TYPE_LABEL)
STATUS_ICON = {
    "done": "✅", "success": "✅", "solved": "✅", "wip": "🔄", "planned": "📝", "paused": "⏸️",
    "open": "🟥", "blocked": "⛔", "failed": "❌", "partial": "🟡", "workaround": "🟡",
}
OPEN_STATUS = {"wip", "open", "blocked"}
START, END = "<!-- INDEX:START -->", "<!-- INDEX:END -->"


def link(rel, text):
    return f"[{text}]({quote(rel)})"


def label(meta):
    t = meta.get("title", "(제목 없음)")
    return f"{meta['id']} · {t}" if meta.get("id") else t


def row(rel, m):
    icon = STATUS_ICON.get(m.get("status", ""), "·")
    return (f"| {m.get('date', '')} | {icon} | {TYPE_LABEL.get(m.get('type'), m.get('type', ''))} "
            f"| {link(rel, label(m))} | {m.get('project', '')} |")


HEAD = "| 날짜 | 상태 | 종류 | 제목 | 프로젝트 |\n|---|---|---|---|---|"


def build():
    docs = [(r, m) for r, m, _ in iter_docs() if m.get("type") in TYPE_LABEL]
    docs.sort(key=lambda x: (x[1].get("date", ""), x[0]), reverse=True)
    projects = {m.get("project"): (r, m) for r, m in docs if m.get("type") == "project"}

    out = ["# 전체 기록 목차", "",
           "> `scripts/build_index.py` 가 자동으로 만드는 파일입니다. 직접 고치지 마세요.", ""]
    counts = Counter(m["type"] for _, m in docs)
    out.append(" · ".join(f"{TYPE_LABEL[t]} {counts[t]}" for t in TYPE_ORDER if counts[t]) or "(아직 기록 없음)")
    out.append("")

    open_docs = [(r, m) for r, m in docs if m.get("status") in OPEN_STATUS and m["type"] != "project"]
    out += ["## 진행 중 · 막힌 것", ""]
    out += [HEAD] + [row(r, m) for r, m in open_docs] if open_docs else ["없음"]
    out.append("")

    out += ["## 프로젝트별", ""]
    by_project = defaultdict(list)
    for r, m in docs:
        if m["type"] != "project":
            by_project[m.get("project", "general")].append((r, m))
    for name in sorted(set(by_project) | set(projects), key=lambda n: (n == "general", n)):
        if name in projects:
            pr, pm = projects[name]
            out.append(f"### {link(pr, pm.get('title', name))} {STATUS_ICON.get(pm.get('status', ''), '')}")
        else:
            out.append(f"### {'공통 (general)' if name == 'general' else name}")
        items = by_project.get(name, [])
        out += ["", HEAD] + [row(r, m) for r, m in items] if items else ["", "기록 없음"]
        out.append("")

    out += ["## 종류별", ""]
    for t in TYPE_ORDER:
        items = [(r, m) for r, m in docs if m["type"] == t]
        if not items:
            continue
        out += [f"<details><summary><b>{TYPE_LABEL[t]}</b> ({len(items)})</summary>", "", HEAD]
        out += [row(r, m) for r, m in items] + ["", "</details>", ""]

    tags = Counter(tag for _, m in docs for tag in m.get("tags", []) if isinstance(m.get("tags"), list))
    out += ["## 태그", ""]
    out.append(" · ".join(f"`{t}` {n}" for t, n in tags.most_common()) or "없음")
    index_md = "\n".join(out).rstrip() + "\n"

    recent = [(r, m) for r, m in docs if m["type"] != "project"][:10]
    block = [START, ""]
    block += [HEAD] + [row(r, m) for r, m in recent] if recent else ["아직 기록이 없습니다."]
    block += ["", f"진행 중·막힌 항목 **{len(open_docs)}개** — 수업 정리는 [course/](course/README.md)", "", END]
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    if START in readme and END in readme:
        pre, rest = readme.split(START, 1)
        post = rest.split(END, 1)[1]
        readme = pre + "\n".join(block) + post

    labs_html = build_labs_index(docs)
    return {"INDEX.md": index_md, "README.md": readme, "labs/index.html": labs_html}


def build_labs_index(docs):
    labs_dir = ROOT / "labs"
    titles = {m.get("lab", "").strip("/").split("/")[-1]: m.get("title") for _, m in docs if m.get("lab")}
    items = []
    for d in sorted(p for p in labs_dir.iterdir() if p.is_dir() and (p / "index.html").exists()):
        name = titles.get(d.name, d.name)
        items.append(f'    <li><a href="{quote(d.name)}/">{html.escape(name)}</a></li>')
    body = "\n".join(items) or "    <li>아직 실습 페이지가 없습니다.</li>"
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Physical AI Lab · 실습 페이지</title>
  <style>
    body {{ font-family: system-ui, "Noto Sans KR", sans-serif; max-width: 720px; margin: 48px auto; padding: 0 20px; line-height: 1.7; color: #1d2433; }}
    h1 {{ font-size: 1.6rem; }} a {{ color: #2457d6; }} li {{ margin: 6px 0; }}
  </style>
</head>
<body>
  <h1>Physical AI Lab · 실습 페이지</h1>
  <p>개념 노트와 짝을 이루는 실습 페이지입니다. (이 파일은 scripts/build_index.py 가 자동으로 만듭니다)</p>
  <ul>
{body}
  </ul>
</body>
</html>
"""


def main():
    check = "--check" in sys.argv
    stale = []
    for rel, content in build().items():
        p = ROOT / rel
        old = p.read_text(encoding="utf-8") if p.exists() else ""
        if old != content:
            stale.append(rel)
            if not check:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")
    if check and stale:
        print("목차가 최신이 아닙니다: " + ", ".join(stale) + "\n  → python3 scripts/build_index.py 실행 후 커밋하세요.")
        sys.exit(1)
    print("갱신함: " + ", ".join(stale) if stale else "목차가 이미 최신입니다.")


if __name__ == "__main__":
    main()
