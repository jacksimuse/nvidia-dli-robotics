#!/usr/bin/env python3
"""MobilityGen 기록 전체를 한 줄씩 요약한다 — 로봇 · 주행 방식 · 길이 · 이동 거리 · 넘어짐 · 렌더한 장 수.

실습 l2 · l6 은 그림을 그려 주지만, 기록마다의 숫자를 표로 보고 싶어 따로 썼다.
Isaac Sim 없이 numpy 만으로 recordings/ 의 state/common/*.npy 를 읽는다.

실행:
    python3 recording_summary.py $MOBILITY_GEN_DATA                       # 기록 전체
    python3 recording_summary.py $MOBILITY_GEN_DATA --list dataset_v1.txt # 고른 기록만 합계
    python3 recording_summary.py $MOBILITY_GEN_DATA --json rows.json      # 표를 JSON 으로도 저장

가정:
    - 한 스텝 = 5 ms (13.3 초 기록 ≈ 2667 스텝). 실습 l6 의 합계 시간(69개 3524 초)과 같게 나온다.
    - 넘어짐 = 몸통 높이 최저값이 0.3 m 아래 (H1 만 해당, Carter 는 바퀴라 0 근처가 정상).
"""
import argparse
import glob
import json
import os

import numpy as np

DT = 0.005          # 한 스텝 (s)
SAMPLE = 20         # 위치는 20 스텝마다 읽어 거리 계산 (빠르게)
FALL_Z = 0.3        # H1 넘어짐 판정 높이 (m)


def summarize(rec_dir, replay_root):
    name = os.path.basename(rec_dir.rstrip("/"))
    cfg = json.load(open(os.path.join(rec_dir, "config.json")))
    files = sorted(glob.glob(os.path.join(rec_dir, "state/common/*.npy")))
    xy, z = [], []
    for f in files[::SAMPLE]:
        s = np.load(f, allow_pickle=True).item()
        xy.append(s["robot.position"][:2])
        z.append(float(s["robot.position"][2]))
    xy = np.array(xy)
    dist = float(np.linalg.norm(np.diff(xy, axis=0), axis=1).sum()) if len(xy) > 1 else 0.0
    rgb = os.path.join(replay_root, name, "state/rgb/robot.front_camera.left.rgb_image")
    is_h1 = cfg["robot_type"].startswith("H1")
    return {
        "name": name,
        "robot": cfg["robot_type"],
        "scenario": cfg["scenario_type"],
        "steps": len(files),
        "sec": round(len(files) * DT, 1),
        "dist_m": round(dist, 1),
        "fell": bool(is_h1 and min(z) < FALL_Z),
        "rendered_per_cam": len(os.listdir(rgb)) if os.path.isdir(rgb) else 0,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data", help="MOBILITY_GEN_DATA 디렉터리 (recordings/ · replays/ 가 있는 곳)")
    ap.add_argument("--list", help="기록 이름 목록 파일 (l6 의 dataset_*.txt)")
    ap.add_argument("--json", help="표를 저장할 JSON 경로")
    a = ap.parse_args()

    rows = [summarize(d, os.path.join(a.data, "replays"))
            for d in sorted(glob.glob(os.path.join(a.data, "recordings/*/")))]
    if a.list:
        keep = {l.strip() for l in open(a.list) if l.strip()}
        rows = [r for r in rows if r["name"] in keep]

    print(f"{'기록':28s} {'로봇':18s} {'주행 방식':34s} {'초':>6s} {'m':>6s} {'장':>5s}")
    for r in rows:
        mark = "  넘어짐" if r["fell"] else ""
        print(f"{r['name']:28s} {r['robot']:18s} {r['scenario']:34s} "
              f"{r['sec']:6.1f} {r['dist_m']:6.1f} {r['rendered_per_cam']:5d}{mark}")
    print(f"\n합계: 기록 {len(rows)} 개 · {sum(r['sec'] for r in rows):.0f} 초 · "
          f"{sum(r['dist_m'] for r in rows):.0f} m · 렌더한 장 (카메라 하나) "
          f"{sum(r['rendered_per_cam'] for r in rows)} · 넘어진 기록 {sum(r['fell'] for r in rows)} 개")
    if a.json:
        json.dump(rows, open(a.json, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
