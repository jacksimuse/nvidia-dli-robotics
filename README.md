<div align="center">

# NVIDIA DLI 로보틱스 학습 기록

**Isaac Sim 5.1 · ROS 2 Jazzy 로 듣는 30일 로보틱스 과정을, 하루 한 폴더씩 정리하는 공부 블로그**

[![Days](https://img.shields.io/badge/%EC%99%84%EB%A3%8C-8%20%2F%2030%EC%9D%BC%EC%B0%A8-76b900)](#커리큘럼)
[![Hours](https://img.shields.io/badge/%EC%88%98%EC%97%85-88%EC%8B%9C%EA%B0%84-818cf8)](#커리큘럼)
[![Isaac Sim](https://img.shields.io/badge/Isaac%20Sim-5.1-76b900?logo=nvidia&logoColor=white)](https://docs.isaacsim.omniverse.nvidia.com/)
[![ROS 2](https://img.shields.io/badge/ROS%202-Jazzy-22314E?logo=ros&logoColor=white)](https://docs.ros.org/en/jazzy/)
[![Ubuntu](https://img.shields.io/badge/Ubuntu-24.04-E95420?logo=ubuntu&logoColor=white)](https://ubuntu.com/)

[학습 기록 사이트](https://jacksimuse.github.io/nvidia-dli-robotics/) · [커리큘럼](#커리큘럼) · [이렇게 공부합니다](#이렇게-공부합니다) · [일차 노트](#일차-노트-구성) · [자습](#자습--산업-예제로-다시-풀기) · [저장소 구조](#저장소-구조)

</div>

![커리큘럼 지도. 가운데 시작점에서 DLI 1 은 왼쪽, DLI 2 는 위쪽으로 일차가 이어지고, 아직 시작하지 않은 DLI 3~8 은 점선 원으로 남아 있다](assets/curriculum-map.svg)

## 소개

PinkLAB 이 NVIDIA DLI(Deep Learning Institute) 로보틱스 과정을 **Isaac Sim 5.1 · ROS 2 Jazzy · Ubuntu 24.04** 로 옮겨 진행하는
30일 과정(2026-11-23 ~ 2027-01-05, 하루 8시간)을 들으며 쓰는 기록입니다. 로봇을 시뮬레이터에 넣고 → 검증하고 → 학습시키고 →
ROS 2 로 가속하고 → 디지털 트윈으로 묶은 뒤 → 종합 · 인증까지 갑니다. 목표 자격증은 NVIDIA-Certified Professional: OpenUSD Development 입니다.

강의 원본(PDF · 슬라이드 · 강사 배포 코드)은 저작권이 PinkLAB · NVIDIA 에 있어 올리지 않고, **내가 이해한 내용과 직접 돌린 코드 · 숫자**만 남깁니다.

## 이렇게 공부합니다

- **하루 = 폴더 하나**: 그날 배운 것, 다이어그램, 빠지기 쉬운 함정, 내가 실습 · 확장한 코드와 결과를 일차 폴더 하나에 모읍니다.
- **숫자로 남기기**: "잘 됐다" 대신 mAP50 0.95 vs 0.63, 선회 5°/s → 60°/s, 자율주행 1.6 m/s 처럼 잰 값을 남깁니다. 직접 돌려 확인한 값은 ✅, 강의 · 강사 PC 값은 따로 표시합니다.
- **강의 다음 한 걸음**: 강의 실습을 그대로 따라 하는 데서 끝내지 않고, 게임 · 자율주행 코스 · 픽앤플레이스처럼 하나씩 더 만들어 봅니다.
- **만져 보는 실험실**: 개념은 슬라이더로 바꿔 보는 작은 웹 페이지(`lab/index.html`)로 다시 봅니다 — IoU, 지연 예산 같은 것들.
- **다음 날 산업 예제로 다시 풀기**: 수업은 "기능이 돈다"까지, 자습은 "남에게 넘길 수 있다"까지 — 테스트 · 데이터셋 카드 · 지연 예산을 붙입니다.
- **용어집 · 시험 대비**: 새 용어와 퀴즈 문답을 모아 두고 자격시험 준비에 씁니다.

## 커리큘럼

지도에서 원 하나가 일차 하나이고, 선은 먼저 들으면 좋은 일차를 잇습니다. 채운 원은 완료, 반만 채운 원은 일부 실습이 남은 일차, 점선 원은 예정입니다.
[학습 기록 사이트](https://jacksimuse.github.io/nvidia-dli-robotics/)에서는 원을 누르면 그 일차의 요약과 노트 링크가 열립니다.

| 모듈 | 일차 | 주제 | 내가 만든 것 | 상태 |
|---|:---:|---|---|:---:|
| [**DLI 1** · Robotics Foundations](01-robotics-foundations/) | [01](01-robotics-foundations/day01-autonomous-robots/) | 자율로봇 전체 그림 · 차동구동 · PID · A* | 강의 실습 실행 | ✅ |
| | [02](01-robotics-foundations/day02-first-robot/) | 첫 로봇 조립 · OmniGraph 조종 · ROS 2 센서 | 🌕 달 탐사 로버 게임 · 주행 튜닝 (선회 5°/s → 60°/s) | ✅ |
| | [03](01-robotics-foundations/day03-robot-assets/) | URDF 로봇 가져오기 · ROS 2 · RViz | 🏁 S자 코스 자율주행 1.6 m/s · 충돌 0 | ✅ |
| | [04](01-robotics-foundations/day04-integration-mission/) | 🎯 통합 미션 — 로봇 + 물체 + 장면 | 🦾 UR10e 머그컵 픽앤플레이스 3/3 | ✅ |
| [**DLI 2** · SIL · HIL](02-sil-hil/) | [05](02-sil-hil/day05-sil-hil-ros2/) | SIL · HIL 개념 · `/cmd_vel` 로 구동 | ⚙️ Action Graph 를 코드로 재생성 | ✅ |
| | [06](02-sil-hil/day06-isaac-ros-segmentation/) | Isaac ROS 영상 분할 (UNet · TensorRT) | 🚶 사람 수 → 속도 제어 노드 | 🔄 |
| | [07](02-sil-hil/day07-hil-sdg/) | HIL (PC 두 대) · 합성 데이터(SDG) · YOLO 미세조정 | 📦 같은 검증셋 비교: 600장 모델 mAP50 0.95 vs 100장 0.63 | ✅ |
| | [08](02-sil-hil/day08-kit-app-streaming/) | 🎯 Kit App Streaming · 웹 ↔ Kit 메시지 · DLI 2 미션 | 🖥️ USD Viewer 앱 첫 실행 81 s (강사 PC 449 s) · 스트리밍 앱 10 s | 🔄 |
| [**DLI 3** · ROS 2 · Simulation Interfaces](03-sim-interfaces/) | [09](03-sim-interfaces/day09-ros2-sensors-teleop/) | Nova Carter RTX 라이다 · RViz · `/cmd_vel` 텔레옵 | ⌨️ 데드맨 키보드 텔레옵 · `TwistStamped` 필터 | 🔄 |
| | [10](03-sim-interfaces/day10-nav2-sil-testing/) | Occupancy Map · Nav2 두 대 · Simulation Interfaces · SIL 시험 | 🤖 챌린지 7/7 단계 · 42번 시험 PASS (단계 진행 · limo 밀기) | ✅ |
| | [11](03-sim-interfaces/day11-isaac-manipulation/) | Isaac for Manipulation · Grasp Editor · RT-DETR · cuMotion | 🦾 RT-DETR 11.73 Hz(GPU 9.07 ms, 11배) · cuMotion Pick & Place (Mac & Cheese 0.415 m · 수프 캔 0.722 m) | ✅ |
| [**DLI 4** · 로봇 학습 · Sim-to-Real](04-robot-learning/) | [12](04-robot-learning/day12-isaac-lab-rl/) | Isaac Lab · PPO · ANYmal-C 보행 · 보상 설계 | 🐕 Mean reward 20.74 · 에피소드 963 (강사 21.24) | ✅ |
| | [13](04-robot-learning/day13-pendulum-reward/) | 진자 Direct task · 보상 빈칸 ① 세운 정도 · ② 에너지 | 🎯 upright 0.549 → 0.941 · sim 섬 vs "실물" 87° 앞 | ✅ |
| | [14](04-robot-learning/day14-sim-to-real/) | Reality Gap · 지연 · 마찰 · 센서 측정 · ONNX | 📏 지연 40 ms · 가속 0.8 · 마찰 2배 → "실물" 1.73 s 에 섬 | ✅ |
| | [15](04-robot-learning/day15-pl2m-reach/) | TF · URDF · actuator · 중력 · PL-2M Reach | 🦾 방향 보상 0 → 64° · 목표 상자 24 mm vs 85 mm | ✅ |
| [**DLI 5 · 6** · 디지털 트윈](05-digital-twin/) | [16](05-digital-twin/day16-openusd-booth/) | OpenUSD 레이어 · reference · payload · Variant · 익스텐션 | 🏗️ 부스 레이어 파일 넷 (여는 파일 156 B) · 검토 안 | 🔄 |
| | [17](05-digital-twin/day17-pl2m-mission/) | PL-2M mission · 도킹 · 합성 데이터 YOLO · 그만두기 | | ⏳ |
| | [18](05-digital-twin/day18-mobilitygen-motion-data/) | MobilityGen 모션 데이터 · 기록 · 재생 렌더링 · 선별 · 학습 | 🗺️ 데이터셋 v1 69개 · 커버리지 22.7 → 48.2 % · 거리 MAE 2.21 → 0.26 m | ✅ |
| | [19](05-digital-twin/day19-warehouse-digital-twin/) | Kit 앱으로 창고 디지털트윈 · 검토 도구 · 물리 | 🏭 통로 후보 2.96 m 통과 · 0.70 m 불가 · 마찰 0.9 / 0.05 | ✅ |
| | [20](05-digital-twin/day20-warehouse-review-extension/) | Kit 익스텐션으로 창고 검토 도구 · 낙하 시험 · 경로 간섭 | 🧰 6단 더미 2개 · 안 무너져도 기록 78개 중 9개와 겹침 | 🔄 |
| | [21](05-digital-twin/day21-synthetic-data-duck/) | 오리 로봇 카메라 · 합성 데이터 · 무작위화 · 분포 점검 | 🦆 먼 공 9 → 80개 · 배치 누수 24 → 0 | ✅ |
| | [22](05-digital-twin/day22-cosmos-restyle/) | Cosmos 3 Nano · 윤곽선으로 겉모습 바꾸기 · 상자 레이블 검사 | 🎨 못 쓰는 공 상자 4 → 1 · 중복 레이블 50개 발견 | ✅ |
| | [23](05-digital-twin/day23-gr00t-policy-eval/) | GR00T N1.6 정책 평가 · 성공률 · 조건별 비교 | 🧪 비교 기준 오류 발견 20 → 60 % · 로봇 색만 바꾸면 20 % | ✅ |
| DLI 7 · 8 | 22~30 | 종합 · 인증 | | ⏳ |
| [**번외편** · G1 · Pinky Pro](bonus/) | [b01](bonus/bonus01-g1-motion-imitation/) | 모션 모방 · RSI · 걷기 → 이소룡 쿵푸 | 🤸 걷기 2000회 · 쿵푸 3000회 (300회에 11 s 버팀) | ✅ |
| | [b02](bonus/bonus02-pinky-road-rl/) | 합성 데이터 YOLO 도로 분할 · 도로 시야 주행 | 🛣️ mask mAP50 0.981 · in_lane 0.956 · 가중치 0 · flip 0 비교 | ✅ |

✅ 완료 · 🔄 일부 실습 남음 · ⏳ 예정 · 통합 미션 4 · 8 · 12 · 16 · 19 · 23일차

## 일차 노트 구성

![Day 07 대표 차트: 같은 검증셋으로 다시 잰 두 모델의 mAP50](02-sil-hil/day07-hil-sdg/assets/compare_same_val.svg)

일차 노트(`dayNN-<주제>/README.md`)는 위에서 아래로 이렇게 읽힙니다. [Day 07](02-sil-hil/day07-hil-sdg/) 이 가장 잘 정리된 예시입니다.

1. **오늘의 질문** — 이 날 풀려는 물음 한 줄
2. **한눈에** — 핵심 숫자 카드 3개와 대표 차트, 오늘의 함정 하나
3. **한 장 요약** — 강의 흐름을 다이어그램 하나로
4. **강의 내용** — 절마다 개념 → 실습 명령 → 결과
5. **내 실습** — 강의에서 한 걸음 더 나간 것과 직접 잰 숫자 (✅ 날짜)
6. **어디에 쓰나** — 실제 로봇 · 현장에서의 응용
7. **실습 코드 · 자습 · 다음 일차** 링크

## 자습 — 산업 예제로 다시 풀기

수업 다음 날, 같은 일차 폴더의 `practice/` 에서 현장에서 부딪힐 상황으로 다시 풀어 봅니다. 방법은 [PRACTICE.md](PRACTICE.md) 에 있습니다.

| 일차 | 🔧 풀이 예제 | 📝 자습 과제 |
|:---:|---|---|
| [06](02-sil-hil/day06-isaac-ros-segmentation/practice/) | 안전 감속 노드 고도화 | rosbag 회귀 테스트 · 화면 영역별 감속 |
| [07](02-sil-hil/day07-hil-sdg/practice/) | 누수 없는 데이터셋 · 모델 카드 · 배포 지연 예산 | 오탐 줄이기 SDG · 실제 조건 지연 · FP16/INT8 |
| [09](03-sim-interfaces/day09-ros2-sensors-teleop/practice/) | 데드맨 키보드 텔레옵 · `TwistStamped` 필터 | 받는 쪽 워치독 |
| [10](03-sim-interfaces/day10-nav2-sil-testing/practice/) | 14-5 챌린지 ①~⑦ 풀이 (42/42 PASS) | carter2 각도 일반화 · 실패 검증 · 우선순위 규칙 |

## 일차를 관통하는 흐름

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

## 저장소 구조

```text
nvidia-dli-robotics/
├── README.md                     # 지금 이 페이지 (지도 · 진도)
├── curriculum.yaml               # 지도 데이터: 모듈 · 일차 · 먼저 들으면 좋은 일차
├── 01-robotics-foundations/      # DLI 1 (1~4일차)
│   ├── README.md                 # 모듈 요약 · 통합 미션
│   └── dayNN-<주제>/
│       ├── README.md             # 일차 노트
│       ├── assets/               # 차트 (charts.json → SVG)
│       ├── code/                 # 내 실습 코드
│       ├── lab/index.html        # 만져 보는 실험실
│       └── practice/             # 자습 — 산업 예제
├── 02-sil-hil/                   # DLI 2 (5~8일차)
├── 03-sim-interfaces/            # DLI 3 (9~11일차)
├── 04-robot-learning/           # DLI 4 (12~15일차)
├── 05-digital-twin/             # DLI 5 · 6 (16일차~)
├── bonus/                        # 번외편 (G1 · Pinky Pro, rl_shortcut)
├── glossary/                     # ROS 2 · 로봇 용어, DLI 시험 · 퀴즈 대비
├── troubleshooting/              # 오래 막혔던 문제와 해결
├── setup/                        # 실습 환경 · 코드 실행 방법
└── tools/                        # 사이트 · 지도 · 차트 만드는 스크립트
```

## 사이트를 내 컴퓨터에서 보기

```bash
pip install mkdocs-material mkdocs-callouts
python3 tools/build_site.py serve     # http://127.0.0.1:8000
```

`main` 에 올리면 GitHub Actions 가 같은 사이트를 [GitHub Pages](https://jacksimuse.github.io/nvidia-dli-robotics/) 로 배포합니다.

## 함께 보기

- 용어집: [📗 ROS 2 · 로봇 용어](glossary/ros2-robotics.md) · [📕 DLI 시험 · 퀴즈 대비](glossary/dli-exam.md)
- 실습 환경 · 실행 방법: [setup/](setup/README.md)
- 문제 해결: [TS-001 컨테이너 ↔ 호스트 ROS 2 통신](troubleshooting/TS-001_container-fastdds-shm.md)
