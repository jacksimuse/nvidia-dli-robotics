"""Day 07 풀이 예제 7-1: 누수 없는 데이터셋 만들기 (분할표 → 부분 데이터셋 → 데이터셋 카드).

    ~/nvidia_dli/venv_yolo/bin/python make_dataset.py \
        --source no_distractors=~/nvidia_dli/work/day07/sdg/v2_no_distractors \
        --source warehouse=~/nvidia_dli/work/day07/sdg/v2_warehouse \
        --subset plain=no_distractors --subset all=no_distractors,warehouse \
        --out ~/nvidia_dli/work/day07/ds_v1

왜: 수업 변환 스크립트는 호출할 때마다 자기 목록을 따로 섞어 검증셋을 떼서, 두 데이터셋의 분할이 달라졌다
    → 한 모델의 검증 그림이 다른 모델의 학습 그림이 됨 (실제로 60장 중 11장 누수).
어떻게:
  ① 분할표(manifest.csv)를 먼저, 한 번만: 프레임 ID 의 해시로 train / val / test 결정
     (같은 프레임은 어느 데이터셋에서나 같은 분할 · 나중에 데이터를 더 만들어도 기존 분할은 그대로)
  ② 그림 내용 해시로 '같은 그림이 두 분할에 들어갔나' 검사 → 있으면 중단
  ③ 부분 데이터셋(plain · all)은 분할표에서 train 만 골라 만들고, val · test 는 '모든 소스 공통'
     → 모든 모델을 같은 시험지로 비교
  ④ DATASET_CARD.md: 소스 · 분할별 장수 · 상자 수 · 작은 상자 비율 · 분할표 해시
"""
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("--source", action="append", required=True, help="이름=SDG 폴더 (Camera/rgb · Camera/object_detection)")
ap.add_argument("--subset", action="append", required=True, help="데이터셋이름=소스1,소스2 (학습에 쓸 소스)")
ap.add_argument("--out", required=True)
ap.add_argument("--val", type=float, default=0.10)
ap.add_argument("--test", type=float, default=0.10)
ap.add_argument("--cls", default="palletjack")
ap.add_argument("--min_px", type=int, default=8, help="이보다 작은 상자(픽셀)는 버림")
ap.add_argument("--salt", default="day07-v1", help="분할 해시용 값 — 바꾸면 분할 전체가 바뀜 (보통 고정)")
a = ap.parse_args()

out = Path(a.out).expanduser().resolve()
out.mkdir(parents=True, exist_ok=True)
sources = dict(s.split("=", 1) for s in a.source)
subsets = {k: v.split(",") for k, v in (s.split("=", 1) for s in a.subset)}
for name, srcs in subsets.items():
    unknown = set(srcs) - set(sources)
    if unknown:
        raise SystemExit(f"subset {name}: 모르는 소스 {unknown}")


def split_of(frame_id: str) -> str:
    """프레임 ID 해시 → 0~1 값 → 분할. 섞는 순서 · 데이터 양과 무관하게 항상 같은 결과."""
    u = int(hashlib.sha1(f"{a.salt}/{frame_id}".encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    return "test" if u < a.test else "val" if u < a.test + a.val else "train"


def read_boxes(txt: Path, w: int, h: int):
    boxes, small = [], 0
    for row in (txt.read_text().splitlines() if txt.exists() else []):
        f = row.split()
        if not f or f[0] != a.cls:
            continue
        x1, y1, x2, y2 = map(float, f[4:8])
        if x2 - x1 < a.min_px or y2 - y1 < a.min_px:
            small += 1
            continue
        boxes.append((x1, y1, x2, y2))
    return boxes, small


# ① 분할표
rows = []
for src, path in sources.items():
    cam = Path(path).expanduser() / "Camera"
    for png in sorted((cam / "rgb").glob("*.png"), key=lambda p: int(p.stem) if p.stem.isdigit() else p.stem):
        fid = f"{src}/{png.stem}"
        with Image.open(png) as im:
            w, h = im.size
            content = hashlib.sha1(im.convert("RGB").tobytes()).hexdigest()
        boxes, small = read_boxes(cam / "object_detection" / f"{png.stem}.txt", w, h)
        rows.append(dict(id=fid, source=src, png=str(png.resolve()), w=w, h=h, content_sha1=content,
                         split=split_of(fid), boxes=json.dumps(boxes), n_boxes=len(boxes), n_small_dropped=small))

with open(out / "manifest.csv", "w", newline="") as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0]))
    wr.writeheader()
    wr.writerows(rows)
manifest_sha = hashlib.sha1((out / "manifest.csv").read_bytes()).hexdigest()[:12]

# ② 누수 검사: 같은 그림 내용이 둘 이상의 분할에 있나
by_content = defaultdict(set)
for r in rows:
    by_content[r["content_sha1"]].add(r["split"])
leaks = [c for c, s in by_content.items() if len(s) > 1]
dups = sum(1 for r in rows) - len(by_content)
if leaks:
    raise SystemExit(f"누수: 같은 그림이 여러 분할에 있음 {len(leaks)}건 — 분할표를 확인하세요")


# ③ 부분 데이터셋 (YOLO 형식, 그림은 링크)
def write_item(r, split_dir: Path):
    stem = r["id"].replace("/", "_")
    (split_dir / "images").mkdir(parents=True, exist_ok=True)
    (split_dir / "labels").mkdir(parents=True, exist_ok=True)
    link = split_dir / "images" / f"{stem}.png"
    if not link.exists():
        link.symlink_to(r["png"])
    w, h = r["w"], r["h"]
    lines = [f"0 {(x1 + x2) / 2 / w:.6f} {(y1 + y2) / 2 / h:.6f} {(x2 - x1) / w:.6f} {(y2 - y1) / h:.6f}"
             for x1, y1, x2, y2 in json.loads(r["boxes"])]
    (split_dir / "labels" / f"{stem}.txt").write_text("\n".join(lines) + ("\n" if lines else ""))


common = out / "common"                                     # 모든 모델이 같이 쓰는 val · test
for r in rows:
    if r["split"] in ("val", "test"):
        write_item(r, common / r["split"])
for name, srcs in subsets.items():
    d = out / name
    for r in rows:
        if r["split"] == "train" and r["source"] in srcs:
            write_item(r, d / "train")
    (d / "data.yaml").write_text(
        f"path: {out}\ntrain: {name}/train/images\nval: common/val/images\ntest: common/test/images\n"
        f"names:\n  0: {a.cls}\n# manifest {manifest_sha} · subset {name} = {','.join(srcs)}\n")


# ④ 데이터셋 카드
def stats(rs):
    n = len(rs)
    b = sum(r["n_boxes"] for r in rs)
    return n, b, sum(r["n_boxes"] == 0 for r in rs), sum(r["n_small_dropped"] for r in rs)


cnt = Counter((r["source"], r["split"]) for r in rows)
lines = [f"# 데이터셋 카드 — {out.name}", "",
         f"- 분할표: `manifest.csv` (sha1 `{manifest_sha}`) · 분할 방식: 프레임 ID 해시 (salt `{a.salt}`) · "
         f"val {a.val:.0%} · test {a.test:.0%}",
         f"- 클래스: `{a.cls}` 하나 · {a.min_px}px 미만 상자는 버림",
         f"- 누수 검사: 같은 그림 내용이 여러 분할에 있는 경우 **{len(leaks)}건** (완전히 같은 그림 {dups}장)", "",
         "## 소스별 · 분할별 그림 수", "", "| 소스 | 경로 | train | val | test |", "|---|---|---|---|---|"]
for src, path in sources.items():
    lines.append(f"| {src} | `{path}` | {cnt[(src, 'train')]} | {cnt[(src, 'val')]} | {cnt[(src, 'test')]} |")
lines += ["", "## 분할별 요약", "", "| 분할 | 그림 | 상자 | 상자 없는 그림 | 버린 작은 상자 |", "|---|---|---|---|---|"]
for sp in ("train", "val", "test"):
    n, b, e, s = stats([r for r in rows if r["split"] == sp])
    lines.append(f"| {sp} | {n} | {b} | {e} | {s} |")
lines += ["", "## 학습용 부분 데이터셋", "", "| 이름 | 학습 소스 | train 그림 | train 상자 | 검증 · 시험 |", "|---|---|---|---|---|"]
for name, srcs in subsets.items():
    n, b, _, _ = stats([r for r in rows if r["split"] == "train" and r["source"] in srcs])
    lines.append(f"| {name} | {', '.join(srcs)} | {n} | {b} | 공통 `common/val` · `common/test` |")
lines += ["", "> 모든 부분 데이터셋이 같은 val · test 를 쓰므로 모델끼리 점수를 바로 비교할 수 있다. "
          "test 는 모델 · 설정을 다 고른 뒤 **마지막에 한 번만** 본다."]
(out / "DATASET_CARD.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
