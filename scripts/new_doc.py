#!/usr/bin/env python3
"""템플릿으로 새 기록 문서를 만들고, 만든 파일 경로를 출력한다.

예)
  python3 scripts/new_doc.py log "WSL ROS2 노드 탐색 문제 해결" --slug wsl-ros2-discovery --project unity-digital-twin --tags ros2,wsl
  python3 scripts/new_doc.py exp "큐브 질량 0.05kg 파지" --slug cube-mass-005 --project isaac-sim-franka-pick-place --tags isaac-sim,grasp
  python3 scripts/new_doc.py ts "포트 10000 연결 거부" --slug port-10000-refused --tags ros2,unity
  python3 scripts/new_doc.py concept "회전행렬" --slug rotation-matrix --tags kinematics
  python3 scripts/new_doc.py part "BLDC(Brushless DC) 모터" --slug bldc-motor --category actuator --tags motor
  python3 scripts/new_doc.py weekly "MoveIt2 기초" --slug moveit2-basics --tags moveit2
  python3 scripts/new_doc.py project "Unity 물류 라인 디지털트윈" --slug unity-digital-twin
  (이관할 때) --date 2026-11-13 으로 원래 날짜 지정
"""
import argparse
import datetime as dt
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "templates"
KST = dt.timezone(dt.timedelta(hours=9))

TEMPLATE_FILE = {
    "log": "log.md",
    "exp": "experiment.md",
    "ts": "troubleshooting.md",
    "concept": "concept.md",
    "part": "part-card.md",
    "weekly": "weekly.md",
    "project": "project-readme.md",
}


def fail(msg: str) -> None:
    print(f"오류: {msg}", file=sys.stderr)
    sys.exit(1)


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.strip().lower()).strip("-")
    return s[:60]


def next_number(folder: Path, prefix: str) -> int:
    nums = []
    for p in folder.glob(f"{prefix}-*.md"):
        m = re.match(rf"{prefix}-(\d+)", p.name)
        if m:
            nums.append(int(m.group(1)))
    return max(nums, default=0) + 1


def main() -> None:
    ap = argparse.ArgumentParser(description="새 기록 문서 만들기")
    ap.add_argument("kind", choices=TEMPLATE_FILE.keys())
    ap.add_argument("title")
    ap.add_argument("--slug", help="영문 소문자-하이픈 (없으면 제목에서 영문만 추출)")
    ap.add_argument("--project", default="general", help="projects/ 폴더 이름")
    ap.add_argument("--tags", default="", help="쉼표로 구분: ros2,unity")
    ap.add_argument("--category", default="misc", help="부품 분류 (part 전용)")
    ap.add_argument("--date", help="YYYY-MM-DD (기본: 오늘, KST)")
    ap.add_argument("--force", action="store_true", help="같은 파일이 있어도 덮어쓰기")
    a = ap.parse_args()

    day = dt.date.fromisoformat(a.date) if a.date else dt.datetime.now(KST).date()
    slug = a.slug or slugify(a.title)
    if not slug or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug):
        fail(f"슬러그 '{slug}' 가 규칙(영문 소문자·숫자·하이픈)에 맞지 않습니다. --slug 로 지정하세요.")
    tags = ", ".join(t.strip().lower() for t in a.tags.split(",") if t.strip())

    iso_year, iso_week, _ = day.isocalendar()
    ctx = {
        "title": a.title,
        "date": day.isoformat(),
        "project": a.project,
        "tags": tags,
        "slug": slug,
        "category": a.category,
        "id": "",
        "week": f"{iso_year}-W{iso_week:02d}",
    }

    if a.project != "general" and a.kind != "project" and not (ROOT / "projects" / a.project).is_dir():
        have = ", ".join(sorted(p.name for p in (ROOT / "projects").iterdir() if p.is_dir()))
        fail(f"프로젝트 '{a.project}' 가 없습니다. 있는 프로젝트: {have}\n"
             f"  새로 만들려면: python3 scripts/new_doc.py project \"<이름>\" --slug {a.project}")

    extra_dirs = []
    if a.kind == "log":
        path = ROOT / "logs" / f"{day:%Y}" / f"{day:%m}" / f"{day.isoformat()}_{slug}.md"
    elif a.kind == "exp":
        if a.project == "general":
            fail("실험은 --project 가 필요합니다.")
        folder = ROOT / "projects" / a.project / "experiments"
        ctx["id"] = f"EXP-{next_number(folder, 'EXP'):03d}"
        path = folder / f"{ctx['id']}_{slug}.md"
    elif a.kind == "ts":
        folder = ROOT / "troubleshooting"
        ctx["id"] = f"TS-{next_number(folder, 'TS'):03d}"
        path = folder / f"{ctx['id']}_{slug}.md"
    elif a.kind == "concept":
        path = ROOT / "docs" / "concepts" / f"{slug}.md"
        extra_dirs.append(ROOT / "labs" / slug)
    elif a.kind == "part":
        path = ROOT / "docs" / "parts" / a.category / f"{slug}.md"
        extra_dirs.append(path.parent / "img")
    elif a.kind == "weekly":
        path = ROOT / "capstone" / "weekly" / f"{ctx['week']}_{slug}.md"
    else:  # project
        ctx["project"] = slug
        base = ROOT / "projects" / slug
        path = base / "README.md"
        extra_dirs += [base / "experiments", base / "src", base / "media"]

    if path.exists() and not a.force:
        fail(f"이미 있습니다: {path.relative_to(ROOT)}  (그 파일에 이어서 쓰거나 다른 --slug 를 쓰세요)")

    text = (TEMPLATES / TEMPLATE_FILE[a.kind]).read_text(encoding="utf-8")
    for k, v in ctx.items():
        text = text.replace("{{" + k + "}}", v)

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    for d in extra_dirs:
        d.mkdir(parents=True, exist_ok=True)
        keep = d / ".gitkeep"
        if not any(d.iterdir()):
            keep.touch()

    print(path.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    main()
