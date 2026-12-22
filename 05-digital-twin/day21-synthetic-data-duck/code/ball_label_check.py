#!/usr/bin/env python3
"""뽑힌 공 가운데 몇 개가 실제로 레이블(상자)이 됐는지, 안 된 공은 어디에 놓였는지 센다.

거리 분포를 '뽑힌 값(params.jsonl)'으로만 세면, 화면에 안 보이는 공도 채워진 것으로 나온다.
그래서 뽑힌 공마다 같은 이미지의 prim 경로 목록에 그 공이 있는지 맞춰 본다.

실행 (표준 라이브러리만):
    python3 ball_label_check.py ~/nvidia_dli/work/day23/datasets/seeded_100 \
        ~/nvidia_dli/work/day23/datasets/far_ball --json ../assets/ball_label_check.json

가정: 물건을 놓는 범위 ±2.4 m, 벽 ±3.0 m (생성 스크립트의 놀이방 크기).
      구 모양 공은 뽑은 순서대로 Ball120 · Ball50Yellow prim 을 쓴다.
"""
import argparse
import json
import os
from collections import Counter

ROOM, WALL = 2.4, 3.0
SPHERES = ("Ball120", "Ball50Yellow")


def check(run):
    c = Counter()
    for line in open(os.path.join(run, "params.jsonl")):
        p = json.loads(line)
        prims = json.load(open(os.path.join(run, f"bounding_box_2d_tight_prim_paths_{p['frame']:06d}.json")))
        for i, b in enumerate(p["balls"]["list"]):
            name = SPHERES[i] if b["type"] == "sphere" else b["type"]
            seen = any("/" + name in x for x in prims)
            m = max(abs(b["x"]), abs(b["y"]))
            c["방 안" if m < ROOM else "벽 앞" if m < WALL else "벽 너머", seen] += 1
            c["2 m 이상" if b["distance_m"] >= 2 else "2 m 미만", seen] += 1
    return c


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("runs", nargs="+")
ap.add_argument("--json")
a = ap.parse_args()
out = []
for run in a.runs:
    run = os.path.expanduser(run)
    c = check(run)
    row = {"name": os.path.basename(run.rstrip("/"))}
    print(f"\n{row['name']}\n  {'':10}{'뽑힘':>6}{'레이블':>6}{'없음':>6}")
    for k in ("방 안", "벽 앞", "벽 너머", "2 m 미만", "2 m 이상"):
        row[k] = {"drawn": c[k, True] + c[k, False], "labelled": c[k, True]}
        print(f"  {k:10}{row[k]['drawn']:>6}{c[k, True]:>8}{c[k, False]:>8}")
    out.append(row)
if a.json:
    json.dump(out, open(a.json, "w"), ensure_ascii=False, indent=1)
