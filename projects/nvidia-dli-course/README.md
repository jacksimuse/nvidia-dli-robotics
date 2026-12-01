---
type: project
title: NVIDIA DLI 피지컬 AI 과정 (Isaac Sim SIL·HIL)
date: 2026-12-01
project: nvidia-dli-course
tags: [isaac-sim, ros2, sil, hil, vision]
status: wip
code_repo: 이 저장소 src/
related: [TS-001]
---

# NVIDIA DLI 피지컬 AI 과정 (Isaac Sim SIL·HIL)

## 한 줄 요약
- NVIDIA DLI(Deep Learning Institute) 과정을 Isaac Sim 5.1 · ROS 2 Jazzy · Ubuntu 24.04 로 옮긴 PinkLAB 강의를 들으며 정리한 강의 노트와 실습 코드.

## 목표 · 범위
- 일차별 강의 자료(PDF · 발표 HTML · 실습 파일)의 핵심을 정리하고, 실습을 확장한 코드를 남긴다.
- 강의 자료 원본(PDF · HTML)은 저작권이 PinkLAB 에 있으므로 **저장소에 올리지 않는다.** 로컬 `~/nvidia_dli/lectures/dayNN/` 에만 두고 여기는 요약만 쓴다.

## 구조
```
Day 05: ROS 2 → 로봇에 명령        (/cmd_vel → OmniGraph → Nova Carter 바퀴)
Day 06: 로봇 카메라 → AI → 결과     (카메라 → Isaac ROS UNet 영상 분할 → 마스크)
  └ 확장: 카메라 → 분할 → 사람 수 → /cmd_vel   (src/mask_counter.py, 보고 판단해 움직이는 SIL 루프)
Day 07 예고: 같은 구조를 PC 두 대로 나눠 HIL(Hardware-in-the-Loop) 흉내
```

## 환경
| 항목 | 값 |
|---|---|
| 시뮬레이터 | Isaac Sim 5.1 (`~/nvidia_dli/isaacsim`) |
| ROS 2 | Jazzy (호스트) · `ROS_DOMAIN_ID=27` |
| Isaac ROS | 4.0 개발 컨테이너 (`isaac-ros activate`, 작업 폴더 `~/nvidia_dli/isaac_ros-dev` ↔ `/workspaces/isaac_ros-dev`) |
| 로컬 강의 자료 | `~/nvidia_dli/lectures/day05`, `day06` (`pdf/` · `present/` · `labs/` · `TITLE.txt`) |

## 실행 방법
```bash
# 컨테이너 안 — 호스트 Isaac Sim 과 통신하려면 UDP 전송 필요 (TS-001)
export FASTDDS_BUILTIN_TRANSPORTS=UDPv4
python3 /workspaces/isaac_ros-dev/mask_counter.py --ros-args -p use_sim_time:=true
```

## 진행 현황
| 날짜 | 내용 | 상태 |
|---|---|---|
| 2026-11-30 | 5-3 Action Graph 분석, 코드로 재생성하는 `src/build_cmdvel_graph.py` ([로그](../../logs/2026/11/2026-11-30_action-graph-as-code.md)) | ✅ 원본과 차이 0건 |
| 2026-12-01 | Day05–06 강의 자료 정리, mask_counter 사람 수 기반 속도 제어 ([로그](../../logs/2026/12/2026-12-01_people-speed-control-and-lecture-notes.md)) | ✅ 가짜 마스크로 확인, 실제 UNet 연동은 미확인 |

---

## 강의 노트

### Day 05 · SIL · HIL 개념 · ROS 2 로 로봇 구동
DLI SIL 과정(S-OV-31) L1~L4 · HIL 과정(S-OV-32) L1~L2.

| 자료 | 핵심 |
|---|---|
| 5-1 ROS 2 핵심과 SIL (개념) | `geometry_msgs/Twist`: 차동 구동 로봇은 `linear.x`(앞뒤) · `angular.z`(회전, + 는 왼쪽·반시계)만 씀. 단위 m/s · rad/s. sim time = Isaac Sim 시계를 `/clock` 으로 따름(`use_sim_time:=true`). SIL(Software-in-the-Loop) = 하드웨어 없이 가상 로봇으로 소프트웨어 시험. Isaac Sim 의 SIL 방법 3가지: OmniGraph · Python API · ROS 패키지 직접 실행 |
| 5-2 HIL 과 Jetson (개념) | SIL 은 알고리즘이 맞는지, HIL 은 실제 로봇 컴퓨터에서 속도 · 메모리 · 전력 · 통신이 버티는지 확인. Jetson 모듈 비교(Orin Nano 34 TOPS ~ AGX Orin 275 TOPS ~ Thor). TOPS(Tera Operations Per Second). Nova Carter 실제 제품은 AGX Orin |
| 5-3 [실습] OmniGraph 로 Nova Carter 구동 | 노드 11개로 `/cmd_vel` → Differential Controller → Articulation Controller 그래프 직접 구성. 연결 12개 표, 값 `wheelDistance=0.413`, `wheelRadius=0.14`. `ros2 topic pub` · `teleop_twist_keyboard` 로 운전 |
| 5-4 [실습] Python 스크립팅 | Script Editor(탭끼리 Python 환경 공유). 같은 "바닥 + 떨어지는 상자"를 USD API(`pxr`, 약 20줄) vs Core API(`isaacsim.core.api`, 4줄)로 비교 |
| 5-5 정리 · 해 볼 것 | 공식 과정(4.5 · Humble) ↔ 5.1 · Jazzy 차이 표, 과제 3개 |

**함정 (강사 PC 확인)**
- Make Array 에 `input1` 을 추가하지 않으면 `shape mismatch: value array of shape (1,2) could not be broadcast ...` 경고 후 로봇이 안 움직임.
- `ros2 topic pub` 을 Ctrl+C 해도 로봇은 마지막 명령대로 계속 감 → 0 을 `--once` 로 보내야 멈춤.
- import 이름 변경: `omni.isaac.core...` → `isaacsim.core.api...` (옛 이름은 경고, 6.0 에서 제거).
- 기준 수치: 0.2 m/s 로 5초에 0.84 m.

### Day 06 · SIL 실습 — Isaac ROS 영상 분할
DLI SIL 과정 L5~L8.

| 자료 | 핵심 |
|---|---|
| 6-1 영상 분할 · Isaac ROS · 개발 컨테이너 (개념) | 분류 · 검출 · 분할 차이. PeopleSemSegNet = 픽셀마다 사람(1)/배경(0). NITROS = Isaac ROS 노드끼리 GPU 메모리 그대로 전달. TensorRT = ONNX → 이 GPU 전용 `model.plan` (다른 PC 엔진 복사 금지). rosbag 으로 먼저 소프트웨어만 검증 → 그다음 Isaac Sim 카메라 |
| 6-2 [실습] Isaac ROS 개발 환경 준비 | Docker · NVIDIA Container Toolkit · Isaac ROS CLI → `isaac-ros activate` → apt 설치(**컨테이너 들어올 때마다**) → 모델 받기 · 엔진 만들기(처음 한 번). 컨테이너는 첫 터미널을 닫으면 삭제(`--rm`) |
| 6-3 [실습] rosbag 으로 영상 분할 | 터미널 3개(launch · `ros2 bag play -l` · `rqt_image_view`). 토픽으로 인코더 → 추론 → 디코더 흐름 확인 |
| 6-4 [실습] Isaac Sim 카메라로 SIL | Robotics Examples > ROS2 > Isaac ROS > Sample Scene(창고 · 작업자 2명 · Nova Carter). 입력 `/front_stereo_camera/left/image_rect_color`. Worker 를 옮기면 마스크가 따라옴 — 분할 노드는 그대로, 입력만 바뀌는 것이 SIL |
| 6-5 [확장] 마스크 세기 노드 · sim time · 지연 | `mask_counter.py` 로 사람 비율 · 지연(강사 PC 67 ms, 17~20 Hz) 측정. rosbag 에 붙이면 지연이 엉뚱한 이유 = 녹화 시각 vs 현재 시각(→ `ros2 bag play --clock`). 과제: `/speed_hint`, shuffleseg 모델 비교 |

**함정 (강사 PC 확인)**
- 강제 종료 뒤 남은 `component_container_mt` 때문에 노드 이름이 중복 → `ps -ef | grep component_container` 로 찾아 kill.
- 6-4 용 launch 에서는 `/segmentation_image_overlay` 가 안 나옴 → 마스크와 입력을 따로 봄.

### 자료 활용법
- **pdf/** = 따라 하는 교재. 명령어 · 연결표 · 설정값 · 공식 과정과의 차이가 다 있음. 다시 세팅할 때 기준.
- **present/** = 같은 내용의 슬라이드(HTML). 수업 따라가기 · 과제 발표 화면용.
- **labs/** = 실습 원본. 고칠 때는 `isaac_ros-dev/` 로 복사해서 고치고 원본은 둔다.
- 각 PDF 의 **"공식 과정과 다른 점"** 박스를 먼저 읽기 — NVIDIA 공식 문서와 버전 차이로 막히는 곳이 거의 다 여기.
- **"강사 PC" 수치**를 내 결과와 비교 — 크게 다르면 설정 문제 신호.
- 매번 반복하는 6-2 의 apt 설치는 스크립트로 만들어 두기.

## 기록
- 실험: [`experiments/`](experiments/)
- 관련 로그·문제 해결: [`INDEX.md`](../../INDEX.md)의 이 프로젝트 항목

## 다음 단계
- 실제 UNet 출력으로 `src/mask_counter.py` 속도 제어 확인 (Worker 를 Carter 앞으로 옮기며)
- shuffleseg 모델 비교, `ros2 bag play --clock` 으로 rosbag 지연 재기
- Day 07 HIL: 짝과 `ROS_DOMAIN_ID` 맞추기, 두 PC 간 DDS 전송 설정 확인 (TS-001 참고)
