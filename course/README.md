# 📘 NVIDIA DLI 로보틱스 과정 — 수업 정리

> PinkLAB 이 NVIDIA DLI(Deep Learning Institute) 과정을 **Isaac Sim 5.1 · ROS 2 Jazzy · Ubuntu 24.04** 로 옮겨 진행하는 30일 과정의 수업 노트입니다.
> 강의 원본(PDF · 슬라이드)은 저작권이 PinkLAB 에 있어 올리지 않고, **핵심 요약 + 내가 실습·확장한 내용**만 정리합니다.

## 🗺️ 30일 로드맵 한눈에

```mermaid
flowchart LR
    A["DLI 1<br/>Robotics Foundations<br/>1~4일차"] --> B["DLI 2<br/>SIL · HIL 검증<br/>5~7일차"]
    B --> C["DLI 3<br/>로봇 학습<br/>(강화학습)"]
    C --> D["DLI 4<br/>ROS 2 가속<br/>(Isaac ROS)"]
    D --> E["DLI 5 · 6<br/>디지털 트윈"]
    E --> F["DLI 7 · 8<br/>종합 · 인증"]
    style A fill:#76b900,color:#fff
    style B fill:#76b900,color:#fff
```

**로봇을 시뮬레이터에 넣고 → 검증하고 → 학습시키고 → ROS 2 로 가속하고 → 디지털 트윈으로 묶은 뒤 → 종합 · 인증**
(2026-11-23 ~ 2027-01-05, 하루 8시간 · 30 훈련일 · 목표 자격증: NVIDIA-Certified Professional: OpenUSD Development)

## 📅 일차별 노트

| 일차 | 주제 | 한 줄 요약 | 내가 만든 것 |
|:---:|---|---|---|
| [**Day 01**](day01.md) | 자율로봇 전체 그림 | 센싱 → 인지 → 위치추정 → 계획 → 제어. 차동구동 · PID · A* 를 Python 으로 | 강의 실습 실행 |
| [**Day 02**](day02.md) | 첫 로봇 만들기 | 기본 도형으로 2륜 로봇 조립 → OmniGraph 키보드 조종 → 라이다 · 카메라를 ROS 2 로 | 🌕 달 탐사 로버 게임 |
| [**Day 03**](day03.md) | 로봇 에셋 가져오기 | URDF → Isaac Sim 에셋, ROS 2 로 센서 데이터 내보내기 | 🏁 S자 코스 자율주행 + 랩 타이머 |
| [**Day 04**](day04.md) | 통합 미션 | 로봇 + 물체 + 카메라 장면 조립 | 🦾 UR10e 머그컵 픽앤플레이스 |
| [**Day 05**](day05.md) | SIL · HIL 개념 · ROS 2 구동 | `/cmd_vel` → OmniGraph → 바퀴. Python 스크립팅 | ⚙️ Action Graph 를 코드로 재생성 |
| [**Day 06**](day06.md) | Isaac ROS 영상 분할 | 카메라 → UNet(TensorRT) → 사람 마스크 | 🚶 사람 수 → 속도 제어 노드 |

## 🧵 일차를 관통하는 흐름

같은 개념이 일차마다 모양을 바꿔 다시 나옵니다. 이 줄기를 잡으면 과정 전체가 하나로 이어집니다.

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
| 차동구동 기구학 (`r`, `L`) | Day 01 `diff_drive.py` | Day 02 Differential Controller · Day 05 `wheelRadius=0.14`, `wheelDistance=0.413` |
| 속도 명령 `Twist` (`linear.x`, `angular.z`) | Day 02 키보드 조종 | Day 03 자율주행 · Day 05 `/cmd_vel` · Day 06 속도 제어 |
| sim time (`/clock`, `use_sim_time`) | Day 01 토픽 확인 | Day 03 랩 타이머 · Day 06 지연 측정 |
| OmniGraph (Action Graph) | Day 02 키보드 조종 | Day 02 L4 라이다 · 카메라 · Day 05 ROS 2 구동 |
| ROS 2 ↔ Isaac Sim 브리지 | Day 01 Nav2 데모 | 모든 일차 |

## 🛠️ 실습 환경

| 항목 | 값 |
|---|---|
| 장비 | ASUS ROG STRIX G16 (Ubuntu 24.04 · Windows 멀티부팅), RTX 5070 급, 드라이버 580+ |
| 시뮬레이터 | Isaac Sim 5.1 · Isaac Lab 2.3.2 |
| ROS 2 | Jazzy (`ROS_DOMAIN_ID` = 좌석 번호, 강의장 PC 끼리 토픽 섞임 방지) |
| Isaac ROS | 4.0 (Docker 개발 컨테이너) |
| 작업 폴더 | `~/nvidia_dli` (`work/` = 내 작업, `dayNN/labs/` = 강사 배포) |

## 📂 관련 자료

- 실습 코드: [`projects/nvidia-dli-course/src/`](../projects/nvidia-dli-course/src/) (일차별 폴더)
- 문제 해결: [TS-001 컨테이너 ↔ 호스트 ROS 2 통신](../troubleshooting/TS-001_container-fastdds-shm.md)
- 작업 로그: [`logs/`](../logs/)

> **표시 규칙** ✅ 직접 실행해서 확인 · ⚠️ 코드만 작성했거나 아직 확인 못 함
