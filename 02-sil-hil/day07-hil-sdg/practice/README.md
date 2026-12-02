# Day 07 자습 · 산업 예제 — 합성 데이터 모델을 '넘길 수 있는' 상태로

[← Day 07 노트](../README.md) · [자습 방법](../../../PRACTICE.md)

> **상황** 창고 AMR 팀이 팔레트잭 탐지 모델을 합성 데이터로 만들었다. 이 모델을 로봇 SW 팀에 넘기려면 "점수가 믿을 만한가", "로봇 컴퓨터에서 제시간에 도나", "어디서 틀리나"를 문서로 답해야 한다.
> 수업(7-4 · 7-5)은 모델을 **만드는** 데까지. 여기서는 모델을 **검증하고 넘기는** 일을 연습한다.

| | 무엇 | 상태 |
|---|---|---|
| 🔧 **7-1 풀이 예제** | 누수 없는 데이터셋 · 공통 시험지 · 데이터셋 카드 · 모델 카드 | ✅ 구현 · 재학습 · 평가 |
| 🔧 **7-2 풀이 예제** | 배포 형식별(PyTorch · ONNX Runtime · TensorRT) 속도 · 정확도 → 지연 예산 보고서 | ✅ 측정 |
| 📝 7-3 자습 과제 | 오탐 줄이기 — 철망 카고 · 선반을 방해물로 넣은 SDG 로 재학습 | ⏳ |
| 📝 7-4 자습 과제 | 실제 조건 지연 — GPU 를 Isaac Sim 과 나눠 쓸 때 · PC 두 대(HIL) 왕복 | ⏳ |
| 📝 7-5 자습 과제 | FP16 · INT8 엔진 — 별도 가상환경에서 ModelOpt 로 | ⏳ |

```mermaid
flowchart LR
    S["SDG 원본<br/>프레임"] --> M["① 분할표 한 번<br/>manifest.csv<br/>ID 해시 → train/val/test"]
    M --> L{"② 내용 해시<br/>누수 검사"}
    L -->|0건| D["③ 부분 데이터셋<br/>plain · all<br/>공통 val · test"]
    D --> T["재학습"] --> E["④ 같은 시험지 평가<br/>모델 카드"]
    E --> X["⑤ ONNX · TensorRT<br/>속도 · 정확도 회귀<br/>지연 예산 판정"]
```

---

## 🔧 7-1 풀이 예제 · 누수 없는 데이터셋과 모델 카드

### 문제 — Day 07 에서 실제로 겪은 것

수업 변환 스크립트(`kitti_to_yolo.py`)는 **호출할 때마다 자기 목록만 섞어** 검증셋을 뗀다. `yolo_all` 과 `yolo_plain` 을 따로 만들었더니 분할이 달라져서, all 의 검증 그림 60장 중 **11장이 plain 의 학습 그림**이었다. 이러면 "plain 이 몇 점인가"를 믿을 수 없다.

### 해결 원칙 (현업 방식)

| 원칙 | 구현 (`make_dataset.py`) |
|---|---|
| 분할은 **한 번, 먼저** 정하고 모든 데이터셋이 따른다 | 분할표 `manifest.csv` — 프레임 ID 의 SHA-1 해시로 train 80% · val 10% · test 10% |
| 데이터를 더 만들어도 기존 분할은 **안 바뀐다** | 섞는 순서가 아니라 ID 해시로 결정 → 프레임이 추가돼도 이미 있던 프레임의 분할은 그대로 |
| 같은 그림이 두 분할에 들어가면 **멈춘다** | 그림 픽셀의 SHA-1 로 검사 → 누수가 있으면 데이터셋을 만들지 않고 종료 |
| 모든 모델은 **같은 시험지** | plain · all 의 train 만 다르고 val · test 는 `common/` 하나 |
| test 는 **마지막에 한 번** | val 로 모델을 고르고, 모델 카드의 대표 숫자는 test |
| 데이터 · 모델에 **설명서**를 붙인다 | `DATASET_CARD.md` (분할표 해시 · 장수 · 상자 수) · `MODEL_CARD_<이름>.md` (성능 · 쓰는 곳 · 한계 · 다시 만드는 법) |

### 실행

```bash
cd ~/nvidia_dli/work/day07 && P=<저장소>/02-sil-hil/day07-hil-sdg/practice
~/nvidia_dli/venv_yolo/bin/python $P/make_dataset.py \
    --source no_distractors=sdg/v2_no_distractors --source warehouse=sdg/v2_warehouse \
    --subset plain=no_distractors --subset all=no_distractors,warehouse --out ds_v1
for n in plain all; do
  ~/nvidia_dli/venv_yolo/bin/yolo detect train model=yolo11n.pt data=ds_v1/$n/data.yaml epochs=40 imgsz=640 \
      batch=16 seed=0 deterministic=True project=$PWD/runs_v1 name=$n plots=False
done
~/nvidia_dli/venv_yolo/bin/python $P/evaluate.py --ds ds_v1 \
    --model plain=runs_v1/plain/weights/best.pt --model all=runs_v1/all/weights/best.pt \
    --loco sdg_workflow/images/loco_palletjacks --out runs_v1
```

### 결과 (✅ 2026-12-02) — [데이터셋 카드](results/DATASET_CARD.md) · 모델 카드 [all](results/MODEL_CARD_all.md) · [plain](results/MODEL_CARD_plain.md)

| 분할 | 그림 | 팔레트잭 상자 | 누수 |
|---|---|---|---|
| train | 485 (plain 은 이 중 방해물 없는 82장만) | 1444 | — |
| val (공통) | 64 | 170 | **0건** |
| test (공통) | 51 | 151 | **0건** |

| 모델 | val mAP50 | **test mAP50** | test P | test R | LOCO 실제 사진 (conf 0.4) |
|---|---|---|---|---|---|
| plain (82장) | 0.619 | **0.673** | 0.740 | 0.536 | 42장 중 33장 · 67개 |
| all (485장) | 0.948 | **0.944** | 0.917 | 0.901 | 42장 중 39장 · 66개 |

- 누수를 없애도 결론은 같다: **방해물 · 랜덤화를 넣은 all 이 압도적**. 이제는 이 숫자를 믿을 수 있다.
- all 은 val 과 test 가 거의 같음(0.948 · 0.944) → val 로 고른 모델이 val 에 과적합되지 않았다는 신호.
- plain 은 test 재현율 0.54 → 팔레트잭 절반 가까이를 놓친다. 방해물 없는 장면만 본 모델의 한계.

---

## 🔧 7-2 풀이 예제 · 배포 형식별 속도 · 정확도 → 지연 예산

### 예산 정하기

카메라 15 Hz → 프레임 간격 66.7 ms. 그중 **인식에 절반(33.3 ms)** 만 쓰고 나머지는 전송 · 판단 · 제어 몫으로 남긴다.
판정은 **평균이 아니라 p95** — 로봇은 가끔 느린 프레임에서 사고가 난다. 변환 후 정확도 하락은 mAP50 0.01 이하.

```bash
~/nvidia_dli/venv_yolo/bin/python $P/deploy_benchmark.py --weights runs_v1/all/weights/best.pt \
    --data ds_v1/all/data.yaml --images sdg_workflow/images/loco_palletjacks --out runs_v1/deploy
```

### 결과 (✅ RTX 5070 Ti Laptop · GPU 를 혼자 쓸 때) — [BENCHMARK.md](results/BENCHMARK.md)

| 형식 | 크기 | val mAP50 (정사각형 640) | p50 | **p95** | FPS | 예산 33 ms |
|---|---|---|---|---|---|---|
| PyTorch FP32 (GPU) | 5.2 MB | 0.916 | 5.8 ms | **9.0 ms** | 173 | ✅ |
| ONNX Runtime FP32 (GPU) | 10.2 MB | 0.916 | 5.7 ms | **8.8 ms** | 177 | ✅ |
| TensorRT FP32 엔진 (GPU) | 11.1 MB | 0.916 | 4.5 ms | **7.5 ms** | 225 | ✅ |
| ONNX Runtime FP32 (CPU 기준선) | 10.2 MB | 0.916 | 15.5 ms | **19.4 ms** | 65 | ✅ |

- 네 형식 모두 정확도 **같음** (변환 손실 없음). TensorRT 가 가장 빠름 — 이 GPU 에 맞춘 엔진(Day 06 TensorRT).
- 측정 시간은 전처리 · 추론 · 후처리 **전체**라, 추론만 빨라지는 TensorRT 의 이득이 생각보다 작다 → 실제 로봇에서는 전처리(크기 조정 · 정규화)를 GPU 로 옮기는 것이 다음 개선점 (Isaac ROS 의 인코더 노드가 하는 일).
- ⚠️ 이 숫자는 **개발 PC 의 GPU 를 혼자 쓸 때**다. Isaac Sim 과 함께 돌리거나 Jetson 에서는 몇 배 느리다 → 7-4 과제.

### 측정하면서 걸린 함정 3개 (실제로 겪음)

| 함정 | 증상 | 원인 · 해결 |
|---|---|---|
| **가짜 정확도 하락** | ONNX · TensorRT 둘 다 PyTorch 보다 mAP50 0.032 낮게 나옴 | 고정 크기로 내보낸 모델은 정사각형 640 만 받는데, PyTorch 기본 평가는 그림 비율을 살린 입력(`rect`)을 씀. **같은 전처리(`rect=False`)로 재면 0.916 으로 셋이 같음** → 비교 조건을 맞춰야 한다 (7-1 누수와 같은 종류의 함정) |
| **조용한 CPU 실행** | ONNX Runtime 이 GPU 를 쓴다고 했는데 느림 | CUDA 실행 장치가 `libcurand.so.10` 을 못 찾아 경고만 내고 CPU 로 넘어감 → `nvidia-curand` 추가 · `ort.preload_dlls()` · **실제 장치(`get_providers()`)를 결과에 기록** |
| **TensorRT 11 의 FP16** | `half=True` 로 내보내기 실패 `No module named 'modelopt'` | TensorRT 11 은 FP16 빌더 옵션이 없어지고(strongly typed) ModelOpt 로 그래프를 미리 바꿔야 함. ModelOpt 설치는 수업 환경의 onnx · PyYAML 등을 다른 버전으로 바꾸므로 설치하지 않음 → FP32 엔진으로 비교, FP16 은 7-5 |

> 모델 카드의 val mAP50 **0.948** 과 이 표의 **0.916** 은 같은 모델 · 같은 검증셋이고 전처리만 다르다 (비율 유지 vs 정사각형). 배포 형식끼리 비교할 때는 정사각형 기준을 쓴다.

수업 환경에 추가한 패키지 (기존 패키지 버전은 바꾸지 않음 — 설치 전 `pip install --dry-run` 으로 확인): `onnx 1.23.2` · `onnxslim` · `onnxruntime-gpu 1.32.0` · `tensorrt-cu13 11.5.0.63` · `nvidia-curand 10.4.5.25`

---

## 📝 7-3 자습 과제 · 오탐 줄이기 (하드 네거티브 SDG)

**상황** 현장 테스트에서 로봇이 철망 카고 앞에서 "팔레트잭"이라며 멈춘다. 모델 카드의 '알려진 한계'를 실제로 줄여야 한다.

**해야 할 것**
1. LOCO 예측(`runs_v1/loco_all/`)에서 오탐 사례를 모아 종류별로 센다 (철망 카고 · 선반 칸 · 천장 · 기타).
2. 그 물체들을 **레이블 없는 방해물**로 넣은 SDG 를 직접 작성해 새 소스(예: `hardneg`) 300장 생성. 바닥 · 벽 재질 랜덤화도 추가.
3. `make_dataset.py` 에 `--source hardneg=...` 를 더해 `ds_v2` 생성 — **같은 salt** 를 쓰면 기존 프레임의 분할은 그대로다.
4. `all` 과 `all+hardneg` 를 같은 시험지로 비교, 모델 카드 갱신.

**합격 기준**
- [ ] 공통 test mAP50 이 0.944 에서 0.01 넘게 떨어지지 않음 (기존 성능 유지)
- [ ] LOCO 42장에서 오탐 사례 수가 **눈으로 세서 절반 이하** (같은 conf 0.4)
- [ ] 한 번에 하나씩만 바꿔 비교 (방해물 추가 → 재질 랜덤화 → 둘 다) — 각각의 효과를 표로
- [ ] `ds_v1` 의 val · test 프레임이 `ds_v2` 에서도 같은 분할에 있는지 `manifest.csv` 로 확인

<details><summary>힌트</summary>

- 철망 카고 · 선반 에셋: Isaac Sim Content 창의 `Isaac/Environments/Simple_Warehouse/` 근처나 `Isaac/Props/` 에서 찾고, `omni.client.list(경로)` 로 목록을 확인한다 (⚠️ 정확한 경로는 직접 확인 — 이 노트에서는 확인하지 않음).
- 방해물은 `rep.create.from_usd(path, count=N)` 에 `semantics` 를 **주지 않으면** 레이블 없이 들어간다.
- 재질: `rep.create.material_omnipbr(diffuse=rep.distribution.uniform(...), roughness=...)` → `rep.randomizer.materials(mats)` 를 바닥 · 벽 prim 에.
- LOCO 정답이 없으니 오탐 수는 눈으로 세되, **두 사람(또는 두 번)** 세어 차이가 크면 기준을 다시 정한다.
</details>

## 📝 7-4 자습 과제 · 실제 조건의 지연

**상황** 7-2 의 9 ms 는 GPU 를 혼자 쓸 때다. 실제 로봇(또는 HIL)에서는 다른 일과 GPU 를 나눠 쓰고 네트워크도 끼어든다.

**해야 할 것**
1. Isaac Sim 6-4 장면을 Play 한 상태에서 `deploy_benchmark.py` 를 다시 실행 (GPU 공유) — p95 가 얼마나 늘었나.
2. PC 두 대 HIL 구성(7-1 · 7-2)에서 카메라 메시지의 `header.stamp` 와 PC B 에서 결과를 낸 시각으로 **카메라 → 네트워크 → 인식** 지연을 잰다. 두 PC 시계 차이는 어떻게 처리할지 정한다.
3. 결과를 "예산 대비 여유" 표로: 단계별(전송 · 전처리 · 추론 · 후처리 · 판단) 시간과 합계.

**합격 기준**
- [ ] 단계별 p50 · p95 표 · 합계가 15 Hz 예산(66.7 ms) 안에 드는지 판정
- [ ] GPU 공유 전후 비교에서 무엇이 가장 늘었는지 한 문장 결론
- [ ] 두 PC 시계 동기화 방법(chrony/NTP 또는 왕복 시간의 절반)을 적고, 그 오차를 결과에 표시

<details><summary>힌트</summary>

- 한 PC 안에서는 시계가 같으니 `now - header.stamp` 로 바로 잰다. 두 PC 라면 PC A 가 보낸 메시지를 PC B 가 그대로 되돌려 보내는 '에코' 노드로 왕복 시간을 재고 절반을 단방향 근사로.
- Day 06 `safety_speed_node.py` 가 이미 `latency_ms` (촬영 → 도착) 를 `/diagnostics` 로 보낸다 — 출발점으로 쓸 수 있다.
- `docker update --cpus` (7-2 수업) 처럼 GPU 도 제한해 보고 싶다면 `nvidia-smi -pl` (전력 제한, 관리자 권한) — 끝나면 반드시 원래 값으로.
</details>

## 📝 7-5 자습 과제 · FP16 · INT8 엔진

**상황** Jetson 에서는 FP16 · INT8 이 거의 필수다 (메모리 · 전력 · 속도).

**해야 할 것** — **수업 환경(`venv_yolo`)을 건드리지 않도록 새 가상환경**을 만들어 `nvidia-modelopt[onnx]` 를 설치하고, `yolo export format=engine quantize=16` (또는 `quantize=8` + 보정 데이터) 로 엔진을 만든 뒤 `deploy_benchmark.py` 로 FP32 엔진과 비교.

**합격 기준**
- [ ] FP16: mAP50 하락 ≤ 0.01, p95 가 FP32 엔진보다 빠름
- [ ] INT8: 하락 폭을 표로 보고 "쓸 수 있나"를 7-2 예산 기준으로 판정
- [ ] 보정(calibration) 데이터는 **train 에서만** 뽑기 (val · test 를 쓰면 누수)
