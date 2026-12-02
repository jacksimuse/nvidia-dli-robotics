# 🤖 NVIDIA DLI 로보틱스 과정 — 학습 기록

> PinkLAB 이 NVIDIA DLI(Deep Learning Institute) 로보틱스 과정을 **Isaac Sim 5.1 · ROS 2 Jazzy · Ubuntu 24.04** 로 옮겨 진행하는 30일 과정을 들으며 정리하는 저장소입니다.
> 일차마다 **강의 핵심 요약 + 다이어그램 + 함정 + 내가 실습·확장한 코드와 결과**를 한 폴더에 담습니다.
> 강의 원본(PDF · 슬라이드 · 강사 배포 코드)은 저작권이 PinkLAB 에 있어 올리지 않습니다.

## 🗺️ 30일 로드맵

```mermaid
flowchart LR
    A["DLI 1<br/>Robotics Foundations<br/>1~4일차"] --> B["DLI 2<br/>SIL · HIL 검증<br/>5~8일차"]
    B --> C["DLI 3<br/>로봇 학습<br/>(강화학습)"]
    C --> D["DLI 4<br/>ROS 2 가속<br/>(Isaac ROS)"]
    D --> E["DLI 5 · 6<br/>디지털 트윈"]
    E --> F["DLI 7 · 8<br/>종합 · 인증"]
    style A fill:#76b900,color:#fff
    style B fill:#76b900,color:#fff
```

**로봇을 시뮬레이터에 넣고 → 검증하고 → 학습시키고 → ROS 2 로 가속하고 → 디지털 트윈으로 묶은 뒤 → 종합 · 인증**
2026-11-23 ~ 2027-01-05 · 하루 8시간 · 30 훈련일 · 통합 미션 4 · 8 · 12 · 16 · 19 · 23일차 · 목표 자격증 NVIDIA-Certified Professional: OpenUSD Development

## 📅 진도

| 모듈 | 일차 | 주제 | 내가 만든 것 | 상태 |
|---|:---:|---|---|:---:|
| [**DLI 1** · Robotics Foundations](01-robotics-foundations/) | [01](01-robotics-foundations/day01-autonomous-robots/) | 자율로봇 전체 그림 · 차동구동 · PID · A* | 강의 실습 실행 | ✅ |
| | [02](01-robotics-foundations/day02-first-robot/) | 첫 로봇 조립 · OmniGraph 조종 · ROS 2 센서 | 🌕 달 탐사 로버 게임 · 주행 튜닝 (선회 5°/s → 60°/s) | ✅ |
| | [03](01-robotics-foundations/day03-robot-assets/) | URDF 로봇 가져오기 · ROS 2 · RViz | 🏁 S자 코스 자율주행 1.6 m/s · 충돌 0 | ✅ |
| | [04](01-robotics-foundations/day04-integration-mission/) | 🎯 통합 미션 — 로봇 + 물체 + 장면 | 🦾 UR10e 머그컵 픽앤플레이스 3/3 | ✅ |
| [**DLI 2** · SIL · HIL](02-sil-hil/) | [05](02-sil-hil/day05-sil-hil-ros2/) | SIL · HIL 개념 · `/cmd_vel` 로 구동 | ⚙️ Action Graph 를 코드로 재생성 | ✅ |
| | [06](02-sil-hil/day06-isaac-ros-segmentation/) | Isaac ROS 영상 분할 (UNet · TensorRT) | 🚶 사람 수 → 속도 제어 노드 | 🔄 |
| | [07](02-sil-hil/day07-hil-sdg/) | HIL (PC 두 대) · 합성 데이터(SDG) · YOLO 미세조정 | 📦 같은 검증셋 비교: 600장 모델 mAP50 0.95 vs 100장 0.63 | ✅ |
| | 08 | 🎯 통합 미션 | | ⏳ |
| DLI 3 ~ 8 | 09~30 | 강화학습 · Isaac ROS 가속 · 디지털 트윈 · 종합 | | ⏳ |

✅ 완료 · 🔄 일부 실습 남음 · ⏳ 예정

## 🏋️ 자습

수업 노트 다음에 일차 폴더의 `practice/` 에서 **산업 상황으로 다시 푸는 예제**를 한다 — 방법과 체크리스트: [PRACTICE.md](PRACTICE.md)

| 일차 | 🔧 풀이 예제 | 📝 자습 과제 |
|:---:|---|---|
| [06](02-sil-hil/day06-isaac-ros-segmentation/practice/) | 안전 감속 노드 고도화 | rosbag 회귀 테스트 · 화면 영역별 감속 |
| [07](02-sil-hil/day07-hil-sdg/practice/) | 누수 없는 데이터셋 · 모델 카드 · 배포 지연 예산 | 오탐 줄이기 SDG · 실제 조건 지연 · FP16/INT8 |

## 📂 저장소 구조

```
├─ README.md                       ← 지금 이 페이지 (로드맵 · 진도)
├─ 01-robotics-foundations/        DLI 1 (1~4일차)
│  ├─ README.md                    모듈 요약 · 통합 미션
│  └─ dayNN-<주제>/
│     ├─ README.md                 일차 노트
│     ├─ code/                     내 실습 코드
│     └─ practice/                 자습 — 산업 예제 (PRACTICE.md)
├─ 02-sil-hil/                     DLI 2 (5~8일차)
├─ glossary/                       📗 ROS 2 · 로봇 용어 · 📕 DLI 시험 · 퀴즈 대비
├─ troubleshooting/                막힌 문제 기록 (TS-번호)
└─ setup/                          실습 환경 · 코드 실행 방법
```

## 🧵 일차를 관통하는 흐름

같은 개념이 일차마다 모양을 바꿔 다시 나옵니다.

```mermaid
flowchart TB
    subgraph D1["Day 01 · Python"]
        K["차동구동 식<br/>r = 0.14, L = 0.413"]
        P["PID · A*"]
    end
    subgraph D2["Day 02 · Isaac Sim GUI"]
        DC["Differential Controller 노드<br/>(내 로봇 치수 입력)"]
    end
    subgraph D5["Day 05 · ROS 2"]
        CV["/cmd_vel → Differential Controller<br/>→ Articulation Controller"]
    end
    subgraph D6["Day 06 · AI"]
        AI["카메라 → 분할 → 판단 → /cmd_vel"]
    end
    K --> DC --> CV --> AI
    P -.->|"Day 03 자율주행<br/>(경로 + 추종)"| CV
```

| 반복되는 개념 | 처음 | 다시 나오는 곳 |
|---|---|---|
| 차동구동 기구학 (`r`, `L`) | Day 01 | Day 02 Differential Controller · Day 05 `wheelRadius=0.14`, `wheelDistance=0.413` |
| 속도 명령 `Twist` (`linear.x`, `angular.z`) | Day 02 | Day 03 자율주행 · Day 05 `/cmd_vel` · Day 06 속도 제어 |
| sim time (`/clock`, `use_sim_time`) | Day 01 | Day 03 랩 타이머 · Day 06 지연 측정 |
| OmniGraph (Action Graph) | Day 02 | Day 02 라이다 · 카메라 · Day 05 ROS 2 구동 |
| ROS 2 ↔ Isaac Sim 브리지 | Day 01 | 모든 일차 |

## 📚 함께 보기

- 용어집: [📗 ROS 2 · 로봇 용어](glossary/ros2-robotics.md) · [📕 DLI 시험 · 퀴즈 대비](glossary/dli-exam.md)
- 실습 환경 · 실행 방법: [setup/](setup/README.md)
- 문제 해결: [TS-001 컨테이너 ↔ 호스트 ROS 2 통신](troubleshooting/TS-001_container-fastdds-shm.md)

> **표시 규칙** ✅ 직접 실행해서 확인 · ⚠️ 코드만 작성했거나 아직 확인 못 함
