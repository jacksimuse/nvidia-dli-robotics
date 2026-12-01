---
type: project
title: Unity 물류 라인 디지털트윈
date: 2026-11-19
project: unity-digital-twin
tags: [unity, ros2, digital-twin]
status: wip
code_repo: (예정) 별도 저장소 physical-ai-twin — Unity 프로젝트 + ros2_ws
related: []
---

# Unity 물류 라인 디지털트윈 (ROS2 연동)

> 코드(Unity 프로젝트 `PhysicalAITwin`, `ros2_ws/src/unity_twin`)는 빌드 산출물이 커서 **별도 저장소**로 관리합니다. 이 문서는 설계·현황 기록입니다.

Isaac Sim에서는 장면·물리·로봇 설정을 매번 많이 지정해야 했던 것을, **Unity에서는 메뉴 한 번 + 로봇 끌어다 놓기**로 끝내고
판단·순서·좌표 계산은 **ROS2(WSL)** 가 맡는 구조입니다. 같은 토픽 규칙을 실물 로봇(DEUX 등)에도 쓰면
Unity가 그대로 "실물을 비추는 거울(디지털트윈)"이 됩니다.

```
 ┌──────────── Windows ────────────┐        ┌──────────── WSL Ubuntu 24.04 / ROS2 Jazzy ────────────┐
 │ Unity 6 (PhysX 물리 + 화면)       │  TCP   │ ros_tcp_endpoint  (포트 10000)                          │
 │  ├ ROS-TCP-Connector ───────────┼────────┤  ├ trajectory_bridge  FollowJointTrajectory 액션 → 관절명령 │
 │  ├ TwinRobot  (로봇마다 1개)      │ 10000  │  ├ line_orchestrator  시나리오 (AMR·컨베이어·SCARA·UR20)   │
 │  ├ 컨베이어·센서·박스·팔레트·AMR    │        │  └ (나중에) MoveIt2 / Nav2 / 실물 로봇 드라이버            │
 │  └ 대시보드 (모드·조그·티칭)        │        └────────────────────────────────────────────────────────┘
 └──────────────────────────────────┘
```

## 무엇이 편해졌나 (Isaac Sim 대비)

| 하던 일 | 이 구조에서는 |
|---|---|
| 장면·조명·바닥·컨베이어를 스크립트로 하나씩 생성 | 메뉴 **DigitalTwin ▸ 물류 라인 씬 만들기** 한 번 |
| 관절 드라이브 강성·감쇠를 관절마다 지정 | `TwinRobot`의 **프리셋**(산업용 팔 / 경량 팔)이 전 관절에 자동 적용 |
| 관절 이름·한계값을 코드에 적어 둠 | URDF에서 **자동으로 읽음** (`UrdfJoint.jointName`) |
| 물체를 집을 때 마찰·질량 튜닝 (큐브 밀림 문제) | **파지 보조**: 닫으면 그립 지점에 붙고, 열면 놓음 (동선 확인용) |
| 로봇 연결 토픽을 매번 결정 | **고정 규칙** `/{로봇id}/joint_command` · `/joint_states` · `/real/joint_states` |
| 자세 티칭값을 로그에서 복사 | 대시보드 **수동 조그 → "현재 자세 YAML 복사"** 버튼 |
| 시뮬레이션 / 실물 확인을 따로 구성 | 로봇마다 **모드 버튼** 하나: 시뮬레이션 ↔ 실물 미러링 |

## 라인 구성

| 구역 | 내용 | 상태 |
|---|---|---|
| AMR(Autonomous Mobile Robot, 자율이동로봇) 입고 | 출발지 → 도킹 → 박스가 찰 때마다 왕복 | 동작 |
| DEUX 투입 | 로봇 자리(Slot_DEUX) — 지금은 `ParcelSpawner`가 소포 투입을 대신 | URDF 확보 후 |
| 컨베이어 + 픽 센서 | 마찰로 소포를 나르는 물리 벨트, 포토아이가 위치(윗면 중심)까지 발행 | 동작 |
| SCARA(Selective Compliance Assembly Robot Arm) 분류 | 4축 SCARA + 2지 그리퍼 → 박스 4칸 채우기 | 동작 |
| UR20 팔레타이징 | 로봇 자리(Slot_UR20) + 진공 그리퍼 자동 부착 + 팔레트 | 티칭 필요 |

## 토픽 규칙

| 토픽 | 방향(Unity 기준) | 타입 | 의미 |
|---|---|---|---|
| `/{id}/joint_command` | 구독 | sensor_msgs/JointState | 목표 관절값 (rad, 직선축 m) |
| `/{id}/joint_states` | 발행 | sensor_msgs/JointState | Unity 로봇 현재값 |
| `/{id}/real/joint_states` | 구독 | sensor_msgs/JointState | 실물 로봇값 (미러링 모드일 때) |
| `/{id}/follow_joint_trajectory` | (ROS 쪽 브리지) | control_msgs/FollowJointTrajectory | MoveIt2·시나리오가 쓰는 액션 |
| `/{id}/gripper_command` | 구독 | std_msgs/Float32 | 0 열기 ~ 1 닫기 |
| `/{id}/gripper_holding` | 발행 | std_msgs/Bool | 잡고 있는지 |
| `/amr/cmd_vel` · `/amr/odom` | 구독 · 발행 | Twist · Odometry | Nav2와 같은 이름 |
| `/line/conveyor/speed` | 구독 | std_msgs/Float32 | m/s |
| `/line/spawn` | 구독 | std_msgs/String | 소포 1개 투입 |
| `/line/sensors/pick` · `/pose` | 발행 | Bool · Point | 감지 여부 · 소포 윗면 중심(ROS 좌표) |
| `/line/box/count` · `/line/box/reset` | 발행 · 구독 | Int32 · Empty | 박스 개수 · 비우기/새 박스 |
| `/line/pallet/count` | 발행 | std_msgs/Int32 | 팔레트 위 박스 수 |
| `/line/status` | 구독 | std_msgs/String | 대시보드에 표시할 진행 상황 |

로봇 id: `scara`, `ur20`, `amr`, `deux`.
좌표 변환: **ROS x = Unity z, ROS y = −Unity x, ROS z = Unity y** (`TwinRos.ToRos`). Unity는 왼손 좌표계(y 위), ROS는 오른손 좌표계(z 위).

## 환경 (2026-11-20 기준)

| 항목 | 값 |
|---|---|
| Unity | 6.6 (6000.6.9f1), 프로젝트 `C:\Users\user\Documents\PhysicalAITwin`, 씬 `Assets/Scenes/SampleScene.unity` |
| 패키지 | ROS-TCP-Connector v0.7.0, URDF Importer v0.5.2, MCP for Unity v10.3.0 |
| Unity 설정 | ROS2 / 127.0.0.1:10000, Enter Play Mode = Reload Domain and Scene, Run In Background 켬, Interaction Mode = No Throttling |
| Claude ↔ Unity MCP | `uv tool install mcpforunityserver==10.3.0` → `mcp-for-unity.exe` 를 Claude 설정에 `unity` 로 등록 (Configure 버튼 사용 금지 — `--offline` 항목 때문에 실패) |
| WSL | Ubuntu 24.04 / ROS2 Jazzy, `~/twin_ws` (ROS-TCP-Endpoint main-ros2 + unity_twin) |

## 실행 방법
```bash
# Unity: 메뉴 DigitalTwin ▸ 물류 라인 씬 만들기 → 플레이
ros2 launch unity_twin twin.launch.py                    # 시나리오 자동 실행
ros2 launch unity_twin twin.launch.py run_demo:=false    # 연결만 (직접 명령·MoveIt2용)
```

## 창고 모델 (풀필먼트 센터 1단계)

| 구성 | 출처 | 라이선스 |
|---|---|---|
| 창고 건물·고층 랙·선반·작업대·화물·파렛트잭 | AWS RoboMaker Small Warehouse World (ROS 2 브랜치) | MIT-0 |
| UR20 로봇팔 (URDF·메시·텍스처) | Universal Robots `Universal_Robots_ROS2_Description` | BSD-3 / UR 그래픽 이용약관 (배포 시 약관 동봉) |

## 진행 현황

| 날짜 | 내용 | 상태 |
|---|---|---|
| 2026-11-19 | Unity + ROS2 구조 설계, DigitalTwin 스크립트·ROS2 패키지 작성 | ✅ |
| 2026-11-20 | ROS 시나리오 한 사이클 (AMR 도킹 → 소포 투입 → 픽 센서 → SCARA 픽앤플레이스 4회 → 박스 리셋 → AMR 왕복) | ✅ 확인됨 |
| 2026-11-20 | AWS 창고 + UR20 공식 모델 배치, UR20 관절 6개·진공 그리퍼 자동 연결 | ✅ 확인됨 |

## 남은 문제 (다음에 이어서)
1. WSL 재시작 후 ROS2 노드끼리 서로 못 찾음 (`ros2 node list` 비어 있음)
   → `~/.bashrc` 에 `export ROS_DOMAIN_ID=0`, `export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` → `ros2 daemon stop` → 새 터미널에서 launch → 노드 3개 확인 (해결되면 TS 문서로 기록)
2. 창고 안 새 AMR 경로(출발지 Unity (-9, 0, -3.5), `return_path [[-3.5, 9.0]]`) 왕복 확인
3. UR20 팔레타이징 자세 티칭 → `line.yaml` 의 `ur20.waypoints` 채우고 `enabled: true`
4. UR20 어깨 관절이 중력에 약 2.5° 처짐 — 필요하면 드라이브 강성 상향

## 다음 단계 후보
- 픽 센서 → 실제 카메라 이미지(머리·손 카메라) + 비전 노드로 교체 (토픽 `/line/sensors/pick/pose` 유지)
- AMR에 Nav2 연결 (`/amr/cmd_vel`, `/amr/odom` 그대로)
- 파지 보조 끄고 마찰 기반 파지로 바꿔 Isaac Sim의 "큐브 밀림" 문제와 비교
- 실물 DEUX 지급 후: 미러링 모드로 실물 ↔ 트윈 관절 오차 기록

## 기록
- 실험: [`experiments/`](experiments/)
- 관련 로그·문제 해결: [`INDEX.md`](../../INDEX.md)의 이 프로젝트 항목
