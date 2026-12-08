# 🧭 ROS 2 · 로보틱스 기초 4주 단기 압축 로드맵

[← 용어집 목차](README.md) · [ROS 2 · 로봇 용어](ros2-robotics.md) · [전체 로드맵](../README.md)

> **목적** — Isaac Sim · Nav2 · MoveIt 2 · cuMotion을 실행하는 수준을 넘어, **로봇 안에서 각 개념이 어디에 붙는지 그림으로 이해하고** 4주(하루 1~1.5시간) 안에 핵심 원리를 압축 정리하는 로드맵.
> **깊이 기준** — 복잡한 수식 유도보다 **"왜 이렇게 동작하고, 안 될 때 어디를 봐야 하는지"** 바로 짚을 수 있는 직관 + 직접 검산 수준을 목표로 한다.

## 1. 로봇 한 대가 움직이는 전체 그림

로봇을 사람 몸에 비유하면 4주 동안 배울 내용이 한눈에 들어온다.

- **뼈대 (1주차)**: 3D 좌표계($SE(3)$ · 쿼터니언)와 ROS 2(Robot Operating System 2) 통신 도로(Topic · Service · Action · QoS · `/clock`)
- **몸통 (2주차)**: 관절 각도 ↔ 손끝 위치를 계산하는 기구학(FK/IK · 야코비안)과 부위별 좌표 트리(`tf2` · URDF)
- **근육 (3주차)**: 모터를 부드럽게 돌리는 제어(PID · 궤적 · 동역학)와 시뮬↔실기 교체 인터페이스(`ros2_control`)
- **두뇌 (4주차)**: 내 위치를 찾는 상태 추정(EKF · AMCL)과 장애물을 피하는 경로 계획(C-space · Nav2 · cuMotion)

![로봇 한 대가 움직이는 전체 구조 — 4주 개념 매핑](assets/robotics_big_picture.svg)

## 2. 4주 단기 압축 로드맵 한눈에

각 주차마다 **[쉬운 질문] → [로보틱스 원리 + ROS 2 도구] → [이미 해본 DLI 실습 검산]** 순서로 연결한다.

![ROS 2 · 로보틱스 4주 단기 압축 로드맵 카드](assets/roadmap_4week_visual.svg)

## 3. 가장 헷갈리는 핵심 원리 4컷 도식

글로 읽으면 어렵지만, 아래 4컷만 머리에 넣으면 4주 전체의 80%가 연결된다.

![주차별 핵심 원리 4컷 도식](assets/robotics_core_4cuts.svg)

## 4. 주차별 핵심 요약 · 체크리스트

### 1주차: 뼈대 — 3D 좌표 변환과 ROS 2 통신

- **쉬운 한 줄**: *"물체가 어디에 어떤 각도로 있고(`SE(3)` · 쿼터니언), 노드끼리 어떤 규칙(`QoS` · `/clock`)으로 주고받나?"*
- **핵심 개념**: 회전행렬 $SO(3)$ · 동차변환 $SE(3)$ · 쿼터니언(짐벌락 회피) · Topic / Service / Action · DDS(Data Distribution Service) & QoS(Quality of Service) · `/clock`
- **직접 확인 미션**:
  - [ ] Python으로 $T_{\text{base}}^{\text{object}} \cdot T_{\text{object}}^{\text{gripper}}$를 직접 곱해 [Day 11](../03-sim-interfaces/day11-isaac-manipulation/README.md) `grasp_pose.py` 출력과 소수점 3자리 일치 확인
  - [ ] `ros2 topic info -v`로 카메라·라이다(`Best Effort`) vs `/tf_static`(`Transient Local`) QoS 비교

### 2주차: 몸통 — 기구학(FK/IK/야코비안)과 `tf2` · URDF

- **쉬운 한 줄**: *"손끝을 저기 놓으려면 관절 6개를 몇 도씩 꺾어야 하고(`IK`), 로봇 부위들이 어떻게 이어져 있나(`tf2` · URDF)?"*
- **핵심 개념**: 자유도(DoF, Degrees of Freedom) · FK(Forward Kinematics, 정기구학) · IK(Inverse Kinematics, 역기구학) · 야코비안(Jacobian, 속도·힘 변환) · 특이점(Singularity) · URDF(Visual / Collision / Inertial) · Executor & CallbackGroup
- **직접 확인 미션**:
  - [ ] UR10e + 2F-140 장면에서 `ros2 run tf2_tools view_frames`로 전체 TF 트리 생성 → `base_link → robotiq_base_link` 체인 확인
  - [ ] [Day 11](../03-sim-interfaces/day11-isaac-manipulation/README.md) `move_to_pose.py --xyz 1.5 0 0.5` 실패(`error_code=-31`)를 작업공간(Reach 약 1.3 m) 관점에서 정리

### 3주차: 근육 — PID 제어 · 궤적과 `ros2_control`

- **쉬운 한 줄**: *"목표 각도까지 떨리지 않고 부드럽게 움직이고(`PID` · 궤적), 시뮬레이터 코드를 실기 로봇으로 그대로 옮기려면(`ros2_control`)?"*
- **핵심 개념**: PID(Proportional-Integral-Derivative) 제어(P 힘 · I 오차 보정 · D 브레이크) · 궤적(속도·가속도·저크 제한) · 동역학 3항(관성·코리올리·중력) · `ros2_control`(`HardwareInterface` · `controller_manager`) · Lifecycle Node · Composable Node(Zero-copy IPC · [NITROS 정리](docker-isaac-ros.md))
- **직접 확인 미션**:
  - [ ] `arm_driver.launch.py`를 열어 `isaac_sim_joint_parser` ↔ `ros2_control` ↔ `move_group` 데이터 흐름도 작성
  - [ ] `ros2 control list_controllers` · `list_hardware_interfaces`로 실행 중인 컨트롤러 상태 확인

### 4주차: 두뇌 — 상태 추정(EKF/AMCL)과 모션 플래닝(Nav2 · cuMotion)

- **쉬운 한 줄**: *"바퀴가 미끄러져도 내 진짜 위치를 알고(`EKF` · `AMCL`), 장애물과 쥔 물체까지 피해 목표까지 가는 길 짜기(`C-space` · `Nav2` · `cuMotion`)"*
- **핵심 개념**: 오도메트리 드리프트 · EKF(Extended Kalman Filter, 확장 칼만 필터) · AMCL(Adaptive Monte Carlo Localization, 파티클 필터) · C-space(Configuration Space, 형상 공간) · 샘플링 기반(RRT*/OMPL) vs 최적화 기반(cuMotion) · `rosbag2`(MCAP) & Foxglove/PlotJuggler
- **직접 확인 미션**:
  - [ ] [Day 10](../03-sim-interfaces/day10-nav2-sil-testing/README.md) AMCL([TS-004](../troubleshooting/TS-004_lidar-clock-amcl-goal-rejected.md))과 [Day 11](../03-sim-interfaces/day11-isaac-manipulation/README.md) `Fallback object attached`가 각각 **상태 추정**과 **C-space 충돌체 확장**에서 하는 역할을 1페이지로 정리
  - [ ] `rosbag2`로 `/isaac_joint_states`와 `/isaac_joint_commands`를 녹화해 목표 vs 실제 관절 추종 오차 확인

## 5. 엄선된 추천 학습 자료 (필요한 장만 발췌)

| 구분 | 추천 자료 | 단기 학습에서 볼 범위 |
|---|---|---|
| **로보틱스 원리** | **Modern Robotics** (Kevin Lynch & Frank Park · 무료 PDF/YouTube) | **2~6장**(좌표변환·FK·야코비안·IK·동역학) + **9~10장**(궤적·플래닝) |
| **상태 추정 · SLAM** | **Cyrill Stachniss YouTube** (*Mobile Robotics / SLAM* · 무료) | Bayes Filter · EKF · Particle Filter(AMCL) · Occupancy Grid |
| **보조 직관** | **Robotics, Vision and Control** (Peter Corke) | 수식이 막힐 때 그림·Python 직관 확인용 |
| **ROS 2 공식** | **ROS 2 Jazzy Tutorials** (`docs.ros.org/en/jazzy/Tutorials.html`) | Beginner → Intermediate (`tf2` · URDF · Launch · Actions · Composition) |
| **제어 · 플래닝 공식** | **`ros2_control` · Nav2 · MoveIt 2 Concepts 문서** | 튜토리얼 코드보다 **Concepts** 아키텍처 페이지 먼저 1회독 |
| **한국어 빠른 복습** | **표윤석 *ROS 2로 시작하는 로봇 프로그래밍*** (오로카) | Topic · Service · Action · QoS · Parameter · Lifecycle 빠른 복습 |
