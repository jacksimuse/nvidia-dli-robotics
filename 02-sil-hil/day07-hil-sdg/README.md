# Day 07 · HIL 과 합성 데이터(SDG) — 인식 모델을 옮기고, 만들고, 검증하기

[← Day 06](../day06-isaac-ros-segmentation/README.md) · [DLI 2 모듈](../README.md) · [Day 08 →](../day08-kit-app-streaming/README.md) · [전체 로드맵](../../README.md)

> **공식 과정** HIL 과정(S-OV-32) L3~L4 · 합성 데이터 생성 과정(S-OV-30) L1~L5
> **오늘의 질문** 인식 소프트웨어를 로봇 컴퓨터로 옮겨도 버티나? 그 인식 모델을 학습시킬 데이터는 시뮬레이터로 만들 수 있나?

## 한눈에

<div class="grid cards" markdown>

-   **0.95 vs 0.63**

    같은 검증셋 mAP50 — 방해물 포함 600장 모델 vs 100장 모델 ✅

-   **9~12 Hz @ CPU 0.5코어**

    CPU를 줄여도 UNet은 버팀 → 병목은 GPU (강사 PC)

-   **TensorRT p95 7.5 ms**

    예산 33.3 ms 안 · 4개 형식 정확도 하락 0 ✅

-   **[실험실 열기](https://jacksimuse.github.io/nvidia-dli-robotics/02-sil-hil/day07-hil-sdg/lab/index.html)**

    IoU 슬라이더 · 같은 시험지 비교 · 지연 예산 계산기

</div>

![같은 검증셋으로 다시 잰 두 모델](assets/compare_same_val.svg)

> [!WARNING]
> **오늘의 함정** — 학습 로그의 mAP는 모델마다 자기 검증셋으로 잰 점수라 비교할 수 없다. plain 0.975 → 같은 시험지로는 0.634.

> [!NOTE]
> **캡처 자리** — Replicator 장면 1장 · LOCO 예측 그림(plain/all 같은 사진) 1장을 `assets/` 에 넣고 여기에 붙인다.

## 한 장 요약

```mermaid
flowchart LR
    subgraph SDG["오후 · SDG (데이터 → 모델)"]
        R["Replicator<br/>장면 · 랜덤화 · 기록"] --> K["KITTI 레이블<br/>합성 600장"] --> Y["YOLO11n<br/>미세조정"] --> V["검증<br/>합성 mAP · 실제 사진"]
    end
    subgraph HIL["오전 · HIL (모델 → 장치)"]
        A["PC A<br/>Isaac Sim<br/>센서 흉내"] -->|"영상 (유선 LAN)"| B["PC B<br/>로봇 컴퓨터 역할<br/>Isaac ROS UNet"]
        B -->|"마스크 · /diagnostics"| M["rqt · ros2 topic hz"]
    end
    V -.->|"ONNX → TensorRT<br/>(다음 단계)"| B
```

| | HIL (오전) | SDG (오후) |
|---|---|---|
| 확인하는 것 | 인식이 **로봇 컴퓨터 위에서** 버티나 (Hz · GPU · 메모리 · 네트워크) | 인식 모델을 **실제 데이터 없이** 학습시킬 수 있나 |
| 핵심 도구 | 두 PC · 같은 `ROS_DOMAIN_ID` · `/diagnostics` · `docker update --cpus` | Replicator · 도메인 랜덤화 · KITTI → YOLO · mAP |
| 핵심 결과 (강사 PC) | CPU 0.5코어로 줄여도 9~12 Hz 유지 → **병목은 GPU** | 방해물 · 랜덤화를 넣은 600장 모델이 100장 모델보다 합성 · 실제 사진 모두 우수 |

---

## 7-1 · HIL 환경 — Jetson 대신 PC 두 대

```mermaid
flowchart LR
    A["PC A · 시뮬레이터<br/>Isaac Sim 5.1<br/>192.168.50.x"] <-->|"유선 LAN · 같은 공유기<br/>같은 ROS_DOMAIN_ID"| B["PC B · 로봇 컴퓨터<br/>Isaac ROS 4.0 컨테이너<br/>(--network host)"]
    A -.->|"ssh"| B
```

| | 공식 과정 (S-OV-32) | 이 과정 |
|---|---|---|
| 로봇 컴퓨터 | Jetson Orin Nano (JetPack 6.1) | 두 번째 실습 PC 의 Isaac ROS 4.0 컨테이너 |
| 자원 보기 | jtop (jetson-stats) · Isaac ROS Jetson Stats | `gpu_diag_node.py` (pynvml) → `/diagnostics` |
| ROS | Humble · Isaac ROS 3.2 | Jazzy · Isaac ROS 4.0 |

- **유선 필수**: 영상처럼 큰 데이터 · 실시간성 · 신호 안정성.
- 고정 IP(`192.168.50.x / 255.255.255.0`) → `ping -c 4 <상대 IP>` 0% 손실 확인 → PC B 에 `openssh-server` → 두 PC `ROS_DOMAIN_ID` 통일.
- 한계: PC B 의 GPU 가 Jetson 보다 훨씬 강해서 "저사양에서 버티나"는 그대로 재현되지 않음 → 7-2 에서 자원 제한으로 일부 흉내.

## 7-2 · HIL 실습 — PC B 에서 인식 · 자원 확인

| 순서 | 어디서 | 무엇을 |
|:---:|---|---|
| ① | PC A | Isaac Sim → Sample Scene → Play (6-3 과 같음) |
| ② | PC B | `isaac-ros activate` → 카메라 토픽 확인 → UNet 실행 (6-4 와 같은 명령) |
| ③ | PC B | `python3 gpu_diag_node.py` → `/diagnostics` |
| ④ | PC A 또는 B | `rqt_runtime_monitor` (자원) · `rqt_image_view` (마스크) |
| ⑤ | PC B | `ros2 topic hz` 로 처리 속도 → CPU 를 줄여 다시 |

**진단 노드가 보내는 것** — 표준 메시지 `diagnostic_msgs/DiagnosticArray` (이름 · level · 메시지 · 키-값). GPU 사용률 · 메모리 · 온도 · 전력, CPU 사용률 · 쓸 수 있는 코어 수. GPU 90% 이상 또는 85 °C 이상이면 WARN.

**CPU 를 줄여 보면 (강사 PC)** — `docker update --cpus 0.5 isaac_ros_dev_container`

| 컨테이너 CPU | UNet 출력 | 진단 노드 CPU 사용률 |
|---|---|---|
| 제한 없음 (16코어) | 10.5 ~ 13.3 Hz | 3% |
| 2코어 | 10.8 Hz | 26% |
| 1코어 | 10.6 Hz | 52% |
| 0.5코어 | 9.2 ~ 11.8 Hz | 89 ~ 101% |
| 0.25코어 | **약 2 Hz** | 100% |

![CPU 제한에 따른 UNet 출력 Hz](assets/hil_cpu_limit_hz.svg)

<details><summary>💡 왜 CPU 를 줄여도 버티나?</summary>

Isaac ROS 는 영상을 GPU 메모리에 둔 채(NITROS) GPU 에서 계산(TensorRT)하므로 CPU 를 거의 쓰지 않는다. 진짜 병목은 GPU — 한 PC 에서는 Isaac Sim 과 나눠 써서 98%. 그래서 HIL 은 인식을 **다른 장치의 GPU 로 옮겨 "그 장치에서 몇 Hz 가 나오나"** 를 잰다.
</details>

> [!WARNING]
> **함정**
> - `rqt_robot_monitor` 는 `/diagnostics_agg`(집계기 출력)를 읽어 이 노드만으로는 비어 있음 → `rqt_runtime_monitor` 사용.
> - `docker update --cpus 0` 은 제한을 풀지 못함 → `--cpus 16` 처럼 숫자로 되돌림.
> - `ros2 topic hz` 도 컨테이너 안에서 돌면 같은 CPU 제한을 받음 (재는 도구도 느려짐). ±2 Hz 정도 흔들림.

---

## 7-3 · 합성 데이터(SDG) 와 도메인 랜덤화

```mermaid
flowchart LR
    P["인식 모델<br/>미세조정에도<br/>레이블 수천 장 필요"] -->|"실제로 모으면<br/>비싸고 느리고 드문 장면 부족"| S["SDG<br/>시뮬레이터가 물체 위치를 알아<br/>레이블 자동 · 정확"]
    S --> D["도메인 랜덤화<br/>물체 · 조명 · 배경 · 질감"]
    D --> G["남는 것: 도메인 갭<br/>외관 차이 · 내용 차이"]
```

| 용어 | 뜻 |
|---|---|
| 미세조정 (Fine-tuning) | 이미 많은 그림으로 학습된 모델을 내 과제에 맞게 조금 더 학습 — 데이터 · 시간이 훨씬 적게 듦 |
| SDG (Synthetic Data Generation) | 시뮬레이터로 장면을 렌더링해 그림과 정답(2D/3D 상자 · 마스크 · 깊이)을 함께 만듦 |
| 도메인 랜덤화 (Domain Randomization) | 조건을 계속 바꿔 특정 배경 · 색에 과적합하지 않고 본질적인 특징만 배우게 함 (Day 12 Sim-to-Real 은 물리 값을, 여기서는 보이는 것을 바꿈) |
| 도메인 갭 (Domain Gap) | 합성으로 배운 모델이 실제 사진에서 떨어지는 차이. **외관 차이**(렌더링) · **내용 차이**(장면에 없던 물체) |
| Replicator (`omni.replicator.core`) | Isaac Sim 의 합성 데이터 플러그인: 랜덤화 → 렌더링 → KITTI · COCO 로 저장 |

## 7-4 · Replicator 로 팔레트잭 데이터셋

```python
# ① 장면과 물체 — 창고 + SimReady 팔레트잭 3종 × 2대 + 방해물 10종 × 2개 (레이블 없음)
jacks = rep.create.group([rep.create.from_usd(p, semantics=[("class", "palletjack")], count=2) for p in PALLETJACKS])
# ② 프레임마다 랜덤화 — 카메라 위치 · 팔레트잭 자리/방향/색 · 방해물 · 조명 색/세기/켜짐
with rep.trigger.on_frame(num_frames=N):
    with jacks:
        rep.modify.pose(position=rep.distribution.uniform((-6, -6, 0), (6, 12, 0)),
                        rotation=rep.distribution.uniform((0, 0, 0), (0, 0, 360)), scale=0.01)  # cm 에셋
# ③ 기록 — KittiWriter + render product 960 × 544
writer = rep.WriterRegistry.get("KittiWriter"); writer.attach(rep.create.render_product(cam, (960, 544)))
```

- `semantics=[("class", "palletjack")]` = USD 시맨틱 라벨 → 레이블 상자가 이 이름으로 나옴.
- **방해물(distractor)** 은 레이블이 없어서 "팔레트잭이 아닌 것"을 가르침.
- 팔레트잭 에셋이 **cm 단위**라 `scale=0.01` (USD `metersPerUnit` 문제 — [시험 대비](../../glossary/dli-exam.md) Data Exchange).
- 조명 범위는 결과를 보며 맞춤: 대부분 켜고 20000~200000 → 그림이 하얗게 날아감 → 3000~25000 · 3개 중 2개 켜기.
- KITTI 한 줄 `palletjack 0.00 0 0.00 776 325 959 396 ...` = 클래스 · 잘림 · 가림 · 각도 · **x1 y1 x2 y2** · (3D 값).

## 7-5 · YOLO 미세조정 · 실제 사진으로 검증

| | 공식 과정 | 이 과정 |
|---|---|---|
| 모델 · 도구 | DetectNet_v2 (ResNet18) · NVIDIA TAO Toolkit | YOLO11n · Ultralytics (PyTorch) |
| 데이터 | KITTI → TFRecords, 5000장 (A6000 약 1시간) | KITTI → YOLO txt, 600장 (40 epoch) |
| 실제 사진 | LOCO 팔레트잭 사진 | 같음 (42장) |

- YOLO 레이블 = `클래스 x중심 y중심 너비 높이` (그림 크기로 나눈 0~1).
- `yolo11n.pt` = COCO 80종으로 미리 학습된 가장 작은 YOLO → 팔레트잭 한 종으로 미세조정.
- **mAP50** = 예측 상자와 정답이 50% 이상 겹치면 맞은 것으로 칠 때의 평균 정밀도. mAP50-95 는 50~95% 기준 평균 (더 엄격).


> [!WARNING]
> **함정** — `project=` 는 **절대 경로**로 (ultralytics 8.4 는 상대 경로를 한 단계 더 깊이 저장). YOLO 전용 가상환경 `venv_yolo` 를 따로 (Isaac Sim 의 PyTorch 와 섞지 않음).

---

## 내 실습 — 두 모델을 "같은 검증셋"으로 다시 비교 (✅ 2026-12-02)

| 모델 | 학습 데이터 | 학습 시간 (40 epoch) |
|---|---|---|
| **plain** | 방해물 없는 창고 100장 (train 90 · val 10, 상자 290개) | 22.3 s |
| **all** | 방해물 있는 500장 + 없는 100장 (train 540 · val 60, 상자 1765개) | 84.9 s |

### ① 함정: 학습 로그의 mAP 는 비교할 수 없다

| 모델 | 검증셋 | mAP50 | mAP50-95 |
|---|---|---|---|
| plain | **자기** 검증셋 (방해물 없는 10장) | **0.975** | 0.802 |
| all | 자기 검증셋 (60장) | 0.953 | 0.818 |

→ plain 이 더 좋아 보이지만, 쉬운 장면만 있는 자기 검증셋으로 잰 숫자일 뿐.

### ② 같은 검증셋(`yolo_all` val 60장 · 팔레트잭 162개)으로 다시 재면

| 모델 | 정밀도 P | 재현율 R | mAP50 | mAP50-95 |
|---|---|---|---|---|
| plain | 0.697 | 0.537 | 0.634 | 0.451 |
| **all** | **0.924** | **0.896** | **0.953** | **0.819** |
| (강의 수치) | plain 0.75 · all 0.92 | 0.54 · 0.86 | 0.66 · 0.93 | 0.48 · 0.83 |

- 강의 수치와 거의 같음. plain 은 방해물을 본 적이 없어 **절반 가까이 놓치고(R 0.54) 헷갈림(P 0.70)**. (그래프는 맨 위 [한눈에](#한눈에))

> [!CAUTION]
> **누수 확인** — 검증 60장 중 **11장이 plain 의 학습 그림**이었음 (`yolo_all` 과 `yolo_plain` 을 따로 나누면서 방해물 없는 그림이 겹침). plain 에게 유리한 조건인데도 크게 짐 → 결론은 더 확실. 다음에는 검증셋을 먼저 떼고 학습셋을 만들 것 → 자습 [7-1](practice/README.md)에서 해결.

### ③ 실제 창고 사진 (LOCO 42장, conf 0.4)

| 모델 | 무언가를 찾은 사진 | 찾은 상자 | 눈으로 본 결과 (앞 12장) |
|---|---|---|---|
| plain | 27장 | 43개 | 진짜 팔레트잭을 여럿 놓침 · 노란 표지판 · 선반 모서리 · 천장을 잡음 |
| **all** | 34장 | 65개 | 실제 팔레트잭 대부분을 0.6~0.9 로 찾음 · **철망 카고 · 선반 칸 · 천장 쪽 오탐**이 남음 |
| (강의 수치) | 19장 · 33개 | 42장 · 111개 | 랩 씌운 짐 · 선반 오탐 |

- LOCO 는 이 저장소에 정답 상자가 없어서 mAP 를 낼 수 없음 → 숫자는 "찾은 양"일 뿐, **상자가 많다 = 좋다가 아님**. 그림으로 확인해야 함.
- 내 결과는 강의보다 상자가 적음 (학습의 무작위성 · ultralytics 버전 차이로 추정 ⚠️).
- 남은 오탐 = **내용 차이**: 합성 창고에 철망 카고 · 선반 짐이 없었기 때문.

재현: [`code/compare_models.py`](code/compare_models.py) → `runs/compare_models.json`, LOCO 예측 그림 `runs/loco_<모델>_c40/`

---

## 어디에 쓰고 어떻게 응용하나

**HIL 이 필요한 상황** — 개발 PC 에서 되던 모델을 Jetson 같은 작은 컴퓨터에 올리기 전 · 센서 데이터를 네트워크로 보내는 구조(엣지 ↔ 서버) · 로봇 하드웨어가 아직 없을 때 실제 장치 위에서 먼저 검증.

**SDG 가 필요한 상황** — 레이블이 비싸거나(6D 자세 · 마스크) · 드물거나 위험한 장면 · 실물이 아직 없는 물체(CAD 만 있음) · 실제 데이터가 조금 있을 때 양과 다양성 보충.

| 응용 아이디어 | 연결 | 상태 |
|---|---|---|
| UNet + `mask_counter` 를 PC B 에서 돌려 **카메라 → 네트워크 → 인식 → `/cmd_vel` → 로봇** 왕복 지연 측정 | [Day 06](../day06-isaac-ros-segmentation/README.md) | ⏳ |
| `mask_counter` 의 Hz · 지연도 `/diagnostics` 로 → 인식 Hz 가 떨어지거나 GPU 가 뜨거우면 감속하는 안전 동작 | Day 06 워치독의 다음 단계 | ⏳ |
| GPU 쪽 저사양 흉내: `nvidia-smi -pl` 전력 제한 · CUDA MPS `CUDA_MPS_ACTIVE_THREAD_PERCENTAGE` (⚠️ 이 PC 에서 미확인, 끝나면 되돌리기) | 7-2 확장 | ⏳ |
| SDG → 학습 → `yolo export format=onnx` → TensorRT → Isaac ROS 로 PC B 에서 Hz 측정 (YOLO11 이 Isaac ROS YOLOv8 디코더와 맞는지 확인 필요) | Day 06 + Day 07 전체 파이프라인 | ⏳ |
| LOCO 오탐 줄이기: 철망 카고 · 선반 짐 · 랩 씌운 팔레트를 방해물로 추가 · 바닥/벽 재질 랜덤화 (`rep.randomizer.materials`) · 실제 사진 몇 장 섞기 — **하나씩 바꿔 비교** | 7-5 해 볼 것 | ⏳ |
| Day 04 장면에서 **머그컵 탐지** 데이터셋을 만들어 하드코딩 위치 대신 카메라로 찾아 집기 | [Day 04](../../01-robotics-foundations/day04-integration-mission/README.md) | ⏳ |

## 해 볼 것 (강의)

- 공식 스크립트처럼 바닥 · 벽 재질 랜덤화를 넣어 보기 (`rep.create.material_omnipbr` + `rep.randomizer.materials`).
- `--distractors none` 100장만으로 학습하면 실제 사진에서 어떻게 될까? → 위 ② ③ 에서 확인.

## 실습 코드

| 파일 | 하는 일 |
|---|---|
| [`compare_models.py`](code/compare_models.py) | 두 YOLO 모델을 같은 검증셋 · LOCO 사진으로 비교, 검증 누수 확인 (내가 작성) |

강의 배포 파일 `gpu_diag_node.py` · `sdg_palletjack.py` · `kitti_to_yolo.py` 는 PinkLAB 저작물이라 올리지 않음 (로컬 `~/nvidia_dli/work/day07/labs/`).

## 자습 — 산업 예제

[`practice/`](practice/README.md) — 🔧 7-1 누수 없는 데이터셋 · 모델 카드 (공통 시험지 test mAP50: all 0.944 · plain 0.673) · 🔧 7-2 배포 형식별 지연 예산 (TensorRT p95 7.5 ms, 4형식 정확도 동일) · 📝 7-3 오탐 줄이기 SDG · 📝 7-4 실제 조건 지연 · 📝 7-5 FP16 · INT8

![배포 형식별 p95 지연](assets/deploy_latency_p95.svg)

## 다음 (Day 08)

[Kit App Streaming](../day08-kit-app-streaming/README.md) — Omniverse Kit 앱을 브라우저로 스트리밍하는 디지털 트윈 앱 만들기 · 배포, DLI 2 통합 리뷰 (🎯 통합 미션).
