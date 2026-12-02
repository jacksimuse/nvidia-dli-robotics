"""Day 07 풀이 예제 7-1: 같은 시험지로 모델 평가 → 비교표 · 모델 카드(MODEL_CARD_<이름>.md) 생성.

    ~/nvidia_dli/venv_yolo/bin/python evaluate.py --ds ~/nvidia_dli/work/day07/ds_v1 \
        --model plain=runs_v1/plain/weights/best.pt --model all=runs_v1/all/weights/best.pt \
        --loco ~/nvidia_dli/work/day07/sdg_workflow/images/loco_palletjacks --out runs_v1

- val : 모델을 고르는 데 쓰는 공통 검증셋 (몇 번 봐도 됨)
- test: 모든 결정이 끝난 뒤 마지막에 한 번 보는 공통 시험셋 → 모델 카드의 대표 숫자
- LOCO: 실제 창고 사진. 정답 상자가 없어 '찾은 양'만 세고 그림은 눈으로 확인
"""
import argparse
import json
import time
from pathlib import Path

from ultralytics import YOLO

ap = argparse.ArgumentParser()
ap.add_argument("--ds", required=True)
ap.add_argument("--model", action="append", required=True, help="이름=best.pt 경로")
ap.add_argument("--loco", default=None)
ap.add_argument("--conf", type=float, default=0.4)
ap.add_argument("--out", default="runs_v1")
a = ap.parse_args()

ds = Path(a.ds).expanduser().resolve()
out = Path(a.out).expanduser().resolve()
card_ds = (ds / "DATASET_CARD.md").read_text().splitlines()[2] if (ds / "DATASET_CARD.md").exists() else ""
results = {}


def metrics(m, data, split, name):
    r = m.val(data=str(data), split=split, imgsz=640, batch=16, project=str(out), name=f"eval_{name}_{split}",
              exist_ok=True, plots=False, verbose=False)
    return {"P": round(float(r.box.mp), 3), "R": round(float(r.box.mr), 3),
            "mAP50": round(float(r.box.map50), 3), "mAP50_95": round(float(r.box.map), 3),
            "ms_per_img": round(sum(r.speed.values()), 2)}


for spec in a.model:
    name, weights = spec.split("=", 1)
    m = YOLO(weights)
    data = ds / name / "data.yaml"
    res = {"weights": weights, "data": str(data),
           "val": metrics(m, data, "val", name), "test": metrics(m, data, "test", name)}
    if a.loco:
        t0 = time.time()
        preds = m.predict(source=a.loco, conf=a.conf, save=True, project=str(out), name=f"loco_{name}",
                          exist_ok=True, verbose=False)
        n = [len(p.boxes) for p in preds]
        res["loco"] = {"images": len(n), "images_with_det": sum(x > 0 for x in n), "boxes": sum(n),
                       "conf": a.conf, "sec": round(time.time() - t0, 1)}
    results[name] = res

    # ---- 모델 카드 ----
    v, t, lo = res["val"], res["test"], res.get("loco")
    train_n = len(list((ds / name / "train" / "images").glob("*.png")))
    card = f"""# 모델 카드 — palletjack 탐지 `{name}`

| 항목 | 값 |
|---|---|
| 모델 | YOLO11n (Ultralytics) · COCO 사전학습에서 미세조정 · 입력 640 |
| 가중치 | `{weights}` |
| 학습 데이터 | `{data}` — 합성(Isaac Sim Replicator) 그림 {train_n}장 · 실제 사진 0장 |
| 데이터셋 | {card_ds.lstrip('- ')} |
| 클래스 | `palletjack` 하나 |

## 성능 (공통 시험지)

| 셋 | 정밀도 P | 재현율 R | mAP50 | mAP50-95 | 처리 시간 (ms/장, PyTorch) |
|---|---|---|---|---|---|
| val (모델 선택용) | {v['P']} | {v['R']} | {v['mAP50']} | {v['mAP50_95']} | {v['ms_per_img']} |
| **test (최종 1회)** | **{t['P']}** | **{t['R']}** | **{t['mAP50']}** | **{t['mAP50_95']}** | {t['ms_per_img']} |
"""
    if lo:
        card += f"""| 실제 창고 사진 LOCO | — | — | 정답 없음 | — | 42장 중 {lo['images_with_det']}장에서 {lo['boxes']}개 (conf {lo['conf']}) |
"""
    card += """
## 쓰는 곳 · 쓰면 안 되는 곳

- ✅ 연습 · 연구용: 창고 통로 영상에서 팔레트잭 위치를 2D 상자로 찾기 (로봇이 피하거나 다가갈 대상 후보)
- ❌ 안전 기능의 유일한 근거로 쓰지 않는다 (사람 · 장애물 회피는 별도 안전 센서 · 규격이 필요)
- ❌ 실제 사진으로 정량 검증되지 않음 — 실제 정답 상자로 잰 mAP 가 없다

## 알려진 한계

- 실제 사진에서 **철망 카고 · 선반 칸 · 천장 쪽 구조물을 팔레트잭으로 잡는 오탐** (합성 장면에 없던 물체 = 내용 차이)
- 학습 장면은 `Simple_Warehouse` 하나 · 팔레트잭 에셋 3종 → 다른 모양 · 색 · 창고 구조에서는 성능을 모름
- 상자 8px 미만은 학습에서 버림 → 아주 먼 팔레트잭은 못 찾을 수 있음

## 다시 만들기

```bash
python make_dataset.py ...   # DATASET_CARD.md 의 분할표 해시가 같아야 같은 데이터
yolo detect train model=yolo11n.pt data=<data.yaml> epochs=40 imgsz=640 batch=16 seed=0 deterministic=True
python evaluate.py --ds <ds> --model <이름>=<best.pt> --loco <LOCO 폴더>
```
"""
    (out / f"MODEL_CARD_{name}.md").write_text(card)

(out / "eval_summary.json").write_text(json.dumps(results, indent=1, ensure_ascii=False))
print(json.dumps(results, indent=1, ensure_ascii=False))
