# Day 06 · SIL 실습 — Isaac ROS 영상 분할

[← Day 05](../day05-sil-hil-ros2/README.md) · [전체 지도](../../README.md) · [Day 07 →](../day07-hil-sdg/README.md)

> **공식 과정** DLI SIL 과정 L5~L8
> **오늘의 질문** 로봇 카메라 영상을 GPU 로 실시간 이해하는 인식 파이프라인을, 실제 로봇 없이 어떻게 시험하나?

## 한눈에

<div class="grid cards" markdown>

-   **67 ms · 17~20 Hz**

    UNet 분할 지연 · 출력 주기 (강사 PC)

-   **0.5 → 0.15 m/s**

    사람 0명 → 2명 · 가짜 마스크로 확인 ✅

-   **끊기면 정지**

    마스크 1초 끊김 → 워치독이 0 m/s ✅

-   **[실험실 열기](https://jacksimuse.github.io/nvidia-dli-robotics/02-sil-hil/day06-isaac-ros-segmentation/lab/index.html)**

    마스크 → 속도 판단 · 인식이 끊겼을 때 블라인드 거리

</div>

![사람 수에 따른 속도 명령](assets/speed_table.svg)

> [!WARNING]
> **오늘의 함정** — 속도 명령은 마지막 값이 유지된다 → 입력이 끊길 때 멈추는 워치독이 꼭 필요.


## 한 장 요약

```mermaid
flowchart LR
    subgraph IN["입력 (바꿔 끼움)"]
        BAG["🎞️ rosbag<br/>녹화 영상"]
        CAM["📷 Isaac Sim 카메라<br/>/front_stereo_camera/left/image_rect_color"]
    end
    BAG --> ENC
    CAM --> ENC
    ENC["전처리<br/>(인코더)"] --> UNET["UNet 추론<br/>TensorRT model.plan"] --> DEC["디코더"] --> M["🟩 마스크<br/>사람 1 / 배경 0"]
    M --> MC["mask_counter<br/>사람 수 · 비율"] --> CV["/cmd_vel<br/>속도 제어"]
```

> **SIL 의 핵심**: 분할 노드는 그대로 두고 **입력만** rosbag → 시뮬 카메라로 바꾼다. 나중에 실제 카메라로 바꿔도 노드는 같다.

## 개념

| 용어 | 한 줄 |
|---|---|
| 분류 · 검출 · 분할 | 사진 전체 1개 라벨 / 물체마다 상자 / **픽셀마다** 라벨 |
| PeopleSemSegNet | 픽셀마다 사람(1) · 배경(0) |
| NITROS | Isaac ROS 노드끼리 GPU 메모리를 복사 없이 전달 |
| TensorRT | ONNX → **이 GPU 전용** 엔진 `model.plan` (다른 PC 엔진 복사 금지) |
| 순서 | rosbag 으로 소프트웨어만 먼저 검증 → 그다음 Isaac Sim 카메라 |

> 📚 **더 자세히** — Docker · NITROS · rosbag 을 *왜* 쓰는지, 복사 비용 계산과 지연 측정까지: [용어·기술 정리](../../glossary/docker-isaac-ros.md)

## 6-2 · Isaac ROS 개발 컨테이너

```mermaid
flowchart LR
    D["Docker + NVIDIA<br/>Container Toolkit"] --> CLI["Isaac ROS CLI"] --> ACT["isaac-ros activate"]
    ACT --> APT["apt 설치<br/>⚠️ 들어올 때마다"]
    ACT --> MOD["모델 받기 · 엔진 만들기<br/>처음 한 번"]
```

- 컨테이너는 `--rm` → **첫 터미널을 닫으면 삭제**. 그래서 apt 설치는 매번 (스크립트로 만들어 두기).
- 폴더 연결: `~/nvidia_dli/isaac_ros-dev` ↔ `/workspaces/isaac_ros-dev`

## 6-3 · rosbag 으로 분할 · 6-4 · Isaac Sim 카메라로 SIL

| | 6-3 rosbag | 6-4 Isaac Sim |
|---|---|---|
| 터미널 | launch · `ros2 bag play -l` · `rqt_image_view` | launch · Isaac Sim (Play) · 뷰어 |
| 장면 | 녹화 영상 | Robotics Examples > ROS2 > Isaac ROS > Sample Scene (창고 · 작업자 2명 · Nova Carter) |
| 확인 | 토픽으로 인코더 → 추론 → 디코더 흐름 | **Worker 를 옮기면 마스크가 따라옴** |

> [!WARNING]
> **함정 (강사 PC 확인)**
> - 강제 종료 뒤 남은 `component_container_mt` 때문에 노드 이름 중복 → `ps -ef | grep component_container` 로 찾아 kill.
> - 6-4 용 launch 에서는 `/segmentation_image_overlay` 가 안 나옴 → 마스크와 입력을 따로 봄.

## 6-5 · 마스크 세기 노드 · sim time · 지연

- `mask_counter.py` 로 사람 비율 · 지연 측정 (강사 PC 67 ms, 17~20 Hz).
- rosbag 에 붙이면 지연이 엉뚱한 이유 = **녹화 시각 vs 현재 시각** → `ros2 bag play --clock`.

---

## 확장 실습 — 사람 수 기반 속도 제어 (✅ 가짜 마스크로 확인)

[`mask_counter.py`](code/mask_counter.py) 를 "보고 → 판단해 → 움직이는" SIL 루프로 확장.

| 판단 | 규칙 |
|---|---|
| 사람 수 | 사람 픽셀의 연결 성분(`cv2.connectedComponentsWithStats`), 화면 0.2% 미만 덩어리는 잡음 |
| 속도표 | 0명 **0.5** · 1명 **0.3** · 2명 **0.15** · 3명 이상 **0.0** m/s |
| 가까움 | 사람 픽셀 > 15% → 정지 (`near_ratio`) |
| 안전 | 10 Hz 발행 · **마스크 1초 끊기면 정지** · 종료 시 정지 명령 · `/speed_hint` 문자열 |

| 시험 | 결과 |
|---|---|
| 가짜 마스크 0명 | ✅ `linear.x = 0.5`, Carter x: −2.17 → −3.02 m |
| 가짜 마스크 2명 | ✅ `people=2 person=4.6% → speed=0.15 m/s` |
| 마스크 끊김 | ✅ 2초 뒤 `linear.x = 0.0` |
| 실제 UNet 출력 + Worker 이동 | ⚠️ 아직 (UNet launch 가 꺼져 있었음) |

**배운 것**
- 🔑 사람 **비율**과 **수**는 다르다 — 겹친 두 사람은 한 덩어리. 가까움은 비율로, 혼잡도는 수로.
- 🔑 속도 명령은 마지막 값이 유지됨 → 입력이 끊길 때 멈추는 **워치독**이 꼭 필요 (Day 05 의 `--once` 함정과 같은 이유).
- 장면이 무거우면 sim time 이 실제보다 느리게 흐름 → 타이머 · 지연은 `use_sim_time:=true` 기준.
- 예제 장면의 Carter 는 이미 `/cmd_vel` 구독 그래프가 있어서 Twist 만 보내면 움직임 — 소프트웨어는 실제 로봇과 같다.

## 컨테이너에서 Isaac Sim 토픽이 안 보일 때

```bash
export FASTDDS_BUILTIN_TRANSPORTS=UDPv4   # 컨테이너 터미널마다, ROS 2 명령 전에
python3 /workspaces/isaac_ros-dev/mask_counter.py --ros-args -p use_sim_time:=true
```

컨테이너(root)와 호스트 사용자가 달라 FastDDS 공유메모리 전송이 막힘(추정) → UDP 로 강제하니 바로 수신 ✅ → [TS-001](../../troubleshooting/TS-001_container-fastdds-shm.md)

### 내 실습 기록 (2026-12-01)

- 장면 `carter_warehouse_apriltags_worker.usd` 의 `/World/Nova_Carter_ROS/differential_drive` 그래프가 이미 `/cmd_vel` 을 구독 (`maxLinearSpeed=1.0`).
- UNet launch 가 꺼져 있어 **가짜 마스크**(960 × 544, 사람 0명 · 2명 사각형)를 발행해 시험.
- [ ] UNet launch 를 띄우고 Worker 를 Carter 앞으로 옮기며 실제 속도 변화 확인
- [ ] `speeds` · `min_blob` · `near_ratio` 튜닝, 사람이 화면 중앙에 있는지도 반영할지 검토
- [ ] shuffleseg 모델과 비교 (6-5 해 볼 것)

## 자습 — 산업 예제

[`practice/`](practice/) — 🔧 6-1 안전 감속 노드 고도화 (히스테리시스 · 가감속 제한 · 워치독 · `/diagnostics` · pytest 16개, 실행 중 버그 2개 발견) · 📝 6-2 rosbag 회귀 테스트 · 📝 6-3 화면 영역별 감속

## 다음 (Day 07 예고 · HIL)

- 같은 구조를 PC 두 대로 나눠 HIL 흉내 → 짝과 `ROS_DOMAIN_ID` 맞추기, 두 PC 간 DDS 전송 확인
- 실제 UNet 출력으로 속도 제어 확인, shuffleseg 모델 비교, `ros2 bag play --clock` 으로 지연 재기
