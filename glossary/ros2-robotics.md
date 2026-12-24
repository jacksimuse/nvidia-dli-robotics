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

## 10. 로봇 학습 (강화학습 · Sim-to-Real)

| 용어 | 뜻 | 처음 |
|---|---|:---:|
| **강화학습** (RL) · 정책 (policy) | 관측 → 행동을 내는 신경망을 "결과의 점수"(보상)로 고치는 학습. "어떻게"는 알려 주지 않음 | 12 |
| **PPO** (Proximal Policy Optimization) | 여러 환경에서 경험을 모으고(rollout) 정책을 조금씩 고치는 일을 되풀이하는 알고리즘. Actor(정책) + Critic(가치) | 12 |
| Isaac Lab · rsl_rl · skrl | Isaac Sim 위의 로봇 학습 프레임워크 · 그 위에서 쓰는 학습 라이브러리 둘 | 12 |
| **Manager-Based** vs **Direct** | 항(관측 · 보상 · 끝 · 이벤트)을 Cfg 에 나열하면 매니저가 계산 vs 환경 클래스 안에 식을 직접 적음 | 12 |
| decimation | 물리 몇 번마다 정책이 한 번 결정하나 (진자: 700 Hz ÷ 12 = 58.33 Hz) | 13 |
| QDD (Quasi-Direct Drive) · 반사 관성 | 낮은 감속비 구동기. 모터 관성이 관절에 $N^2$ 배로 보임 → 감속비가 작을수록 백드라이브 · 충격에 유리 | 12 |
| 보상 해킹 (reward hacking) | 정책이 보상의 빈틈으로 점수만 올리고 과제는 안 푸는 것 → 과제 평가 기준을 따로 둔다 | 13 |
| **Reality Gap** · Sim-to-Real | 시뮬레이션에서 된 정책이 실물에서 안 되는 차이 · 그 차이를 줄여 옮기는 일 | 13 |
| **Real-to-Sim** · 시스템 식별 | 실물을 재서(자유진동 · 스텝 응답) 시뮬레이션의 값(마찰 · 지연 · 가속)을 맞추는 것 | 14 |
| **Domain Randomization** | 값을 하나로 두지 않고 범위에서 환경마다 뽑아, 정책이 여러 조건을 겪게 함. 넓힐수록 sim 점수는 떨어짐 | 14 |
| 점성 마찰 · 쿨롱 마찰 | 속도에 비례 (봉우리가 같은 비율로 줄어듦) · 방향만 따름 (같은 양씩 줄어듦) | 14 |
| 스텝 응답 | 명령을 계단처럼 바꾸고 출력을 봄 — 평평한 곳 = 지연, 휜 곳 = 가속 한계 | 14 |
| 관측 정규화 | 관측을 학습 때 모은 평균 · 표준편차로 맞춤. 정책을 내보낼 때 함께 담아야 함 | 14 |
| **ONNX** · onnxruntime | 신경망 계산을 학습 프로그램과 떼어 담는 파일 형식 · 그것을 읽어 돌리는 실행기 | 14 |
| Actuator Net | 실제 모터 입력 · 출력 기록으로 학습해 관절 토크를 계산하는 신경망 (ANYmal 의 ANYdrive) | 14 |
| 특권 정보 · Teacher-Student | Critic(또는 Teacher)만 참값을 보고 정책(Student)은 센서 값만 보게 학습 | 14 |
| TF · tree | 부모-자식 좌표계 한 쌍의 관계 · 부모가 하나뿐이라 tree 가 되고 길을 따라 곱해 계산 | 15 |
| `robot_state_publisher` | URDF + `/joint_states` → 모든 TF 를 내는 노드 | 15 |
| Implicit actuator · kp · kv | 물리 엔진 안의 PD drive: $\tau = k_p(q^* - q) - k_v\dot q$ | 15 |
| 중력 보상 | 자세마다 필요한 토크를 물리 스텝마다 더함. PD 만 쓰면 처짐(정상 상태 오차)이 남음 | 15 |
| Reach task · Commands · Curriculum | 손을 목표 자세로 보내는 과제 · 목표를 뽑는 항 · 학습 도중 가중치를 바꾸는 항 | 15 |
| hydra 명령줄 override | `env.rewards.<항>.weight=0.0` 처럼 파일을 고치지 않고 Cfg 값을 바꿈 | 15 |
| 월드 파운데이션 모델 (WFM) · Cosmos 3 Nano | 많은 영상으로 물체의 모습과 움직임을 미리 배운 큰 모델 · 그 가운데 작은 판 | 22 |
| Transfer · 윤곽선 영상 (Edge) | 원본에서 뽑은 테두리로 모양 · 위치를 묶고, 문장으로 색 · 재질 · 조명을 바꿈 | 22 |
| `control_guidance` | 윤곽선을 얼마나 엄격하게 따를지 정하는 값 | 22 |
| 블록 오프로딩 (Block offloading) | 모델을 일반 메모리에 두고 계산할 블록만 GPU 로 옮겨, 큰 모델을 작은 GPU 에서 돌림 | 22 |
| **모방 학습** (Imitation Learning) · 시연 | 사람이 조종한 기록(시연)의 동작을 따라 하게 하는 학습. 시연에 없던 모습에 약함 | 23 |
| **GR00T** · VLA 정책 | NVIDIA 의 로봇용 파운데이션 모델. 이미지 + 문장 + 관절 각도 → 다음 동작 16개 | 23 |
| 텔레오퍼레이션 (Teleoperation) | 사람이 로봇을 직접 조종해 시연을 모으는 것 | 23 |
| 성공률의 95 % 구간 (Wilson) | 적은 횟수로 잰 성공률이 가질 수 있는 범위. 3/10 이면 11 ~ 60 % | 23 |
| 보행 정책 (Locomotion Policy) · 속도 명령 | 다리 관절의 목표 각도를 정해 넘어지지 않고 걷게 하는 정책 · 앞뒤 · 옆 · 회전 속도 세 숫자로 지시 | 23 |

## 11. OpenUSD · Kit · 디지털트윈 · mission

| 용어 | 뜻 | 처음 |
|---|---|:---:|
| opinion | 어느 레이어가 어떤 속성에 적은 값 하나. 위 레이어의 opinion 이 이김 | 16 |
| **LIVERPS** | composition 강력함 순서: Local · Inherits · VariantSets · Relocates · References · Payloads · Specializes | 16 |
| reference · **payload** | 다른 파일을 이 자리에 가져옴 · 같지만 열 때 안 불러올 수 있음 (큰 부스 · 로봇) | 16 |
| Variant · variantSet | 한 Prim 안의 여러 모습 가운데 하나를 고름 (컵 색) | 16 |
| 서브레이어 · `over` · mute | 파일을 위아래로 쌓음 · 새로 만들지 않고 값만 덮음 · 이 장면에서만 레이어 끄기 | 16 |
| 세션 레이어 | 열어 둔 Stage 맨 위의 임시 레이어. 저장되지 않음 | 16 |
| `GetPropertyStack` | 한 속성 값을 적은 레이어들을 강력한 순서로 돌려줌 | 16 |
| `kind` (component · group) | 에셋 단위 표시 Metadata. 조상에도 있어야 모델로 잡힘 | 16 |
| instanceable | 같은 것을 메모리에 한 벌만 두는 인스턴싱 | 16 |
| Kit 익스텐션 · `extension.toml` · `omni.ext.IExt` | 폴더 하나로 된 Kit 기능 · 이름표 · `on_startup`/`on_shutdown` 클래스 | 16 |
| `omni.kit.commands` | 되돌리기(Ctrl+Z)가 되는 명령으로 값을 바꿈 | 16 |
| 디지털트윈 | 실제 공간을 옮겨 놓고 결정 전에 먼저 물어보는 것 (길 막힘 · 무너짐) | 16 |
| ArUco 마커 · 도킹 | 카메라로 자리 · 방향을 재는 흑백 마커 · 마지막 구간을 마커를 보고 정밀하게 서는 것 | 17 |
| 모드 (mode) 기반 mission | 한 번에 한쪽(베이스 또는 팔)만 움직이고, 넘기기 전에 멈춤 · 접힘을 확인 | 17 |
| 핀홀 역투영 | 픽셀 $(u, v)$ + depth $Z$ → $X = (u - c_x)Z/f_x$, $Y = (v - c_y)Z/f_y$ | 17 |
| ground truth (`/cups/truth`) | 시뮬레이터가 아는 정답. 채점에만 쓰고 로봇 프로그램은 쓰지 않음 | 17 |
| **MobilityGen** | Isaac Sim 익스텐션. 지도 위에서 로봇을 달려 상태를 기록하고, 재생하며 카메라 이미지를 그려 모션 데이터를 만듦 | 18 |
| 모션 데이터 | 상태 기록(자세 · 속도 명령 $v, \omega$) + 카메라 이미지(RGB · 세그멘테이션 · 깊이) | 18 |
| 주행 방식 (scenario) | 속도 명령을 만드는 클래스. `step` 이 `False` 면 기록 하나가 끝남 (키보드 · 무작위 경로 · 순찰) | 18 |
| 재생 · `render_interval` | 상태만 담긴 기록을 다시 틀며 N 스텝마다 이미지를 그림. 간격이 장 수 · 크기를 정함 | 18 |
| 커버리지 (coverage) | 자유 공간 칸 가운데 로봇이 한 번이라도 지나간 칸의 비율. 데이터가 고르게 퍼졌나 | 18 |
| 기록 단위 검증 분할 | 같은 기록의 이웃 이미지는 거의 같으므로 학습 / 검증을 기록으로 나눔 (이미지로 나누면 누수) | 18 |
| X-Mobility | NVIDIA 의 주행 모델. 카메라 이미지 + 경로 → 속도 명령 | 18 |
| 설계 · 계획 트윈 | 배치안을 바꿀 때만 갱신하는 디지털트윈. 실시간 연결 대신 치수가 정확해야 함 (통로 폭 검토) | 19 |
| USD Explorer 템플릿 | Kit 앱 템플릿. 장면을 보고 검토하는 앱 (Review · Layout 모드) · 기능은 `.kit` 파일 `[dependencies]` 로 더함 | 19 |
| Measure · Markup · Waypoint | 검토 도구: 꼭짓점 사이 거리 · 화면에 남기는 의견(PDF · CSV 내보내기) · 저장한 시점. 모두 장면 파일에 저장됨 | 19 |
| FETCH | 앱 밖에서 바뀐 레이어 파일을 다시 읽음. 저장(Ctrl+S)보다 먼저 눌러야 바뀐 내용이 살아남음 | 19 |
| 강체 · 충돌체 (Rigid Body · Collider) | 움직이며 떨어지는 물체 · 부딪힘만 막는 모양. 놓인 팔레트는 충돌체만 | 19 |
| Kinematic · Surface Velocity | 물리에 밀리지 않는 강체 · 표면에 닿은 물체에만 주는 속도 (컨베이어 벨트) | 19 |
| 충돌 모양 근사 (approximation) | Convex Hull · Bounding Cube 처럼 실제 모양을 단순하게 바꿔 계산을 줄임 | 19 |
| 미끄러짐 조건 $\mu < \tan\theta$ | 경사 $\theta$ 위의 물체는 마찰 계수가 $\tan\theta$ 보다 작으면 미끄러짐 (15° → 0.268) | 19 |
| 수명주기 · 핫 리로드 (Hot Reload) | 익스텐션이 켜지고 꺼지는 과정 · 저장하면 앱을 끄지 않고 다시 불러옴. 켜질 때 만든 메뉴 · 창은 꺼질 때 지워야 함 | 20 |
| Commands 창 · `CreatePayloadCommand` | 손으로 한 동작을 파이썬 명령으로 보여 주는 창 · 에셋을 payload 로 놓는 명령 | 20 |
| `next_update_async` | 앱을 멈추지 않고 한 프레임씩 기다림. `time.sleep` 은 물리까지 멈춤 | 20 |
| 경로 간섭 (clearance) | 놓을 물건과 로봇이 다닌 길 사이의 최소 거리. 로봇 중심 기준이면 반폭을 따로 고려 | 20 |
| 시맨틱 레이블 (semantic label) | 물체에 붙이는 이름표. 붙인 물체에만 정답 상자가 생김 | 21 |
| 항목별 난수 (seed · stream) | 항목마다 난수를 따로 뽑아, 한 장만 다시 만들거나 순서를 바꿔도 같은 값이 나오게 함 | 21 |
| 배치 누수 (layout leakage) | 조명만 다른 같은 배치가 학습 · 검증 양쪽에 들어감. 배치로 묶어 나눔 | 21 |
| 교차 분포 (거리 × 밝기) | 두 조건을 함께 센 표. 하나씩 세면 안 보이는 빈칸을 찾음 | 21 |
