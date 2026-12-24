"""겉모습을 바꾼 영상이 원본의 모양과 정답 상자를 지켰는지 숫자로 본다.

edge : 원본 윤곽선 가운데, 바꾼 영상에도 가까운 곳(±tol px)에 윤곽선이 있는 비율 (%)
       python check_restyle.py edge <원본_rgb.mp4> <바꾼 영상.mp4> [...]
ball : 상자 안과 상자 둘레의 색 차이 (Lab 색 거리, 클수록 배경과 잘 구별됨)
       python check_restyle.py ball <labels 디렉터리> <바꾼 영상.mp4> [...]
"""
import glob
import json
import os
import sys

import cv2
import numpy as np

SRC_W, SRC_H = 1280, 720   # 정답 상자를 만든 렌더링 크기
LAG = 1                    # 이미지 i 의 상자 = 레이블 i-1


def frames(path):
    cap, out = cv2.VideoCapture(path), []
    while True:
        ok, f = cap.read()
        if not ok:
            return out
        out.append(f)


def edges(img, size):
    gray = cv2.cvtColor(cv2.resize(img, size, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    return cv2.Canny(cv2.GaussianBlur(gray, (3, 3), 0), 50, 120) > 0


def near(mask, tol):
    return cv2.dilate(mask.astype(np.uint8), np.ones((2 * tol + 1,) * 2, np.uint8)) > 0


def edge_match(src, video, tol=2, step=5):
    """맞은 비율과, 우연히 겹치는 비율(영상을 좌우로 뒤집어 잰 값)."""
    a, b = frames(src), frames(video)
    size = (b[0].shape[1], b[0].shape[0])
    hit = chance = total = 0
    for i in range(0, min(len(a), len(b)), step):
        s, n = edges(a[i], size), near(edges(b[i], size), tol)
        hit += (s & n).sum()
        chance += (s & n[:, ::-1]).sum()
        total += s.sum()
    return 100 * hit / total, 100 * chance / total


def boxes(labels, i):
    stem = os.path.join(labels, f"bounding_box_2d_tight_{{}}{i - LAG:04d}.")
    npy = stem.format("") + "npy"
    if not os.path.exists(npy):
        return []
    names = json.load(open(stem.format("labels_") + "json"))
    paths = json.load(open(stem.format("prim_paths_") + "json"))
    return [(p.split("/")[-1], *(int(r[k]) for k in ("x_min", "y_min", "x_max", "y_max")))
            for r, p in zip(np.load(npy), paths)
            if names[str(int(r["semanticId"]))].get("class") == "ball"]


def ball_contrast(labels, video):
    out = {}
    for i, f in enumerate(frames(video)):
        h, w = f.shape[:2]
        lab = cv2.cvtColor(f.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
        for name, x0, y0, x1, y1 in boxes(labels, i):
            x0, x1, y0, y1 = x0 * w / SRC_W, x1 * w / SRC_W, y0 * h / SRC_H, y1 * h / SRC_H
            bw, bh = x1 - x0, y1 - y0
            if bh < 0.6 * bw or bw < 0.6 * bh:      # 화면 밖으로 많이 잘린 공은 뺀다
                continue
            yy, xx = np.mgrid[0:h, 0:w]
            r = np.hypot((xx - (x0 + x1) / 2) / bw, (yy - (y0 + y1) / 2) / bh)
            inside, ring = r < 0.35, (r > 0.6) & (r < 0.85)
            d = np.linalg.norm(np.median(lab[inside], 0) - np.median(lab[ring], 0))
            out.setdefault(name, []).append(d)
    return {k: (len(v), round(float(np.median(v)), 1)) for k, v in sorted(out.items())}


if __name__ == "__main__":
    mode, ref, videos = sys.argv[1], sys.argv[2], sys.argv[3:]
    for v in videos:
        name = os.path.basename(v)
        if mode == "edge":
            m, c = edge_match(ref, v)
            print(f"{name:22s} 윤곽선 일치 {m:5.1f} %  (좌우로 뒤집은 비교 {c:4.1f} %)")
        else:
            print(name, ball_contrast(ref, v))
