# 🧭 ROS 2 · 로보틱스 기초 4주 단기 압축 로드맵

[← 용어집 목차](README.md) · [ROS 2 · 로봇 용어](ros2-robotics.md) · [전체 로드맵](../README.md)

> **목적** — Isaac Sim · Nav2 · MoveIt 2 · cuMotion 등 시뮬레이션·가속 도구를 실행하는 수준을 넘어, **로보틱스 자체의 핵심 원리(좌표변환·기구학·제어·상태추정·모션플래닝)**와 **ROS 2(Robot Operating System 2) 내부 아키텍처**를 4주 안에 압축 정리하기 위한 병행 학습 로드맵.
> **깊이 기준** — 손으로 긴 수식을 유도하기보다, **실습 중 문제가 생겼을 때 원인을 짚고 파라미터를 설계할 수 있는 수준의 직관과 검산 능력**을 목표로 한다(하루 1~1.5시간).

## 전체 흐름 한눈에

```mermaid
flowchart LR
    W1["1주차<br/>3D 좌표변환 SE(3) · 쿼터니언<br/>ROS 2 통신 · DDS · QoS · /clock"] --> W2["2주차<br/>기구학 FK/IK · 야코비안<br/>tf2 트리 · URDF · Executor"]
    W2 --> W3["3주차<br/>PID · 궤적 생성 · 동역학 기초<br/>ros2_control · Lifecycle · Composition"]
    W3 --> W4["4주차<br/>EKF · AMCL · C-space · 모션플래닝<br/>Nav2 · MoveIt 2 · rosbag2 디버깅"]
```

## 1. 꼭 잡아야 할 핵심 개념 리스트

### 로보틱스 자체 핵심 개념 (5대 영역)

| 영역 | 핵심 키워드 | 모르면 실무에서 막히는 순간 |
|---|---|---|
| **1. 3D 공간 · 좌표 변환** | 회전행렬 $SO(3)$, 동차변환 $SE(3)$, 오일러각(짐벌락) vs 쿼터니언(Quaternion), 프레임 체인($T_A^C = T_A^B T_B^C$) | `grasp_pose` 방향이 뒤집히거나 카메라↔로봇 베이스 좌표가 어긋날 때 |
| **2. 기구학 (Kinematics)** | 자유도(DoF, Degrees of Freedom), FK(Forward Kinematics, 정기구학), IK(Inverse Kinematics, 역기구학), 야코비안(Jacobian, $J$), 특이점(Singularity) | 로봇팔이 목표에 닿지 못하거나(`error_code=-31`), 특정 자세에서 관절이 급회전할 때 |
| **3. 제어 · 동역학 기초** | PID(Proportional-Integral-Derivative) 제어(튜닝·포화·와인드업), 궤적 생성(속도·가속도·저크 제한), 동역학($M(q)\ddot{q}+C(q,\dot{q})\dot{q}+g(q)=\tau$), 중력 보상·임피던스 제어 개념 | 그리퍼·팔이 진동하거나 목표 지점을 지나쳐 흔들릴 때(오버슈트) |
| **4. 상태 추정 · SLAM** | 오도메트리(Odometry) 드리프트, 베이즈 필터, EKF(Extended Kalman Filter, 확장 칼만 필터), AMCL(Adaptive Monte Carlo Localization, 파티클 필터), 점유 격자 지도(Occupancy Grid) | 바퀴 슬립이나 라이다 타임스탬프 지연으로 로봇 위치가 튈 때([TS-004](../troubleshooting/TS-004_lidar-clock-amcl-goal-rejected.md)) |
| **5. 모션 플래닝** | C-space(Configuration Space, 형상 공간), 충돌 검사, 샘플링 기반(RRT*/PRM, OMPL) vs 최적화 기반(CHOMP/TrajOpt/cuMotion), Costmap | 물체를 집은 뒤 놓기 경로 계획이 급격히 느려지거나 실패할 때 |

### ROS 2 (Jazzy) 핵심 아키텍처 (5대 영역)

| 영역 | 핵심 키워드 | 모르면 실무에서 막히는 순간 |
|---|---|---|
| **1. 통신 · DDS · QoS** | Topic / Service / Action 구분, DDS(Data Distribution Service), QoS(Quality of Service: Reliability · Durability · History), SHM(Shared Memory) · `ROS_DOMAIN_ID` | 토픽은 보이는데 메시지가 안 오거나([TS-001](../troubleshooting/TS-001_container-fastdds-shm.md)), 센서·제어 지연이 튈 때 |
| **2. 시간 · 좌표 트리 (`tf2`)** | `/clock` · `use_sim_time`, `tf2` 트리(`map → odom → base_link → ...`), Static vs Dynamic TF, 타임스탬프 보간 | 시뮬레이터와 ROS 2 시계가 어긋나거나([TS-004](../troubleshooting/TS-004_lidar-clock-amcl-goal-rejected.md)), TF 조회가 실패할 때 |
| **3. 실행 모델 · 노드 수명** | Executor(Single/MultiThreaded), CallbackGroup(MutuallyExclusive / Reentrant), Lifecycle Node, Composable Node(Zero-copy IPC · NITROS 원리) | 액션 콜백 내부에서 서비스 호출하다 데드락에 걸리거나, 고해상도 영상 복사로 CPU 부하가 급증할 때 |
| **4. 하드웨어 추상화** | URDF(Unified Robot Description Format) / Xacro(Visual · Collision · Inertial), `robot_state_publisher`, `ros2_control`(`HardwareInterface` · `controller_manager`) | 시뮬레이터에서 검증한 제어 코드를 실제 로봇 하드웨어로 옮길 때 |
| **5. 통합 · 디버깅 도구** | Python Launch, Parameters YAML, `rosbag2`(MCAP), `rqt_graph`, `tf2_tools view_frames`, Foxglove / PlotJuggler | 노드가 10개 이상 떴을 때 데이터 단절 지점을 5분 안에 찾아야 할 때 |

## 2. 엄선된 추천 학습 자료

### 로보틱스 원리

| 자료 | 특징 | 단기 학습 발췌 범위 |
|---|---|---|
| **Modern Robotics** (Kevin Lynch & Frank Park) | 공식 PDF 무료 + YouTube/Coursera 5~10분 짧은 강의 | **2~6장**(좌표변환·FK·야코비안·IK·동역학 개요) + **9~10장**(궤적·모션 플래닝) |
| **Cyrill Stachniss YouTube (*Mobile Robotics / SLAM*)** | 무료 강의 · 확률 로보틱스 직관 설명 최강 | Bayes Filter · EKF · Particle Filter(AMCL) · Occupancy Grid Mapping |
| **Robotics, Vision and Control** (Peter Corke) | 그림·Python(`spatialmath`, `roboticstoolbox`) 기반 직관 보강 | 수식이 막히는 절만 보조 레퍼런스로 참조 |

### ROS 2 (Jazzy 기준)

| 자료 | 특징 | 단기 학습 발췌 범위 |
|---|---|---|
| **ROS 2 Jazzy 공식 튜토리얼** (`docs.ros.org/en/jazzy/Tutorials.html`) | Jazzy 표준 API · 가장 정확한 1차 문서 | Beginner(CLI · Client Libraries) → Intermediate(`tf2` · URDF · Launch · Actions · Composition) |
| **`ros2_control` · Nav2 · MoveIt 2 공식 Concepts 문서** | 아키텍처·데이터 흐름 중심 (`control.ros.org`, `docs.nav2.org`, `moveit.picknik.ai`) | 튜토리얼 코드보다 **Concepts** 페이지 먼저 1회독 |
| **표윤석 *ROS 2로 시작하는 로봇 프로그래밍*** (오로카) | 한국어 입문·레퍼런스 | Topic/Service/Action/QoS/Parameter/Lifecycle 빠른 복습 |

## 3. 4주 단기 압축 로드맵 (주차별 체크리스트)

> **학습 방식**: 매일 개념 30분 + 이미 구축된 Isaac Sim / ROS 2 환경에서 직접 확인 30~60분.

### 1주차: 3D 좌표 변환 · ROS 2 통신과 시간

- **로보틱스**: *Modern Robotics* 2~3장 — 회전행렬 $SO(3)$, 동차변환 $SE(3)$, 쿼터니언, 변환 행렬 곱셈 순서(고정축 vs 이동축)
- **ROS 2**: 공식 Beginner 튜토리얼 + DDS QoS 조합표(센서 `Best Effort` vs 제어/지도 `Reliable · Transient Local`) + `/clock`과 `use_sim_time`
- **직접 확인 체크리스트**:
  - [ ] Python(`numpy`/`scipy`)으로 $T_{\text{base}}^{\text{object}} \cdot T_{\text{object}}^{\text{gripper}}$를 직접 계산해 [Day 11](../03-sim-interfaces/day11-isaac-manipulation/README.md) `grasp_pose.py` 출력과 소수점 3자리까지 일치 확인
  - [ ] `ros2 topic info -v`로 Isaac Sim 카메라·라이다·`/tf_static`의 QoS 정책 직접 비교

### 2주차: 기구학(FK/IK/Jacobian) · `tf2` · URDF · Executor

- **로보틱스**: *Modern Robotics* 4~6장 — 정기구학(FK), 야코비안($\dot{x} = J(q)\dot{q}$, $\tau = J^T F$), 수치 역기구학(IK)과 다중 해·특이점
- **ROS 2**: `tf2` 트리(`ros2 run tf2_tools view_frames`), URDF/Xacro(Visual vs Collision vs Inertial 차이), Single/MultiThreadedExecutor & CallbackGroup
- **직접 확인 체크리스트**:
  - [ ] UR10e + Robotiq 2F-140 장면에서 `view_frames`로 전체 TF 트리를 뽑고 `base_link → robotiq_base_link` 체인 확인
  - [ ] [Day 11](../03-sim-interfaces/day11-isaac-manipulation/README.md) `move_to_pose.py --xyz 1.5 0 0.5` 실패(`error_code=-31`)를 UR10e 작업공간(Reach 약 1.3 m) 관점에서 정리

### 3주차: 제어 · 궤적 생성 · `ros2_control` · Lifecycle · Composition

- **로보틱스**: PID 제어(P/I/D 역할, 오버슈트, 와인드업 방지), 3차/5차 다항식 궤적 & 사다리꼴 속도 프로파일, 동역학 3항(관성·코리올리·중력) 직관
- **ROS 2**: `ros2_control`(`HardwareInterface` ↔ `controller_manager` ↔ `joint_trajectory_controller`), Lifecycle Node 상태 전이(`unconfigured → inactive → active`), Composable Node(Zero-copy IPC · [NITROS 정리](docker-isaac-ros.md) 연계)
- **직접 확인 체크리스트**:
  - [ ] `arm_driver.launch.py` 구성을 분석해 `isaac_sim_joint_parser` ↔ `ros2_control` ↔ `move_group` 데이터 흐름도 작성
  - [ ] `ros2 control list_controllers`와 `list_hardware_interfaces`로 실제 컨트롤러·인터페이스 상태 확인

### 4주차: 상태 추정(EKF/AMCL) · 모션 플래닝(Nav2 · MoveIt 2 · cuMotion)

- **로보틱스**: Cyrill Stachniss 강의(Bayes Filter · EKF · Particle Filter/AMCL · Occupancy Grid), C-space 개념, 샘플링 기반(RRT*/OMPL) vs 최적화 기반(cuMotion) 플래너 차이
- **ROS 2**: Nav2 전체 파이프라인(Costmap · Planner · Controller MPPI · Behavior Tree), MoveIt 2 `PlanningScene` & `AttachObject`, `rosbag2`(MCAP) · Foxglove/PlotJuggler 프로파일링
- **직접 확인 체크리스트**:
  - [ ] [Day 10](../03-sim-interfaces/day10-nav2-sil-testing/README.md) AMCL([TS-004](../troubleshooting/TS-004_lidar-clock-amcl-goal-rejected.md))과 [Day 11](../03-sim-interfaces/day11-isaac-manipulation/README.md) `Fallback object attached`가 각각 **상태 추정**과 **C-space 충돌체 확장**에서 하는 역할을 1페이지로 정리
  - [ ] `rosbag2`로 `/isaac_joint_states`와 `/isaac_joint_commands`를 녹화해 목표 vs 실제 관절 추종 오차를 그래프로 확인
