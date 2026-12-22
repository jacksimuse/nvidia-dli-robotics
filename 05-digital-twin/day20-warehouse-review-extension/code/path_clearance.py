#!/usr/bin/env python3
"""쌓을 자리가 로봇이 다닌 길을 막는지, 앱을 켜지 않고 미리 계산한다.

Day 18 의 MobilityGen 기록(recordings/*/state/common/*.npy 의 robot.position)을 읽어
후보 자리마다 '팔레트 바닥 사각형 ↔ 기록된 경로' 의 최소 거리를 주행 방식별로 구한다.

실행 (numpy · pillow · matplotlib 필요):
    python3 path_clearance.py --data ~/nvidia_dli/work/day20/MobilityGenData \
        --at 3,-8 --at 1.5,-6 --clear 0.6 --json ../assets/path_clearance.json --png ../assets/20-7_paths_vs_stacks.png

주의: 경로는 로봇 중심의 자취다. 로봇 몸의 반폭을 따로 빼지 않으므로 --clear 에 반폭까지 넣어 정한다.
상자는 팔레트(1.2 × 1.0 m)보다 작아 팔레트 바닥만 본다.
"""
import argparse
import glob
import json
import os
from collections import defaultdict

import numpy as np

KIND = {"PatrolScenario": "순찰", "RandomPathFollowingScenario": "무작위 경로",
        "RandomAccelerationScenario": "무작위 가속", "KeyboardTeleoperationScenario": "키보드"}


def load(data, step):
    """기록마다 (이름, 주행 방식, N×2 위치)."""
    out = []
    for rec in sorted(glob.glob(os.path.join(data, "recordings", "*"))):
        files = sorted(glob.glob(os.path.join(rec, "state", "common", "*.npy")))[::step]
        if len(files) < 10:
            continue
        cfg = json.load(open(os.path.join(rec, "config.json")))
        xy = np.array([np.load(f, allow_pickle=True).item()["robot.position"][:2] for f in files], dtype=float)
        out.append((os.path.basename(rec), KIND.get(cfg["scenario_type"], cfg["scenario_type"]), xy))
    return out


def distance(xy, cx, cy, size):
    """점들과 사각형(중심 cx, cy) 사이 최소 거리. 사각형 안이면 0."""
    dx = np.maximum(np.abs(xy[:, 0] - cx) - size[0] / 2, 0)
    dy = np.maximum(np.abs(xy[:, 1] - cy) - size[1] / 2, 0)
    return float(np.hypot(dx, dy).min())


def load_map(data):
    """(점유 여부 배열, 해상도, 원점). 지도가 없으면 None. 어두운 칸(선반 · 벽 · 모르는 곳)은 놓을 수 없는 칸."""
    from PIL import Image
    maps = sorted(glob.glob(os.path.join(data, "maps", "*", "map.png")))
    if not maps:
        return None
    meta = dict(ln.split(":", 1) for ln in open(maps[-1].replace("map.png", "map.yaml")) if ":" in ln)
    img = np.asarray(Image.open(maps[-1]).convert("L"))
    return img < 250, float(meta["resolution"]), json.loads(meta["origin"])


def on_obstacle(m, cx, cy, size):
    """팔레트 바닥이 지도에서 빈 칸이 아닌 곳에 걸치나. 경로가 없는 이유가 '선반이 있어서'인 자리를 거른다."""
    if m is None:
        return False
    occ, res, org = m
    h, w = occ.shape
    c0, c1 = int((cx - size[0] / 2 - org[0]) / res), int((cx + size[0] / 2 - org[0]) / res)
    r0, r1 = h - 1 - int((cy + size[1] / 2 - org[1]) / res), h - 1 - int((cy - size[1] / 2 - org[1]) / res)
    if c0 < 0 or r0 < 0 or c1 >= w or r1 >= h:
        return True
    return bool(occ[r0:r1 + 1, c0:c1 + 1].any())


def draw(png, m, recs, rows, size):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for n in ("Noto Sans CJK KR", "Noto Sans CJK JP", "NanumGothic"):
        if any(f.name == n for f in font_manager.fontManager.ttflist):
            plt.rcParams["font.family"] = n
            break
    plt.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(figsize=(8, 7), dpi=110)
    if m is not None:
        occ, res, org = m
        h, w = occ.shape
        ax.imshow(~occ, cmap="gray", extent=[org[0], org[0] + w * res, org[1], org[1] + h * res], alpha=0.45)
    for _, kind, xy in recs:
        ax.plot(xy[:, 0], xy[:, 1], lw=1.6 if kind == "순찰" else 0.7,
                color="#444441" if kind == "순찰" else "#9A9890", alpha=0.8)
    for r in rows:
        c = "#BA7517" if r["blocked"] or r["obstacle"] else "#1D9E75"
        ax.add_patch(plt.Rectangle((r["x"] - size[0] / 2, r["y"] - size[1] / 2), *size, fc=c, ec="black", zorder=5))
        ax.annotate(f"({r['x']:g}, {r['y']:g})\n{r['min_m']:.2f} m · {'선반 위' if r['obstacle'] else str(r['blocked']) + '개'}", (r["x"] + 0.8, r["y"]),
                    fontsize=9, va="center", zorder=6, bbox=dict(fc="white", ec=c, alpha=0.9))
    xs, ys = [r["x"] for r in rows], [r["y"] for r in rows]
    ax.set_xlim(min(xs) - 5, max(xs) + 6)
    ax.set_ylim(min(ys) - 4, max(ys) + 4)
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    ax.set_title("쌓을 자리와 로봇이 다닌 길 — 진한 선 순찰 · 옅은 선 그 밖의 기록")
    fig.tight_layout()
    fig.savefig(png)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="MobilityGenData 폴더 (recordings/ 와 maps/ 가 있는 곳)")
    ap.add_argument("--at", action="append", required=True, help="후보 자리 x,y (m) · 여러 번")
    ap.add_argument("--size", type=float, nargs=2, default=[1.2, 1.0], help="팔레트 바닥 x y (m)")
    ap.add_argument("--clear", type=float, default=0.6, help="이보다 가까우면 막힘 (m)")
    ap.add_argument("--step", type=int, default=20, help="몇 스텝마다 읽을지")
    ap.add_argument("--json")
    ap.add_argument("--png")
    a = ap.parse_args()
    data = os.path.expanduser(a.data)
    recs = load(data, a.step)
    m = load_map(data)
    total = defaultdict(int)
    for _, k, _ in recs:
        total[k] += 1
    print(f"경로 {len(recs)}개: " + " · ".join(f"{k} {n}" for k, n in total.items()))
    rows = []
    for at in a.at:
        x, y = map(float, at.split(","))
        d = [(distance(xy, x, y, a.size), k) for _, k, xy in recs]
        by = defaultdict(int)
        for v, k in d:
            by[k] += v < a.clear
        n = sum(by.values())
        rows.append({"name": f"({x:g}, {y:g})", "x": x, "y": y, "min_m": round(min(d)[0], 2), "blocked": n, "obstacle": on_obstacle(m, x, y, a.size), "paths": len(d),
                     "min_by_kind": {k: round(min(v for v, kk in d if kk == k), 2) for k in total},
                     "by_kind": {k: [by[k], total[k]] for k in total}})
        print(f"({x:5.1f}, {y:5.1f})  최소 {min(d)[0]:.2f} m  막히는 경로 {n}/{len(d)}  "
              + " · ".join(f"{k} {by[k]}/{total[k]} ({rows[-1]['min_by_kind'][k]:.2f} m)" for k in total) + ("  → 선반 · 벽과 겹침" if rows[-1]["obstacle"] else "  → 막힘" if n else "  → 통과"))
    if a.json:
        json.dump({"clear_m": a.clear, "pallet_m": a.size, "rows": rows}, open(a.json, "w"), ensure_ascii=False, indent=1)
    if a.png:
        draw(a.png, m, recs, rows, a.size)


if __name__ == "__main__":
    main()
