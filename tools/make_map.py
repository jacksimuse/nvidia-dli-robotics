#!/usr/bin/env python3
"""curriculum.yaml → 커리큘럼 지도 SVG.

  python3 tools/make_map.py        # assets/curriculum-map.svg (README 그림)

가운데 시작점에서 모듈마다 정해진 방향(angle)으로 일차가 뻗고, 선은 먼저 들은 일차를 잇는다.
사이트 첫 화면(tools/build_site.py)도 같은 함수로 누를 수 있는 지도를 만든다.
"""
import html
import json
import math
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
W, H = 1040, 800
CX, CY = 520, 400
R0, STEP = 108, 72            # 첫 일차 반지름, 일차 간격
OFFSET = [7, -8, 8, -7, 6, -6]  # 한 줄로 겹치지 않게 일차마다 조금씩 비틀기 (도)
BG, INK, MUTED, LINE = "#0f172a", "#e2e8f0", "#94a3b8", "#475569"
FONT = "'Noto Sans KR','Apple SD Gothic Neo','Malgun Gothic',sans-serif"
STATUS = {"done": "완료", "wip": "일부 실습 남음", "planned": "예정"}


def load():
    data = yaml.safe_load((ROOT / "curriculum.yaml").read_text(encoding="utf-8"))
    mods = {m["id"]: m for m in data["modules"]}
    count = {}
    for d in data["days"]:
        m = mods[d["module"]]
        i = count.get(m["id"], 0)
        count[m["id"]] = i + 1
        off = OFFSET[i % len(OFFSET)]
        a = math.radians(m["angle"] + off)
        d["side"] = 1 if off > 0 else -1     # 이름표는 비튼 쪽 바깥에
        r = R0 + STEP * i
        d["x"], d["y"] = CX + r * math.sin(a), CY - r * math.cos(a)
        d["num"] = d["id"][-2:]
        d["href"] = f"{m['folder']}/{d['folder']}/" if d.get("folder") and m.get("folder") else None
    for m in data["modules"]:
        m["days"] = count.get(m["id"], 0)
    return data, mods


def pt(angle, r):
    a = math.radians(angle)
    return CX + r * math.sin(a), CY - r * math.cos(a)


def wedge(span, r):
    a0, a1 = span
    if a1 <= a0:
        a1 += 360
    x1, y1 = pt(a0, r)
    x2, y2 = pt(a1, r)
    return f"M{CX},{CY} L{x1:.1f},{y1:.1f} A{r},{r} 0 {int(a1 - a0 > 180)} 1 {x2:.1f},{y2:.1f} Z"


def esc(s):
    return html.escape(str(s), quote=True)


def svg(interactive=False):
    data, mods = load()
    days = {d["id"]: d for d in data["days"]}
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'font-family="{FONT}" role="img" aria-label="커리큘럼 지도: 가운데 시작점에서 모듈별로 일차가 뻗어 나간다"'
         + (' class="cmap-svg"' if interactive else "") + ">",
         f'<rect width="{W}" height="{H}" rx="18" fill="{BG}"/>']
    # 모듈 구역: 옅은 부채꼴 + 경계 점선 + 이름
    for m in data["modules"]:
        o.append(f'<path d="{wedge(m["span"], 360)}" fill="{m["color"]}" fill-opacity=".07"/>')
        x, y = pt(m["span"][0], 360)
        o.append(f'<line x1="{CX}" y1="{CY}" x2="{x:.1f}" y2="{y:.1f}" stroke="{LINE}" stroke-dasharray="3 6" stroke-opacity=".6"/>')
        a0, a1 = m["span"]
        a = math.radians((a0 + (a1 + 360 if a1 <= a0 else a1)) / 2)     # 모듈 이름은 구역 가운데 방향, 바깥 타원 위에
        tx, ty = CX + 455 * math.sin(a), CY - 372 * math.cos(a)
        anchor = "middle"
        if tx < 200:
            tx, anchor = 24, "start"
        elif tx > W - 200:
            tx, anchor = W - 24, "end"
        o.append(f'<text x="{tx:.1f}" y="{ty + 5:.1f}" text-anchor="{anchor}" font-size="15" font-weight="700" fill="{m["color"]}">{esc(m["title"])}</text>')
    # 선수 관계 선
    def edge(x1, y1, x2, y2, bright, bend=0.18):
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        qx, qy = mx + (CX - mx) * bend, my + (CY - my) * bend   # 같은 모듈은 가운데 쪽, 다른 모듈로 가는 선은 바깥쪽으로 휘게
        o.append(f'<path d="M{x1:.1f},{y1:.1f} Q{qx:.1f},{qy:.1f} {x2:.1f},{y2:.1f}" fill="none" '
                 f'stroke="{INK if bright else LINE}" stroke-opacity="{.55 if bright else .9}" stroke-width="2"'
                 + ("" if bright else ' stroke-dasharray="5 5"') + "/>")
    first = data["days"][0]
    edge(CX, CY, first["x"], first["y"], True)
    for d in data["days"]:
        for r in d.get("requires", []):
            p = days[r]
            edge(p["x"], p["y"], d["x"], d["y"], d["status"] != "planned",
                 0.18 if p["module"] == d["module"] else -0.45)
    # 아직 시작 안 한 모듈: 점선 원 하나
    for m in data["modules"]:
        if m["days"]:
            continue
        x, y = pt(m["angle"], 250)
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="34" fill="{BG}" stroke="{m["color"]}" stroke-width="2" stroke-dasharray="6 5"/>')
        o.append(f'<text x="{x:.1f}" y="{y + 5:.1f}" text-anchor="middle" font-size="13" fill="{m["color"]}">예정</text>')
        o.append(f'<text x="{x:.1f}" y="{y + 56:.1f}" text-anchor="middle" font-size="13" fill="{MUTED}">{esc(m["short"])}</text>')
    # 가운데 시작점
    o.append(f'<circle cx="{CX}" cy="{CY}" r="46" fill="#1e293b" stroke="{INK}" stroke-opacity=".5" stroke-width="2"/>')
    o.append(f'<text x="{CX}" y="{CY - 4}" text-anchor="middle" font-size="15" font-weight="700" fill="{INK}">시작</text>')
    o.append(f'<text x="{CX}" y="{CY + 16}" text-anchor="middle" font-size="11" fill="{MUTED}">2026-11-23</text>')
    # 일차 원
    for d in data["days"]:
        m = mods[d["module"]]
        x, y, c = d["x"], d["y"], m["color"]
        attrs = f'class="cmap-day" data-id="{d["id"]}" tabindex="0"' if interactive else ""
        if interactive and d["href"]:
            o.append(f'<a href="{d["href"]}" {attrs}>')
        else:
            o.append(f"<g {attrs}>")
        o.append(f'<title>Day {d["num"]} · {esc(d["label"])}</title>')
        if d.get("mission"):
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="31" fill="none" stroke="{c}" stroke-width="2" stroke-opacity=".8"/>')
        if d["status"] == "done":
            o.append(f'<circle class="dot" cx="{x:.1f}" cy="{y:.1f}" r="24" fill="{c}"/>')
            fg = BG
        elif d["status"] == "wip":
            o.append(f'<circle class="dot" cx="{x:.1f}" cy="{y:.1f}" r="24" fill="{c}" fill-opacity=".28" stroke="{c}" stroke-width="3"/>')
            o.append(f'<path d="M{x:.1f},{y - 24:.1f} A24,24 0 0 1 {x:.1f},{y + 24:.1f} Z" fill="{c}"/>')
            fg = INK
        else:
            o.append(f'<circle class="dot" cx="{x:.1f}" cy="{y:.1f}" r="24" fill="{BG}" stroke="{c}" stroke-width="2" stroke-dasharray="5 4"/>')
            fg = c
        o.append(f'<text x="{x:.1f}" y="{y + 6:.1f}" text-anchor="middle" font-size="16" font-weight="700" fill="{fg}"'
                 + (' paint-order="stroke" stroke="#0f172a" stroke-width="3"' if d["status"] == "wip" else "") + f'>{d["num"]}</text>')
        # 이름표: 모듈 방향에 수직으로, 원을 비튼 쪽 바깥에 (지그재그 양옆으로 번갈아)
        ma = math.radians(m["angle"])
        side = d["side"]
        nx, ny = math.cos(ma) * side, math.sin(ma) * side
        gap = 40 if d.get("mission") else 34
        lx, ly = x + nx * gap, y + ny * (gap + 6) + 5
        anchor = "middle" if abs(nx) < .35 else ("start" if nx > 0 else "end")
        o.append(f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" '
                 f'font-size="13" fill="{INK}" paint-order="stroke" stroke="{BG}" stroke-width="4">{esc(d["label"])}</text>')
        o.append("</a>" if interactive and d["href"] else "</g>")
    # 범례
    lx, ly = 28, H - 92
    o.append(f'<g font-size="12" fill="{MUTED}">')
    o.append(f'<circle cx="{lx + 10}" cy="{ly}" r="8" fill="{INK}"/><text x="{lx + 26}" y="{ly + 4}">완료</text>')
    o.append(f'<circle cx="{lx + 10}" cy="{ly + 24}" r="8" fill="{INK}" fill-opacity=".28" stroke="{INK}" stroke-width="2"/>'
             f'<path d="M{lx + 10},{ly + 16} A8,8 0 0 1 {lx + 10},{ly + 32} Z" fill="{INK}"/><text x="{lx + 26}" y="{ly + 28}">일부 실습 남음</text>')
    o.append(f'<circle cx="{lx + 10}" cy="{ly + 48}" r="8" fill="none" stroke="{INK}" stroke-dasharray="3 3"/><text x="{lx + 26}" y="{ly + 52}">예정</text>')
    o.append(f'<circle cx="{lx + 10}" cy="{ly + 72}" r="7" fill="none" stroke="{INK}"/><circle cx="{lx + 10}" cy="{ly + 72}" r="10" fill="none" stroke="{INK}"/>'
             f'<text x="{lx + 26}" y="{ly + 76}">통합 미션</text>')
    o.append("</g>")
    done = sum(d["status"] == "done" for d in data["days"])
    o.append(f'<text x="{W - 28}" y="{H - 28}" text-anchor="end" font-size="12" fill="{MUTED}">'
             f'{done} / {data["course"]["days_total"]} 일차 · 선은 먼저 들으면 좋은 일차를 잇습니다</text>')
    o.append("</svg>")
    return "\n".join(o)


def panel_data():
    """사이트 오른쪽 창에 쓰는 일차 정보 (JSON)."""
    data, mods = load()
    days = {d["id"]: d for d in data["days"]}
    out = {}
    for d in data["days"]:
        m = mods[d["module"]]
        out[d["id"]] = {
            "title": f'Day {d["num"]} · {d["label"]}', "module": m["title"], "color": m["color"],
            "status": STATUS[d["status"]], "topic": d.get("topic", ""), "made": d.get("made", ""),
            "mission": bool(d.get("mission")), "href": d["href"],
            "requires": [{"id": r, "title": f'Day {days[r]["num"]} · {days[r]["label"]}', "href": days[r]["href"]}
                         for r in d.get("requires", [])],
            "next": [{"id": n["id"], "title": f'Day {n["num"]} · {n["label"]}', "href": n["href"]}
                     for n in data["days"] if d["id"] in n.get("requires", [])],
        }
    return json.dumps(out, ensure_ascii=False)


if __name__ == "__main__":
    out = ROOT / "assets" / "curriculum-map.svg"
    out.parent.mkdir(exist_ok=True)
    out.write_text(svg() + "\n", encoding="utf-8")
    print(f"지도 → {out.relative_to(ROOT)}")
