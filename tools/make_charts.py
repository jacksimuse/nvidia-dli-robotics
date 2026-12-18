#!/usr/bin/env python3
"""일차 폴더의 assets/charts.json 을 읽어 SVG 차트를 만든다 (GitHub · 사이트 · 노션 공통 그림).

  python3 tools/make_charts.py                      # 저장소 전체의 charts.json
  python3 tools/make_charts.py 02-sil-hil/day07-hil-sdg
  python3 tools/make_charts.py --png 03-sim-interfaces/day10-nav2-sil-testing   # 노션 업로드용 PNG 도 함께 생성 (assets/_notion/*.png, gitignore)

charts.json 형식 (차트 하나 = 항목 하나):
  {"charts": [
    {"file": "compare_same_val.svg", "type": "grouped_bar",
     "title": "...", "categories": ["mAP50", ...],
     "series": [{"name": "plain", "values": [...], "role": "base"},
                {"name": "all",   "values": [...], "role": "main"}],
     "reference": {"name": "강의 수치", "values": [[...], [...]]},   # 선택 — 시리즈별 눈금
    {"type": "hbar", ..., "highlight": "min" | "max" | "none"}   # 초록 강조 막대 (기본 min)
     "ylim": [0, 1], "fmt": ".2f", "source": "출처 한 줄"},   # fmt = 막대 값 표시 형식 (기본 .2f)
    {"type": "hbar", "categories": [...], "values": [...], "limit": 33.3, "limit_label": "...", "unit": "ms"},
    #   "limit_is_min": true → 한계보다 작은 막대를 경고(주황), 나머지를 초록으로 (통로 폭처럼 모자라면 안 되는 값)
    {"type": "line", "x": [...], "series": [...], "xlabel": "...", "ylabel": "...", "invert_x": true}
  ]}

값은 결과 JSON 에서 "src": "practice/results/benchmark.json#rows.*.p95_ms" 처럼 끌어올 수도 있다 (hbar 만).
숫자는 실제로 재서 확인한 값만 넣는다. 강의 수치는 reference 로 구분한다.
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

# 색: 기준(회색) · 주인공(초록) · 경고(주황) — 3색 이내
C_BASE, C_MAIN, C_WARN, C_REF, C_TEXT, C_GRID = "#9A9890", "#1D9E75", "#BA7517", "#444441", "#2C2C2A", "#E4E2DA"


def set_font():
    for name in ("Noto Sans CJK KR", "Noto Sans KR", "NanumGothic", "Malgun Gothic", "Apple SD Gothic Neo",
                 "Noto Sans CJK JP", "Noto Sans CJK SC"):
        if any(f.name == name for f in font_manager.fontManager.ttflist):
            plt.rcParams["font.family"] = name
            break
    else:
        print("⚠️ 한글 글꼴을 못 찾음 — sudo apt install fonts-noto-cjk", file=sys.stderr)
    plt.rcParams.update({
        "axes.unicode_minus": False, "svg.fonttype": "path", "font.size": 10,
        "axes.edgecolor": C_GRID, "axes.labelcolor": C_TEXT, "xtick.color": C_TEXT, "ytick.color": C_TEXT,
        "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 100,
        "svg.hashsalt": "physical-ai-lab",   # 같은 데이터면 같은 파일 (커밋 잡음 방지)
    })


def pull(base: Path, src: str):
    """'파일#키.*.키' → (이름 목록, 값 목록)"""
    path, _, keys = src.partition("#")
    data = json.loads((base / path).read_text(encoding="utf-8"))
    parts = keys.split(".")
    star = parts.index("*")
    node = data
    for k in parts[:star]:
        node = node[k]
    names, vals = [], []
    for name, item in node.items():
        for k in parts[star + 1:]:
            item = item[k]
        names.append(name)
        vals.append(item)
    return names, vals


EXPORT_PNG = False


def finish(fig, ax, spec, out: Path):
    if spec.get("title"):
        ax.set_title(spec["title"], loc="left", fontsize=12, color=C_TEXT, pad=12)
    if spec.get("source"):
        fig.text(0.01, 0.01, spec["source"], fontsize=8, color="#888780")
    fig.tight_layout(rect=(0, 0.04 if spec.get("source") else 0, 1, 1))
    fig.savefig(out, format="svg", transparent=False, facecolor="white", metadata={"Date": None})
    if EXPORT_PNG:
        png_dir = out.parent / "_notion"
        png_dir.mkdir(exist_ok=True)
        png_out = png_dir / (out.stem + ".png")
        fig.savefig(png_out, format="png", dpi=180, transparent=False, facecolor="white")
        print(png_out.relative_to(ROOT).as_posix())
    plt.close(fig)


def grouped_bar(spec, out):
    cats, series = spec["categories"], spec["series"]
    n = len(series)
    w = 0.8 / n
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    ref = spec.get("reference")
    for i, s in enumerate(series):
        color = C_MAIN if s.get("role") == "main" else C_BASE
        xs = [c + (i - (n - 1) / 2) * w for c in range(len(cats))]
        bars = ax.bar(xs, s["values"], width=w * 0.92, color=color, label=s["name"], zorder=2)
        top = spec.get("ylim", [0, max(max(x["values"]) for x in series)])[1]
        for b, v in zip(bars, s["values"]):   # 값은 막대 안쪽에 (기준 눈금과 겹치지 않게), 짧은 막대는 위에
            label = format(v, spec.get("fmt", ".2f"))
            if v < top * 0.12:
                ax.text(b.get_x() + b.get_width() / 2, v + top * 0.02, label,
                        ha="center", va="bottom", fontsize=9, color=color, fontweight="bold")
            else:
                ax.text(b.get_x() + b.get_width() / 2, v / 2, label,
                        ha="center", va="center", fontsize=9, color="white")
        if ref:
            for x, rv in zip(xs, ref["values"][i]):
                ax.plot([x - w * 0.46, x + w * 0.46], [rv, rv], color=C_REF, lw=1.6, zorder=3)
    if ref:
        ax.plot([], [], color=C_REF, lw=1.6, label=ref["name"])
    ax.set_xticks(range(len(cats)), cats)
    ax.set_ylim(*spec.get("ylim", (0, max(max(s["values"]) for s in series) * 1.15)))
    ax.yaxis.grid(True, color=C_GRID, zorder=0)
    ax.legend(frameon=False, ncol=n + (1 if ref else 0), loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=9,
              borderaxespad=0.2)
    if spec.get("title"):
        ax.set_title(spec["title"], loc="left", fontsize=12, color=C_TEXT, pad=26)
        spec = {**spec, "title": None}
    finish(fig, ax, spec, out)


def hbar(spec, base, out):
    if "src" in spec:
        cats, vals = pull(base, spec["src"])
    else:
        cats, vals = spec["categories"], spec["values"]
    unit, limit = spec.get("unit", ""), spec.get("limit")
    fig, ax = plt.subplots(figsize=(7.2, 0.55 * len(cats) + 1.2))
    hl = spec.get("highlight", "min")          # min · max · none — 초록으로 강조할 막대
    best = {"min": min(vals), "max": max(vals)}.get(hl)
    floor = spec.get("limit_is_min", False)    # True: 한계보다 작으면 경고 (통로 폭 · 마찰처럼 모자라면 안 되는 값)
    if floor:
        colors = [C_WARN if v < limit else C_MAIN for v in vals]
    else:
        colors = [C_WARN if (limit and v > limit) else (C_MAIN if v == best else C_BASE) for v in vals]
    ys = range(len(cats))[::-1]
    ax.barh(list(ys), vals, color=colors, height=0.6, zorder=2)
    for y, v in zip(ys, vals):
        ax.text(v, y, f"  {spec.get('fmt', '{:g}').format(v)} {unit}", va="center", fontsize=9, color=C_TEXT)
    ax.set_yticks(list(ys), cats)
    if limit:
        ax.axvline(limit, color=C_WARN, ls="--", lw=1.2, zorder=3)
        if floor:   # 아래쪽 빈자리에 표시 (제목 · 눈금과 겹치지 않게)
            ax.set_ylim(-1.0, len(cats) - 0.5)
        ax.text(limit, -0.7 if floor else len(cats) - 0.45, f" {spec.get('limit_label', '한계')} {limit:g} {unit}",
                color=C_WARN, fontsize=9, va="center" if floor else "bottom")
    ax.set_xlim(0, max(vals + ([limit] if limit else [])) * 1.22)
    ax.xaxis.grid(True, color=C_GRID, zorder=0)
    if "," in spec.get("fmt", ""):
        from matplotlib.ticker import StrMethodFormatter
        ax.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    if spec.get("xlabel"):
        ax.set_xlabel(spec["xlabel"])
    finish(fig, ax, spec, out)


def line(spec, out):
    """x 는 측정한 조건 — 간격이 고르지 않아도 같은 간격으로 놓는다 (xticklabels 로 이름 표시)."""
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    xs = list(range(len(spec["x"])))
    for s in spec["series"]:
        color = C_MAIN if s.get("role") == "main" else C_BASE
        ax.plot(xs, s["values"], marker="o", color=color, label=s["name"], zorder=3)
        for x, v in zip(xs, s["values"]):
            ax.annotate(f"{v:g}", (x, v), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8.5)
        if s.get("band"):
            lo, hi = zip(*s["band"])
            ax.fill_between(xs, lo, hi, color=color, alpha=0.15, lw=0, zorder=2)
    ax.set_xticks(xs, [str(x) for x in spec.get("xticklabels", spec["x"])])
    if all(float(v).is_integer() for s in spec["series"] for v in s["values"]):
        from matplotlib.ticker import MaxNLocator
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_xlim(-0.3, len(xs) - 0.7)
    if spec.get("hline"):
        ax.axhline(spec["hline"]["y"], color=C_WARN, ls="--", lw=1.2)
        ax.text(-0.25, spec["hline"]["y"] + 0.25, spec["hline"]["label"], color=C_WARN, fontsize=9, va="bottom")
    ax.set_xlabel(spec.get("xlabel", ""))
    ax.set_ylabel(spec.get("ylabel", ""))
    ax.yaxis.grid(True, color=C_GRID, zorder=0)
    if len(spec["series"]) > 1:
        ax.legend(frameon=False, fontsize=9)
    finish(fig, ax, spec, out)


def build(spec_file: Path):
    base = spec_file.parent.parent          # dayNN 폴더
    specs = json.loads(spec_file.read_text(encoding="utf-8"))["charts"]
    for spec in specs:
        out = spec_file.parent / spec["file"]
        {"grouped_bar": lambda: grouped_bar(spec, out),
         "hbar": lambda: hbar(spec, base, out),
         "line": lambda: line(spec, out)}[spec["type"]]()
        print(out.relative_to(ROOT).as_posix())


def main():
    global EXPORT_PNG
    set_font()
    args = [a for a in sys.argv[1:] if a != "--png"]
    EXPORT_PNG = "--png" in sys.argv[1:]
    targets = [ROOT / a for a in args] or [ROOT]
    files = sorted(f for t in targets for f in t.rglob("assets/charts.json"))
    if not files:
        print("charts.json 이 없습니다.")
    for f in files:
        build(f)


if __name__ == "__main__":
    main()
