"""Day 07 SDG: 두 YOLO 모델을 '같은' 검증셋과 실제 창고 사진(LOCO)으로 공정하게 비교한다.

    source ~/nvidia_dli/venv_yolo/bin/activate
    cd ~/nvidia_dli/work/day07
    python compare_models.py                      # 기본: runs/plain, runs/all · yolo_all 검증셋 · LOCO 42장

학습 때 찍힌 mAP 는 모델마다 '자기' 검증셋 기준이라 비교할 수 없다
(방해물 없는 100장 모델은 쉬운 검증셋에서 0.975 로 더 좋아 보였음).
그래서 같은 검증셋(yolo_all val)으로 다시 재고, 검증 사진이 학습에 쓰였는지(누수)도 함께 센다.
결과: runs/compare_models.json , LOCO 예측 그림은 runs/loco_<모델>_c<conf>/
"""
import argparse
import glob
import json
import os

from ultralytics import YOLO

ap = argparse.ArgumentParser()
ap.add_argument("--models", nargs="+", default=["plain", "all"], help="runs/<이름>/weights/best.pt")
ap.add_argument("--val_data", default="yolo_all/data.yaml", help="모든 모델에 공통으로 쓸 검증셋")
ap.add_argument("--train_dirs", nargs="+", default=["yolo_plain/images/train", "yolo_all/images/train"],
                help="--models 순서대로 각 모델의 학습 그림 폴더 (누수 확인용)")
ap.add_argument("--loco", default="sdg_workflow/images/loco_palletjacks", help="실제 창고 사진 폴더")
ap.add_argument("--conf", type=float, default=0.4)
a = ap.parse_args()

runs = os.path.abspath("runs")   # ultralytics 8.4 는 상대 project 경로를 한 단계 더 깊게 저장 → 절대 경로
val_dir = os.path.join(os.path.dirname(a.val_data), "images", "val")
val_imgs = {os.path.realpath(p) for p in glob.glob(val_dir + "/*")}
result = {}

for name, train_dir in zip(a.models, a.train_dirs):
    model = YOLO(f"runs/{name}/weights/best.pt")
    train_imgs = {os.path.realpath(p) for p in glob.glob(train_dir + "/*")}

    # ① 같은 검증셋으로 mAP
    v = model.val(data=a.val_data, imgsz=640, batch=16, project=runs, name=f"val_same_{name}",
                  exist_ok=True, plots=False, verbose=False)

    # ② 실제 사진: 정답 상자가 없으므로 '찾은 사진 수 · 상자 수' 만 세고 그림은 눈으로 확인
    preds = model.predict(source=a.loco, conf=a.conf, save=True, project=runs,
                          name=f"loco_{name}_c{int(a.conf * 100):02d}", exist_ok=True, verbose=False)
    boxes = [len(r.boxes) for r in preds]

    result[name] = {
        "val_P": round(float(v.box.mp), 3), "val_R": round(float(v.box.mr), 3),
        "val_mAP50": round(float(v.box.map50), 3), "val_mAP50_95": round(float(v.box.map), 3),
        "val_images": len(val_imgs), "val_leak_into_train": len(val_imgs & train_imgs),
        "loco_images": len(boxes), "loco_images_with_det": sum(b > 0 for b in boxes), "loco_boxes": sum(boxes),
    }

print(json.dumps(result, indent=1, ensure_ascii=False))
with open(os.path.join(runs, "compare_models.json"), "w") as f:
    json.dump(result, f, indent=1, ensure_ascii=False)
