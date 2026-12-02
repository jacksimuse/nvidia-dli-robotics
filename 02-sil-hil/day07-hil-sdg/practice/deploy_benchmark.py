"""Day 07 풀이 예제 7-2: 배포 형식별 속도 · 정확도 비교 → 지연 예산 합격/불합격 보고서 (BENCHMARK.md).

    ~/nvidia_dli/venv_yolo/bin/python deploy_benchmark.py --weights runs_v1/all/weights/best.pt \
        --data ds_v1/all/data.yaml --images sdg_workflow/images/loco_palletjacks --out runs_v1/deploy

비교: PyTorch(FP32) → ONNX Runtime(CUDA, FP32) → TensorRT(FP32 엔진)
  ※ TensorRT 11 은 FP16 빌더 옵션이 없어져(strongly typed) FP16 은 NVIDIA ModelOpt 로 ONNX 를 먼저 바꿔야 함.
    ModelOpt 설치는 수업 환경의 onnx · PyYAML 등을 다른 버전으로 바꾸므로 여기서는 FP32 엔진으로 비교 (FP16 은 자습 7-5).
  - 속도: 실제 창고 사진을 한 장씩 (배치 1, 로봇처럼) 전처리 + 추론 + 후처리 전체 시간. 평균이 아니라 p95 로 판정
  - 정확도: 같은 검증셋 mAP — 변환으로 떨어지지 않았나 (배포 회귀 검사).
    ⚠️ 모든 형식을 '같은 전처리'(정사각형 640 레터박스, rect=False)로 잰다. 고정 크기로 내보낸 ONNX/엔진은 정사각형만
    받는데 PyTorch 기본 평가는 그림 비율에 맞춘 입력(rect)을 써서, 그대로 비교하면 0.03 '가짜 하락'이 보인다.
  - CPU 기준선: ONNX Runtime CPU — GPU 없는 로봇 컴퓨터라면 어떤가
예산(기본값): 카메라 15 Hz 를 따라가려면 프레임당 66.7 ms. 인식에는 그중 절반(33 ms)만 쓰고 나머지는
             전송 · 판단 · 제어 몫으로 남긴다 → p95 ≤ 33 ms. 변환 후 mAP50 하락 ≤ 0.01.
"""
import argparse
import json
import statistics
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image
from ultralytics import YOLO

try:   # ONNX Runtime 이 pip 로 깔린 CUDA · cuDNN 라이브러리를 찾게 함 (없으면 조용히 CPU 로 넘어감 — 꼭 확인할 것)
    ort.preload_dlls(cuda=True, cudnn=True, msvc=False)
except Exception as e:  # noqa: BLE001
    print("preload_dlls:", e)

ap = argparse.ArgumentParser()
ap.add_argument("--weights", required=True)
ap.add_argument("--data", required=True, help="정확도 회귀 검사용 data.yaml (val)")
ap.add_argument("--images", required=True, help="속도 측정용 실제 사진 폴더")
ap.add_argument("--out", default="runs_v1/deploy")
ap.add_argument("--imgsz", type=int, default=640)
ap.add_argument("--camera_hz", type=float, default=15.0)
ap.add_argument("--perception_share", type=float, default=0.5, help="프레임 주기 중 인식에 쓰는 비율")
ap.add_argument("--max_map_drop", type=float, default=0.01)
ap.add_argument("--iters", type=int, default=300)
a = ap.parse_args()

out = Path(a.out).expanduser().resolve()
out.mkdir(parents=True, exist_ok=True)
budget_ms = 1000.0 / a.camera_hz * a.perception_share
imgs = [np.array(Image.open(p).convert("RGB"))[:, :, ::-1] for p in sorted(Path(a.images).glob("*.jpg"))]  # BGR

# ---- 내보내기 ----
base = YOLO(a.weights)
onnx_path = base.export(format="onnx", imgsz=a.imgsz, dynamic=False, simplify=True)
engine_path = YOLO(a.weights).export(format="engine", imgsz=a.imgsz, half=False)  # 이 GPU 전용 엔진 (Day 06 TensorRT)
backends = {   # 이름: (파일, 장치)
    "PyTorch FP32 (GPU)": (a.weights, 0),
    "ONNX Runtime FP32 (GPU)": (onnx_path, 0),
    "TensorRT FP32 엔진 (GPU)": (engine_path, 0),
    "ONNX Runtime FP32 (CPU 기준선)": (onnx_path, "cpu"),
}
providers = ort.InferenceSession(str(onnx_path), providers=["CUDAExecutionProvider", "CPUExecutionProvider"]).get_providers()
print("ONNX Runtime 이 실제로 쓰는 장치:", providers)
if "CUDAExecutionProvider" not in providers:
    print("⚠️ ONNX Runtime GPU 를 못 씀 → 'GPU' 행 숫자는 CPU 값입니다")


def bench(model, device):
    for im in imgs[:20]:                                    # 예열 (첫 호출은 메모리 할당 · 엔진 준비로 느림)
        model.predict(im, imgsz=a.imgsz, device=device, verbose=False)
    lat = []
    for i in range(a.iters):
        t0 = time.perf_counter()
        model.predict(imgs[i % len(imgs)], imgsz=a.imgsz, device=device, verbose=False)
        lat.append((time.perf_counter() - t0) * 1000)
    lat.sort()
    return {"p50_ms": round(statistics.median(lat), 2), "p95_ms": round(lat[int(0.95 * len(lat)) - 1], 2),
            "p99_ms": round(lat[int(0.99 * len(lat)) - 1], 2), "max_ms": round(lat[-1], 2),
            "fps_p50": round(1000 / statistics.median(lat), 1)}


rows = {}
for i, (name, (path, device)) in enumerate(backends.items()):
    m = YOLO(path, task="detect")
    r = m.val(data=a.data, imgsz=a.imgsz, batch=1, rect=False, device=device, plots=False, verbose=False,
              project=str(out), name=f"val_{i}", exist_ok=True)
    rows[name] = {"file": str(path), "device": str(device), "size_MB": round(Path(path).stat().st_size / 2**20, 1),
                  "mAP50": round(float(r.box.map50), 4), "mAP50_95": round(float(r.box.map), 4), **bench(m, device)}
    print(name, rows[name], flush=True)

ref = rows["PyTorch FP32 (GPU)"]["mAP50"]
for r in rows.values():
    r["mAP50_drop"] = round(ref - r["mAP50"], 4)
    r["pass_latency"] = r["p95_ms"] <= budget_ms
    r["pass_accuracy"] = r["mAP50_drop"] <= a.max_map_drop

(out / "benchmark.json").write_text(json.dumps({"budget_ms": budget_ms, "ort_providers": providers, "rows": rows}, indent=1, ensure_ascii=False))
ok = lambda b: "✅" if b else "❌"   # noqa: E731
md = [f"# 배포 벤치마크 — `{Path(a.weights).name}`", "",
      f"- 예산: 카메라 {a.camera_hz:g} Hz → 프레임 {1000 / a.camera_hz:.1f} ms 중 인식 {a.perception_share:.0%} = "
      f"**p95 ≤ {budget_ms:.1f} ms** · 변환 후 mAP50 하락 ≤ {a.max_map_drop}",
      f"- 정확도: 모든 형식 같은 전처리(정사각형 {a.imgsz} 레터박스) · 공통 val · ONNX Runtime 실제 장치 {providers}",
      f"- 측정: 실제 창고 사진 {len(imgs)}장을 한 장씩 {a.iters}회 (배치 1) · 전처리 + 추론 + 후처리 전체 · 입력 {a.imgsz}", "",
      "| 형식 | 크기 | val mAP50 | 하락 | p50 | p95 | p99 | 최대 | FPS(p50) | 지연 | 정확도 |",
      "|---|---|---|---|---|---|---|---|---|---|---|"]
for name, r in rows.items():
    md.append(f"| {name} | {r['size_MB']} MB | {r['mAP50']:.3f} | {r['mAP50_drop']:+.3f} | {r['p50_ms']} ms | "
              f"**{r['p95_ms']} ms** | {r['p99_ms']} ms | {r['max_ms']} ms | {r['fps_p50']} | "
              f"{ok(r['pass_latency'])} | {ok(r['pass_accuracy'])} |")
(out / "BENCHMARK.md").write_text("\n".join(md) + "\n")
print("\n".join(md))
