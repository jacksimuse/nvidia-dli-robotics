# Day 11 · Isaac for Manipulation — Grasp Editor · RT-DETR · cuMotion

[← Day 10](../day10-nav2-sil-testing/README.md) · [DLI 3 모듈](../README.md) · [Day 12 →](../../04-robot-learning/day12-isaac-lab-rl/README.md) · [전체 로드맵](../../README.md)

> 공식 과정: 15-1 Isaac for Manipulation 구조 · 15-2 Grasp Editor 잡기 자세(M1) · 15-3 RT-DETR 물체 검출(CPU vs GPU) · 15-4 정답 자세 + cuMotion Pick and Place(M2) · 15-5 내 PC 측정값 · 미션
> **오늘의 질문** — 카메라 검출(RT-DETR)부터 잡기 자세(Grasp Editor), GPU 충돌 회피 경로 계획(cuMotion)까지, 로봇팔 Pick and Place 파이프라인을 단일 GPU(12 GB)에서 어떻게 나누어 검증하고 가속할 수 있을까?

## 한눈에

<div class="grid cards" markdown>

-   **CPU 102.8 ms vs GPU 9.07 ms ✅**

    SyntheticaDETR(640×640) 1장 추론 약 11배 가속 — GPU 110 장/초로 30 fps(33.3 ms) 예산 여유 충족

-   **Mac & Cheese 0.415 m · 수프 캔 0.722 m ✅**

    UR10e + cuMotion Pick and Place 두 물체 모두 `SUCCEEDED` — KLT 바구니 내부 안착 확인

-   **최대 VRAM 11.12 GiB / 11.94 GiB ✅**

    Pick and Place 단독 실행 시 여유 VRAM 약 0.82 GiB → 검출(15-3) 분리 · 6D 자세는 정답 TF 대체 필수

</div>

![SyntheticaDETR CPU vs GPU 추론 시간 비교](assets/rtdetr_cpu_vs_gpu.svg)

> [!WARNING]
> **오늘의 함정** — Grasp Editor에서 `Passed Grasp Testing`이 떠도 실제 Pick and Place에 바로 쓸 수 있다는 뜻은 아니다. 기준 프레임이 반드시 `robotiq_base_link`여야 하고(그리퍼 루트 프레임을 고르면 거리 오차 발생), 손가락 값이 `0.78` 이상이거나 물체가 손가락 사이에 없으면 `check_grasps.py`에서 실패 판정이 난다. 또한 Export 경로에 `~`를 쓰면 저장에 실패하므로 절대 경로(`/home/...`)를 써야 한다.

## 한 장 요약

```mermaid
flowchart LR
    subgraph P1["15-3 · 검출 (단독 실행)"]
        CAM["UR10e 장면 카메라<br/>image_raw → image_rect_color"] --> DET["RT-DETR (SyntheticaDETR)<br/>TensorRT GPU 추론 (9.07 ms)"]
        DET --> BOX["2D 상자 · class_id 22 · score 0.953"]
    end
    subgraph P2["15-2 · 잡기 자세 (M1 · 오프라인)"]
        GE["Isaac Sim Grasp Editor<br/>Robotiq 2F-140 + 대상 물체"] --> YAML["isaac_grasp YAML<br/>(robotiq_base_link 기준 후보 3개+)"]
    end
    subgraph P3["15-4 · Pick and Place (M2 · 정답 TF + GPU 경로)"]
        TF["물체 6D 자세<br/>(공식: FoundationPose / 실습: Isaac Sim TF)"] --> CALC["그리퍼 목표 자세 계산<br/>T_base_gripper = T_base_obj × T_obj_gripper"]
        YAML --> CALC
        CALC --> CM["cuMotion (GPU 경로 계획)<br/>+ MoveIt 2 실행"]
        CM --> UR["UR10e + 2F-140<br/>집기 → KLT 바구니 놓기"]
    end
    BOX -.->|"12 GB VRAM 예산상<br/>검출과 분리 실행"| TF
```

## 핵심 개념과 원리

### 1. 왜 GPU 가속과 분리 실행이 필요한가

- **실시간 지연 예산**: 30 fps 카메라의 프레임 간격은 $1000 / 30 \approx 33.3\ \text{ms}$ 다. CPU(`onnxruntime`, 32스레드)로 SyntheticaDETR(Real-Time Detection Transformer 기반 합성 데이터 모델) 한 장을 처리하면 `102.8 ms`(약 9.7 장/초)가 걸려 30 fps를 따라갈 수 없지만, TensorRT GPU 엔진(`.plan`)은 `9.07 ms`(약 110 장/초, 약 11배 가속)로 예산의 27%만 사용한다.
- **12 GB GPU 메모리(VRAM) 예산**: Isaac Sim + cuMotion + MoveIt 2만 동시에 올려도 최대 `11.12 GiB / 11.94 GiB`를 점유해 여유 VRAM이 약 `0.82 GiB`만 남는다. 따라서 ① RT-DETR 검출(15-3)은 단독으로 실행해 속도와 VRAM(`8.34 GiB`)을 측정하고, ② Pick and Place(15-4)에서는 FoundationPose 대신 Isaac Sim이 내보내는 정답 TF(Transform)를 받아 cuMotion 경로 계획과 실행을 검증한다.
- **전용 컨테이너 분리**: 공용 Isaac ROS 이미지에 Manipulation 패키지를 바로 설치하면 MoveIt 버전이 충돌하므로, 기존 이미지 위에 ROS Jazzy 2025-11-19 스냅샷과 Isaac Manipulator 4.0 레이어를 쌓은 별도 Docker 이미지(`isaac_ros_day15:latest`)를 사용한다.

### 2. 잡기 자세 좌표 변환 (`isaac_grasp` YAML)

Grasp Editor가 저장하는 위치(`position`)와 방향(`orientation`, 쿼터니언)은 월드 좌표가 아니라 **물체 원점에서 본 그리퍼 바닥(`robotiq_base_link`)의 상대 자세**다. 실행 시점에 물체가 탁자 어디에 놓여 있든, 로봇 베이스 기준 목표 자세는 동차 변환 곱으로 계산된다.

$$T_{\text{base}}^{\text{gripper}} = T_{\text{base}}^{\text{object}} \cdot T_{\text{object}}^{\text{gripper}}$$

- $T_{\text{base}}^{\text{object}}$: 로봇 베이스에서 본 물체의 6D 자세 (공식은 FoundationPose, 실습은 Isaac Sim 정답 TF)
- $T_{\text{object}}^{\text{gripper}}$: Grasp Editor로 만든 YAML의 후보 자세 중 하나 (`robotiq_base_link` 기준 약 `0.20 m` 거리)
- **후보를 3개 이상 만드는 이유**: 물체 위치나 주변 장애물 때문에 첫 번째 잡기 자세에 로봇팔이 닿지 않거나 충돌할 수 있다. 그리퍼 높이(Translate Z) 등을 바꿔 후보를 여러 개 두면 cuMotion이 도달 가능한 자세를 골라 계획할 수 있다.

### 3. RT-DETR 토픽 연결과 작은 물체 미검출

- **토픽 릴레이**: 공식 RT-DETR launch 파일은 `/front_stereo_camera/left/image_rect_color` 입력을 기대하지만 UR10e 장면 카메라는 `/front_stereo_camera/left/image_raw`로 내보낸다. `topic_tools relay` 노드로 이름만 이어 주면 공식 launch를 수정하지 않고 그대로 쓸 수 있다.
- **수프 캔이 잘 안 잡히는 이유**: 화면상 크기가 매우 작고(약 18×32 px), 합성 데이터 학습 분포와 장면·거리 차이(Day 07 도메인 갭) 때문에 신뢰도 점수가 TensorRT 임계값(0.5) 아래로 떨어지기 쉽다. 실제 테스트에서도 Mac & Cheese 상자(`class_id: 22`, `score: 0.9534`)만 검출되고 뒤쪽 수프 캔은 검출되지 않았다.

## 수업 흐름 · 실습 체크리스트

| 단원 | 목표 | 핵심 확인 결과 | 상태 |
|---|---|---|:---:|
| **15-1 구조 · 준비** | Isaac for Manipulation 4단계 파이프라인 및 12 GB VRAM 예산 이해 | ① RT-DETR · ② 정답 TF · ③ Grasp YAML · ④ cuMotion 역할 구분 | ✅ |
| **15-2 Grasp Editor (M1)** | Robotiq 2F-140 + Mac & Cheese 잡기 후보 생성 · `check_grasps.py` 검증 | `grasp_0` 생성 후 `check_grasps.py`에서 `gripper_frame` 미지정·거리 `0.335 m` 확인(재작성 필요) | 🔄 |
| **15-3 RT-DETR 검출** | 전용 컨테이너 마운트 → UR10e 카메라 검출 · `rtdetr_cpu_vs_gpu.py` 비교 | `11.73 Hz`, `class_id 22`, `score 0.9534`, VRAM `8.34 GiB`, CPU `102.8 ms` vs GPU `9.07 ms` | ✅ |
| **15-4 Pick and Place (M2)** | 장면 → 팔 드라이버 → cuMotion → `grasp_pose.py` → 오케스트레이터 적층 실행 | 2~6단계 전체 통과 · Mac & Cheese `0.415 m` · 수프 캔 `0.722 m` KLT 안착 | ✅ |
| **15-5 정리 · 미션** | 내 PC 측정표·질문 4개 완성 + 직접 만든 수프 캔 grasp로 옮기기 | 측정표·4개 질문 완료 ✅ · 직접 제작 수프 캔 grasp 미션 남음 ⏳ | 🔄 |

## 실습별 실행 결과 (✅ 확인됨)

### 15-2 Grasp 파일 검증 (`check_grasps.py`)

오전에 만든 `work/day11/grasps_mac_and_cheese.yaml`을 `check_grasps.py`로 검증한 결과, 기준 프레임과 거리 조건을 만족하지 못해 15-4 테스트에는 검증을 통과한 예제 파일(`grasps_mac_and_cheese_example.yaml`)을 사용했다.

| 파일 | `gripper_frame` | 후보 수 | 거리 [m] | `finger_joint` | `check_grasps.py` 판정 |
|---|---|---:|---|---:|:---:|
| `work/day11/grasps_mac_and_cheese.yaml` | `/Robotiq_2F_140_physics_edit` | 1 | `0.335` | `0.672` | ❌ (`robotiq_base_link` 아님 · 물체가 손가락 사이에 없음) |
| `labs/grasps_mac_and_cheese_example.yaml` | `.../robotiq_base_link` | 3 | `0.199 ~ 0.233` | `0.599 ~ 0.621` | ✅ 통과 (15-4 테스트에 사용) |

### 15-3 RT-DETR 실시간 검출 및 CPU vs GPU 비교

- **검출 결과**: UR10e 장면(`sim_pick_and_place.py --object mac_n_cheese`) + `rtdetr_ur10e.launch.py` 동시 실행
  - `/detections_output` 발행 주기: **11.73 Hz** (window 123)
  - 검출 객체: **`class_id: '22'`**, **`score: 0.9534`** (Mac & Cheese 상자), 수프 캔 미검출
  - GPU 상태 (5회 측정): 사용률 **79 ~ 88 %** (평균 84.2 %), VRAM **8,540 MiB / 12,227 MiB (8.34 GiB)**, 소비 전력 **82.6 ~ 84.8 W**
- **CPU vs GPU 벤치마크** (`rtdetr_cpu_vs_gpu.py`, Isaac Sim·RT-DETR 종료 후 GPU 유휴 상태):
  - `[CPU] onnxruntime (32 스레드)`: **102.8 ms / 장 → 9.7 장/초**
  - `[GPU] TensorRT 엔진 (sdetr_grasp.plan)`: **9.07 ms / 장 → 110 장/초** (**GPU가 CPU보다 약 11배 빠름**)

![15-3 RT-DETR 검출 화면 — Mac & Cheese 상자 class 22 검출](assets/15-3_rtdetr_detection.png)

### 15-4 Pick and Place 단계별 검증 (2단계 → 6단계)

- **2단계 (장면·ROS 2 브리지)**: `/isaac_joint_states` **26.82 Hz**, `tf2_echo base_link mac_n_cheese_centered` Translation **`[-0.645, -0.233, -0.027]`**
- **3단계 (`arm_driver` + `arm_check.py`)**: `shoulder_pan` `+0.30 rad` ↔ `0.00 rad` 성공, 그리퍼 `0.5` ↔ `0.0` 성공
- **4단계 (`cumotion_planner` + `move_to_pose.py`)**:
  - 홈 자세 `(-0.250, +0.200, +0.400)`: 계획 성공 (**3.16 s**, 경로점 32개, 실행 2.6 s) → 실행 완료
  - KLT 상자 위 `(-0.250, -0.350, +0.500)`: 계획 성공 (**2.87 s**, 경로점 32개, 실행 1.6 s) → 실행 완료
  - 도달 불가 `(+1.500, +0.000, +0.500)` (`--plan-only`): 계획 실패 (**2.11 s**, `error_code=-31`) 정상 확인
- **5단계 (`grasp_pose.py --plan`)**: `grasp_frame_0~2` 계산 후 cuMotion 계획 성공 (**0.35 s**)
- **6단계 (`pick_and_place.launch.py` + `/pick_and_place` 액션)**: Mac & Cheese와 수프 캔(7.2절 추가 테스트) 모두 `SUCCEEDED`로 KLT 바구니 안착

| 대상 물체 | 시작 좌표 → 최종 좌표 (`world`) | 이동 거리 | 잡기 계획 (`pick`) | 놓기 계획 (`place`) | 최대 VRAM | GPU 사용률 (평균 / 피크) |
|---|---|---:|---:|---:|---:|---|
| **Mac & Cheese** (`gripper=0.6`) | `(-0.455, +0.076, +0.088)` → `(-0.531, -0.332, +0.092)` | **0.415 m** | **1.63 s** | **10.90 s** | **11.12 GiB** (11,382 MiB) | 83.6 % / **97 %** |
| **수프 캔** (`gripper=0.5`, 공식 grasp) | `(+0.085, -0.005, +0.052)` → `(-0.551, -0.345, +0.039)` | **0.722 m** | **1.53 s** | **18.14 s** | **10.72 GiB** (10,979 MiB) | 84.0 % / **96 %** |

![cuMotion 경로 계획 시간 비교](assets/cumotion_plan_time.svg)

![실습 단계별 GPU 메모리 최대 사용량](assets/vram_usage.svg)

| Mac & Cheese KLT 안착 (`0.415 m`) | 수프 캔 KLT 안착 (`0.722 m`) |
|---|---|
| ![Mac & Cheese Pick and Place 완료](assets/15-4_mac_n_cheese_place.jpg) | ![수프 캔 Pick and Place 완료](assets/15-4_soup_can_place.jpg) |

## 내 PC 측정값 비교표 (15-5)

| 측정 항목 | 기준값 (강사 PC · RTX 5070 Ti Laptop 12 GB) | 내 PC 실측값 (✅) |
|---|---|---|
| GPU 이름 · 메모리 | RTX 5070 Ti Laptop · 12 GB | **RTX 5070 Ti Laptop · 12 GB (12,227 MiB)** |
| RT-DETR 검출 속도 · score | 10.6 Hz · 0.95 | **11.73 Hz · 0.9534** |
| 검출 중 GPU 메모리 · 사용률 | 7.6 GB · 90 % | **8.34 GiB (8,540 MiB) · 79~88 % (평균 84.2 %)** |
| 640×640 1장 추론 (CPU · GPU) | 90.6 ms · 13.4 ms (약 7배) | **102.8 ms · 9.07 ms (약 11배)** |
| cuMotion 잡기 · 놓기 계획 시간 | 2.0 s · 12.0 s | **1.63 s · 10.90 s** (수프 캔: `1.53 s · 18.14 s`) |
| Pick and Place 최대 GPU 메모리 | 약 10 GB | **11.12 GiB (11,382 MiB)** (수프 캔: `10.72 GiB`) |
| 상자 이동 거리 | 0.44 m | **0.415 m** (수프 캔 공식 grasp: **0.722 m**) |

<details><summary>측정표 해석 — 15-5 4가지 질문 답변 (✅)</summary>

1. **검출 속도(Hz)를 결정한 병목은 모델인가, 카메라인가?**
   - **카메라다.** TensorRT GPU 모델은 1장당 `9.07 ms`(초당 약 **110장**)까지 추론할 수 있지만, Isaac Sim UR10e 장면 카메라가 약 10~12 Hz로 영상을 발행하므로 최종 `/detections_output` 속도도 카메라 속도에 맞춰 **11.73 Hz**로 결정됐다.
2. **GPU가 CPU보다 몇 배 빨랐으며, 30 fps(33.3 ms)를 CPU로 따라갈 수 있는가?**
   - **약 11배 빨랐다** (`102.8 ms` vs `9.07 ms`). CPU(32스레드)는 초당 약 `9.7장` 수준이라 30 fps 예산(`33.3 ms`)을 전혀 따라갈 수 없고, GPU TensorRT(`9.07 ms`)는 예산의 약 27%만 사용해 여유롭게 실시간 처리가 가능하다.
3. **Pick and Place 최대 VRAM에 FoundationPose를 더하면 내 GPU(12 GB)에 들어가는가?**
   - **들어가지 않는다(OOM 위험).** Isaac Sim + cuMotion + MoveIt만으로 최대 **11.12 GiB / 11.94 GiB**를 사용해 여유 VRAM이 **약 0.82 GiB(845 MiB)**뿐이므로, 여기에 RT-DETR과 FoundationPose까지 같은 GPU에 올리면 12 GB 한계를 초과한다.
4. **놓기(Place) 경로 계획이 잡기(Pick)보다 훨씬 오래 걸린 이유는?**
   - 잡기 단계는 빈 그리퍼로 미리 준비된 여러 grasp 후보 중 도달 가능한 자세 하나를 고르지만, 놓기 단계는 **물체를 그리퍼에 부착(`Fallback object attached`)한 상태**에서 물체 충돌체까지 포함해 탁자·KLT 바구니·로봇 본체와의 충돌을 모두 피하면서 단일 목표 `place_pose`로 가는 경로를 탐색해야 하므로 계획 시간이 크게 늘어난다(`1.63 s → 10.90 s`, 수프 캔은 `1.53 s → 18.14 s`).
</details>

## 막힌 것

- **컨테이너 스크립트 실행 권한 및 마운트 경로 불일치**: `day15_container.sh` 실행 시 `Permission denied`가 발생해 `chmod +x`로 실행 권한을 부여했고, 스크립트 내부의 `LABS`/`WORK` 경로가 `~/nvidia_dli/day15/labs`, `~/nvidia_dli/work/day15`로 고정되어 있어 실제 작업 폴더인 `~/nvidia_dli/work/day11/labs`, `~/nvidia_dli/work/day11`을 가리키도록 수정한 뒤 컨테이너를 재시작해 해결했다.
- **Grasp Editor 기준 프레임 누락**: `work/day11/grasps_mac_and_cheese.yaml`을 `check_grasps.py`로 점검했을 때 `gripper_frame`이 `/Robotiq_2F_140_physics_edit`로 저장되어 거리 `0.335 m` 실패 판정이 났다. 15-4 검증은 `robotiq_base_link` 기준의 검증 통과 파일(`grasps_mac_and_cheese_example.yaml`)로 진행했고, 직접 제작 파일은 `robotiq_base_link` 기준으로 재작성할 예정이다.
- **노트북 GPU 전력 제한 확인**: 재부팅 후 `gpu_mux_mode = 0`(외장 GPU 직결) 및 `nvidia-powerd` 활성화로 TGP가 기본 `65 W`에서 `115 ~ 140 W` Dynamic Boost로 동작함을 확인했고, 실제로 RT-DETR 추론(`9.07 ms`)과 Pick and Place(`68~85 W` 소비)가 안정적으로 실행됐다.

## 해 볼 것

- [x] 15-3: RT-DETR 검출 Hz · VRAM 및 CPU vs GPU 1장 추론 시간 직접 측정 (✅)
- [x] 15-4: UR10e Pick and Place 2~6단계 완주 및 Mac & Cheese(`0.415 m`) · 수프 캔(`0.722 m`) 실측 기록 (✅)
- [x] 15-5: 내 PC 측정표 및 4가지 질문 답변 완성 · 차트 3종 및 캡처 3장 반영 (✅)
- [ ] 15-2 보완: `robotiq_base_link` 기준으로 Mac & Cheese 잡기 후보 3개+ 재작성 및 `check_grasps.py` 통과
- [ ] 15-5 미션: `--object soup_can`으로 수프 캔 grasp 3개+(`finger_joint < 0.78`) 직접 제작해 공식 grasp(`0.722 m`)와 비교
