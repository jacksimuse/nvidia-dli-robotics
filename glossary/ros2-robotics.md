# 📗 ROS 2 · 로봇 용어집

[← 용어집 목차](README.md) · [DLI 시험 대비 →](dli-exam.md)

> 수업을 따라가는 데 필요한 ROS 2 · 로봇 · 시뮬레이션 용어를 **분야별**로 모았습니다.
> **처음** 칸은 수업에서 처음 나온 일차입니다 (→ [수업 노트](../README.md)). 새 용어가 나오면 해당 표에 한 줄씩 추가합니다.

## 🗺️ 용어 지도

```mermaid
flowchart TB
    subgraph ROS["ROS 2 — 로봇 소프트웨어끼리 대화하는 방법"]
        N["노드"] -->|"발행"| T["토픽"] -->|"구독"| N2["노드"]
        N -.->|"요청/응답"| SV["서비스"]
        N -.->|"긴 작업 + 피드백"| AC["액션"]
    end
    subgraph SIM["시뮬레이션 — Isaac Sim"]
        USD["USD 장면"] --> PH["PhysX 물리"]
        OG["OmniGraph"] -->|"ROS 2 브리지"| T
    end
    subgraph AUTO["자율 — 무엇을 계산하나"]
        SE["센싱"] --> PE["인지"] --> LO["위치추정"] --> PL["계획"] --> CO["제어"]
    end
    T --> AUTO
```

---

## 1. ROS 2 기본 구조

| 용어 | 뜻 | 예 · 명령 | 처음 |
|---|---|---|:---:|
| **ROS 2** (Robot Operating System 2) | 로봇 앱을 만드는 오픈소스 라이브러리 · 도구 모음. 이름과 달리 OS 가 아닌 **미들웨어** | 이 과정은 Jazzy | 01 |
| 배포판 (Distribution) | ROS 2 버전 이름. 우분투 버전과 짝 | Humble(22.04) · **Jazzy(24.04)** | 01 |
| **노드** (Node) | 일 하나를 맡은 프로그램 | `teleop_twist_keyboard`, Isaac Sim 브리지 | 02 |
| **토픽** (Topic) | 노드끼리 메시지를 주고받는 **이름 붙은 통로**. 1 : N 방송 | `/cmd_vel`, `/scan` | 01 |
| **메시지** (Message) | 토픽으로 오가는 데이터 형식 | `geometry_msgs/Twist` | 02 |
| 발행 / 구독 (Publish / Subscribe) | 보내는 쪽 / 받는 쪽. 서로를 몰라도 됨 | teleop 이 발행, Isaac Sim 이 구독 | 02 |
| 서비스 (Service) | 요청 → 응답 한 번. 짧은 작업 | 파라미터 설정, 지도 저장 | — |
| 액션 (Action) | 긴 작업 + 중간 피드백 + 취소 가능 | Nav2 `NavigateToPose` | 01 |
| 파라미터 (Parameter) | 노드의 설정값. 실행 중에도 바꿀 수 있음 | `-p use_sim_time:=true` | 06 |
| 패키지 (Package) | 노드 · launch · 설정을 묶은 배포 단위 | `carter_navigation` | 01 |
| 워크스페이스 (Workspace) | 패키지를 모아 빌드하는 폴더 (`src/` → `install/`) | `IsaacSim-ros_workspaces/jazzy_ws` | 01 |
| `source ... setup.bash` | 이 터미널에 ROS 2 환경을 불러옴. **새 터미널마다** | `source /opt/ros/jazzy/setup.bash` | 01 |
| 컴포넌트 · 컴포넌트 컨테이너 | 여러 노드를 한 프로세스에 넣어 복사 없이 통신 | `component_container_mt` (Isaac ROS) | 06 |

## 2. 통신 아래층 — DDS

| 용어 | 뜻 | 메모 | 처음 |
|---|---|---|:---:|
| **DDS** (Data Distribution Service) | ROS 2 가 실제로 메시지를 나르는 통신 표준 | 노드를 자동으로 서로 찾음 (discovery) | 06 |
| RMW (ROS Middleware) | ROS 2 ↔ DDS 구현을 잇는 층 | `RMW_IMPLEMENTATION=rmw_fastrtps_cpp` | 06 |
| FastDDS (Fast-RTPS) | Jazzy 기본 DDS 구현 | 같은 PC 면 **공유메모리(SHM)** 우선 → [TS-001](../troubleshooting/TS-001_container-fastdds-shm.md) | 06 |
| **`ROS_DOMAIN_ID`** | 같은 번호끼리만 서로 보임 (0~101 권장) | 강의장: 좌석 번호, Day 07: 짝과 같은 번호 | 02 |
| QoS (Quality of Service) | 신뢰성 · 보관 개수 · 지속성 등 통신 약속 | 발행 · 구독 QoS 가 안 맞으면 연결 안 됨 | 03 |
| Reliable / Best effort | 재전송 보장 / 빠르지만 손실 허용 | 센서 데이터는 보통 Best effort | 03 |
| Transient local | 늦게 들어온 구독자에게도 마지막 메시지 전달 | 지도 · 코스 마커 | 03 |

## 3. 도구 (CLI · 시각화 · 기록)

| 명령 · 도구 | 하는 일 | 처음 |
|---|---|:---:|
| `ros2 topic list / echo / hz / info` | 토픽 목록 · 내용 · 주기 · 발행자/구독자 수 | 01 |
| `ros2 topic pub [--once]` | 터미널에서 메시지 발행 (`--once` 로 한 번만) | 05 |
| `ros2 node list` · `ros2 run` · `ros2 launch` | 노드 목록 · 노드 하나 실행 · launch 파일로 여러 개 실행 | 01 |
| `--no-daemon` | 데몬 캐시 말고 직접 확인 (캐시는 옛 토픽을 보여 줄 수 있음) | 06 |
| **RViz2** | 센서 · TF · 마커를 3D 로 보는 시각화 도구. **Fixed Frame** 기준으로 그림 | 02 |
| rqt · `rqt_image_view` | 플러그인형 GUI 도구 · 영상 토픽 보기 | 06 |
| **rosbag** (`ros2 bag record / play`) | 토픽을 녹화 · 재생. 같은 입력으로 반복 시험 | 06 |
| `ros2 bag play --clock` | 녹화 시각으로 `/clock` 도 재생 → sim time 노드와 시간 맞춤 | 06 |
| colcon | ROS 2 워크스페이스 빌드 도구 (`colcon build`) | 01 |
| `teleop_twist_keyboard` | 키보드 → `/cmd_vel` | 05 |
| `/diagnostics` (`diagnostic_msgs/DiagnosticArray`) | 노드 상태 표준 메시지 — 이름 · level(OK/WARN/ERROR) · 키-값 | 07 |
| `rqt_runtime_monitor` · `rqt_robot_monitor` | `/diagnostics` 를 바로 보기 · 집계기 출력 `/diagnostics_agg` 보기 | 07 |
| `docker update --cpus N` | 떠 있는 컨테이너의 CPU 를 바로 제한 (저사양 흉내, `0` 은 해제 안 됨) | 07 |
| `ros2 service list \| grep -vE 'parameter\|_state\|transition'` | 노드마다 자동으로 생기는 파라미터(6개) · lifecycle(5개) 서비스를 빼고 볼 것만 남김 | 10 |
| `ros2 service list -t` · `ros2 service find <타입>` | 서비스와 타입을 같이 보기 · 이 타입을 쓰는 서비스만 찾기 | 10 |
| `ros2 node info <노드>` | 그 노드의 토픽 · 서비스 · 액션을 한 번에 | 10 |
| `ros2 interface show` | `---` **위가 요청(내가 채움)**, 아래가 응답. 대문자 `=` 는 상수(선택지), 뒤 숫자는 기본값, 들여쓰기는 안에 든 메시지 | 10 |
| `ros2 interface proto <메시지>` · Tab 두 번 | 채울 값의 빈 틀(YAML) 자동 생성 — 값만 고쳐서 `service call` | 10 |

## 4. 좌표 · 시간 · 주요 메시지

| 용어 | 뜻 | 처음 |
|---|---|:---:|
| **TF** (Transform) | 좌표계끼리의 위치 · 방향 관계 트리 (`/tf`, 고정은 `/tf_static`) | 03 |
| frame_id | 이 데이터가 어느 좌표계 기준인지 | 02 |
| `map` · `odom` · `base_link` | 지도 고정 좌표 · 오도메트리 시작점 · 로봇 몸체 | 01 |
| ROS 좌표 약속 (REP 103) | **x = 앞, y = 왼쪽, z = 위**. 회전 + 는 반시계 | 05 |
| **`geometry_msgs/Twist`** | 속도 명령. 차동구동은 `linear.x` [m/s] · `angular.z` [rad/s] 만 | 02 |
| `sensor_msgs/LaserScan` | 2D 라이다 한 바퀴 (각도 범위 · 간격 · 거리 배열) | 02 |
| `sensor_msgs/Image` · `CameraInfo` | 영상 · 카메라 내부 파라미터 | 02 |
| `nav_msgs/Odometry` | 바퀴 등으로 추정한 위치 · 속도 | 01 |
| `rosgraph_msgs/Clock` (`/clock`) | 시뮬레이터 시계 | 01 |
| **sim time** (`use_sim_time:=true`) | 노드가 벽시계 대신 `/clock` 을 따름 | 05 |

## 5. 이동로봇 (AMR) 핵심

| 용어 | 뜻 | 처음 |
|---|---|:---:|
| AMR (Autonomous Mobile Robot) | 스스로 길을 찾는 이동로봇 (예: Nova Carter) | 01 |
| **차동구동** (Differential Drive) | 좌우 바퀴 속도 차로 움직임. `v = r(ωR+ωL)/2`, `ω = r(ωR−ωL)/L` | 01 |
| Skid-steer | 4륜 차동. 바퀴가 옆으로 미끄러지며 회전 → 명령보다 덜 돎 | 02 |
| 정기구학 / 역기구학 | 바퀴 → 로봇 속도 / 로봇 속도 → 바퀴 | 01 |
| **오도메트리** (Odometry) | 바퀴 회전량으로 위치 추정. 오차가 **누적** | 01 |
| SLAM | 지도 만들기 + 위치추정을 동시에 | 01 |
| 점유 격자 지도 (Occupancy Grid) | 칸마다 빈칸/장애물. 해상도 m/px | 01 |
| 부풀리기 (Inflation) · Costmap | 장애물을 로봇 반지름만큼 키워 로봇을 점으로 계획 | 01 |
| 전역 / 지역 계획 | 지도 전체 경로 / 새 장애물 피하며 따라가기 | 01 |
| **A\*** · Dijkstra | 최단 경로 탐색. A* 는 목표까지 직선거리를 더해 더 적게 탐색 | 01 |
| Pure Pursuit | 경로 위 앞쪽 점(lookahead)을 겨누어 조향 | 03 |
| **Nav2** | ROS 2 표준 내비게이션 스택 | 01 |
| 워치독 (Watchdog) | 입력이 끊기면 정지시키는 안전장치 | 06 |
| **AMCL** (Adaptive Monte Carlo Localization) | 지도가 있을 때 위치만 추정하는 파티클 필터. 오도메트리로 파티클을 옮기고 → 라이다로 채점 → 잘 맞는 것만 남김. 결과는 `map → odom` TF 로 냄 (오도메트리 드리프트 보정분) | 10 |
| 파티클 · KLD 샘플링 | 위치 후보 `(x, y, θ)` + 가중치. 불확실하면 파티클을 늘리고 수렴하면 줄임 ("Adaptive") | 10 |
| `initialpose` · 2D Pose Estimate | AMCL 에 "로봇이 여기 있다"고 알려 줌. 안 주면 `map` 프레임이 안 생겨 Nav2 목표가 거절됨 | 10 |
| `z_hit` · `z_rand` (AMCL) | 라이다 측정 모델 가중치 — 스캔이 지도와 맞는 정도 · 무작위 잡음. 스캔을 더 믿으려면 `z_hit` ↑ | 10 |
| lifecycle 노드 · `manage_nodes` | Nav2 노드는 `inactive [2]` → `active [3]` 단계를 거침. `lifecycle_manager_*/manage_nodes` 로 RESET(3) · STARTUP(0) | 10 |
| 네임스페이스 Nav2 | 로봇마다 Nav2 한 벌 (`/carter1/…`), `/tf` 도 `/carter1/tf` 로 나뉨 | 10 |

## 6. 제어 · 로봇팔

| 용어 | 뜻 | 처음 |
|---|---|:---:|
| 피드백 제어 | 측정 → 오차 → 보정을 반복 | 01 |
| **PID** | P = 빠르게 · I = 남은 오차 제거 · D = 넘침 억제 | 01 |
| 오버슈트 · 정착 시간 | 목표를 넘는 양 · 목표 근처에 머물기까지 시간 | 01 |
| Anti-windup | 출력이 한계에 걸린 동안 적분 멈춤 | 01 |
| 시정수 (Time constant) | 명령에 63% 따라가는 데 걸리는 시간 (모터 지연) | 01 |
| 관절 공간 / 작업 공간 | 관절 각도로 계획 / 손끝 위치로 계획 | 04 |
| **IK** (Inverse Kinematics, 역기구학) | 손끝 목표 위치 → 관절 각도 | 04 |
| 엔드이펙터 (End Effector, EE) | 팔 끝 도구 (그리퍼 등) | 04 |
| Lula · RMPflow | Isaac Sim 의 IK · 동작 생성 라이브러리 | 04 |
| MoveIt 2 | ROS 2 표준 로봇팔 동작 계획 | 01 |

## 7. 인지 (Perception) · AI

| 용어 | 뜻 | 처음 |
|---|---|:---:|
| 분류 · 검출 · 분할 | 이미지 1라벨 / 물체마다 상자 / **픽셀마다** 라벨 | 01 |
| 시맨틱 분할 (Semantic Segmentation) | 같은 종류는 같은 값 (사람 = 1). 겹친 사람은 한 덩어리 | 06 |
| U-Net · PeopleSemSegNet | 분할 신경망 구조 · NVIDIA 사람 분할 모델 | 06 |
| ONNX | 프레임워크 공통 모델 파일 형식 | 06 |
| **TensorRT** · `model.plan` | NVIDIA 추론 가속기 · **이 GPU 전용** 엔진 | 06 |
| 센서 융합 (Sensor Fusion) | 여러 센서로 서로 약점 보완 | 01 |
| 파운데이션 모델 · VLM · VLA | 크게 한 번 학습한 모델 · 영상+언어 · 영상+언어 → 행동 | 01 |
| Embodied AI | 몸(센서 · 모터)으로 물리 세계와 상호작용하는 AI | 01 |
| 물체 탐지 (Object Detection) · 2D 바운딩 박스 | 무엇이 어디에 — 물체마다 상자와 클래스 | 07 |
| 미세조정 (Fine-tuning) | 미리 학습된 모델을 내 과제에 맞게 조금 더 학습 (예: COCO 로 학습된 `yolo11n.pt` → 팔레트잭) | 07 |
| **SDG** (Synthetic Data Generation) | 시뮬레이터로 그림과 정답 레이블을 함께 생성 | 07 |
| **도메인 랜덤화** (Domain Randomization) | 물체 · 조명 · 배경 · 질감을 계속 바꿔 본질적인 특징만 배우게 함 | 07 |
| 도메인 갭 (Domain Gap) | 합성으로 배운 모델이 실제에서 떨어지는 차이 — 외관 차이 · 내용 차이 | 07 |
| 방해물 (Distractor) | 레이블 없이 넣은 물체 → "찾는 대상이 아닌 것"을 배우게 함 | 07 |
| YOLO (Ultralytics) | 한 번에 상자 · 클래스를 예측하는 실시간 탐지 모델 (`yolo11n` = 가장 작은 것) | 07 |
| KITTI · YOLO 레이블 형식 | `클래스 ... x1 y1 x2 y2` (픽셀) / `클래스 x중심 y중심 너비 높이` (0~1) | 07 |
| 정밀도 P · 재현율 R | 찾은 것 중 맞은 비율 · 있는 것 중 찾은 비율 | 07 |
| **mAP50 · mAP50-95** | 탐지 대표 점수. 상자가 50% 이상 겹치면 정답 · 50~95% 기준 평균 (더 엄격) | 07 |
| 오탐 (False Positive) · 데이터 누수 | 없는 것을 찾음 · 검증 데이터가 학습에 섞여 점수가 부풀려짐 | 07 |
| **RT-DETR** · SyntheticaDETR | Real-Time Detection Transformer — 트랜스포머 기반 실시간 물체 검출 모델 · 합성 데이터로 학습한 잡기용 모델(`sdetr_grasp`) | 11 |
| **FoundationPose** | RGB-D 영상과 3D 메시로 물체의 6D 자세(위치·회전)를 추정하는 파운데이션 모델 | 11 |

## 8. NVIDIA 로봇 스택

| 용어 | 뜻 | 처음 |
|---|---|:---:|
| **Isaac Sim** | Omniverse 기반 로봇 시뮬레이터 (이 과정 5.1) | 01 |
| Isaac Lab | Isaac Sim 위 강화학습 프레임워크 (2.3.2) | 01 |
| **Isaac ROS** | CUDA 가속 ROS 2 패키지 + AI 모델 (4.0) | 01 |
| **NITROS** | Isaac ROS 노드끼리 GPU 메모리를 복사 없이 전달 (Type adaptation · negotiation) | 01 |
| Jetson | 로봇에 올리는 NVIDIA 컴퓨터 (Orin Nano ~ AGX Orin ~ Thor) | 05 |
| TOPS | 1초에 몇 조 번 연산 — AI 처리량 척도 | 05 |
| Nova Carter | NVIDIA AMR 참조 플랫폼 (실제는 AGX Orin) | 01 |
| Cosmos | NVIDIA 월드 파운데이션 모델 (Transfer · Predict · Reason) | 01 |
| `isaac-ros activate` | Isaac ROS 개발 컨테이너에 들어가기 | 06 |
| **Replicator** (`omni.replicator.core`) | Isaac Sim 합성 데이터 플러그인 — 랜덤화 · 렌더링 · KITTI/COCO 저장 | 07 |
| TAO Toolkit | NVIDIA 의 모델 미세조정 도구 (공식 과정은 DetectNet_v2) | 07 |
| jtop · Isaac ROS Jetson Stats | Jetson 자원을 `/diagnostics` 로 보내는 도구 (이 과정은 `gpu_diag_node.py`, pynvml) | 07 |
| **Isaac for Manipulation** | 물체 검출(RT-DETR) · 6D 자세(FoundationPose) · 잡기(Grasp) · GPU 경로 계획(cuMotion)을 묶은 매니퓰레이션 스택 | 11 |
| **cuMotion** | NVIDIA CUDA 가속 충돌 회피 로봇팔 경로 계획기 — MoveIt 2 플러그인으로 연동 | 11 |

## 9. 시뮬레이션 (Isaac Sim · USD · 물리)

| 용어 | 뜻 | 처음 |
|---|---|:---:|
| **SIL** (Software-in-the-Loop) | 가상 로봇으로 소프트웨어 시험 | 05 |
| **HIL** (Hardware-in-the-Loop) | 환경은 시뮬, 소프트웨어는 실제 로봇 컴퓨터에서 | 05 |
| **OmniGraph** · Action Graph | 노드를 이어 만드는 시각적 프로그래밍. 실행 흐름(Exec) + 데이터 흐름 | 02 |
| On Playback Tick | Play 중 매 프레임 그래프를 실행시키는 트리거 | 02 |
| Differential Controller · Articulation Controller | 속도 → 바퀴 각속도 · 관절에 명령 적용 | 02 |
| ROS 2 Bridge (`isaacsim.ros2.bridge`) | Isaac Sim 이 ROS 2 노드처럼 동작하게 하는 확장 | 01 |
| Render Product | 카메라 → 영상 출력 통로 | 02 |
| Script Editor · standalone | GUI 안에서 Python 실행 · `python.sh` 로 새 앱 실행 | 05 |
| USD API (`pxr`) · Core API (`isaacsim.core.api`) | 저수준 장면 편집 · 고수준 로봇/물체 API | 05 |
| URDF | 링크 + 조인트 XML 로봇 설명 (ROS 표준) | 03 |
| Articulation | 관절로 이어진 강체 묶음 (로봇) | 02 |
| Rigid Body · Collider | 물리로 움직이는 몸체 · 충돌 모양 | 02 |
| Revolute / Fixed / Prismatic Joint | 회전 / 고정 / 직선 관절 | 02 |
| Drive (stiffness · damping) | 관절 모터. 위치 제어 = stiffness, 속도 제어 = damping | 02 |
| Physics Material | 마찰(정지 · 운동) · 반발 계수 | 02 |
| 밀도 기본값 1000 kg/m³ | 질량을 안 넣으면 물 밀도로 계산 → 너무 무거움 | 02 |
| **Simulation Interfaces** (`simulation_interfaces`) | 시뮬레이터를 ROS 2 표준 서비스로 조종: `/spawn_entity` · `/delete_entity` · `/get_entity_state` · `/set_entity_state` · `/set_simulation_state`(0 정지 · 1 재생 · 2 일시정지) · `/step_simulation` · `/simulate_steps`(액션) | 10 |
| Occupancy Map (Isaac Sim) | 장면에서 바로 2D 점유 격자 지도를 만드는 확장. 움직일 물체는 Deactivate 하고 만든다 | 10 |
| `ROS2RtxLidarHelper` · `fullScan` · `resetSimulationTimeOnStop` | RTX 라이다 → ROS 2 발행 노드. 한 바퀴 단위로 보내기 · Stop 때 시각을 0 으로 (꺼지면 `/clock` 과 어긋남, TS-004) | 10 |
| PhysX simulation view (tensors) | 관절 로봇 컨트롤러가 함께 쓰는 물리 텐서 view. 재생 중 관절 로봇을 지우면 무효화 (TS-006) | 10 |
| **Grasp Editor** · `isaac_grasp` YAML | Isaac Sim 에서 물체 기준 그리퍼 상대 자세와 손가락 닫힘(`finger_joint`)을 시험해 YAML 로 내보내는 도구 | 11 |

> USD 자체(Stage · Prim · Layer · Composition)는 시험 범위라 [DLI 시험 대비](dli-exam.md#3-openusd-자격시험-ncp-ousd)에 자세히 정리했습니다.
