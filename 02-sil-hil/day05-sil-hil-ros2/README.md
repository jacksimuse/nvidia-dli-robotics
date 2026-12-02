# Day 05 · SIL · HIL 개념 — ROS 2 로 로봇 구동

[← Day 04](../../01-robotics-foundations/day04-integration-mission/README.md) · [전체 지도](../../README.md) · [Day 06 →](../day06-isaac-ros-segmentation/README.md)

> **공식 과정** DLI SIL 과정(S-OV-31) L1~L4 · HIL 과정(S-OV-32) L1~L2
> **오늘의 질문** 실제 로봇 없이 로봇 소프트웨어를 어떻게 시험하나? ROS 2 명령 한 줄이 어떻게 바퀴를 돌리나?

## 한눈에

<div class="grid cards" markdown>

-   **노드 11 · 연결 13**

    cmd_vel → Nova Carter Action Graph (실행 3 + 데이터 10)

-   **차이 0건**

    GUI 그래프를 코드로 다시 만들어 비교 ✅

-   **0.2 m/s × 5 s ≈ 0.84 m**

    ros2 topic pub 한 줄로 이동 (강사 PC)

</div>

> [!WARNING]
> **오늘의 함정** — `ros2 topic pub` 을 Ctrl+C 해도 마지막 명령대로 계속 간다 → 0 을 `--once` 로 보내야 멈춤.


## 한 장 요약

```mermaid
flowchart LR
    subgraph SIL["SIL · Software-in-the-Loop"]
        SW["내 ROS 2 노드"] <-->|"토픽"| SIM["Isaac Sim<br/>가상 로봇"]
    end
    subgraph HIL["HIL · Hardware-in-the-Loop"]
        J["Jetson<br/>(실제 로봇 컴퓨터)"] <-->|"네트워크"| SIM2["Isaac Sim PC"]
    end
    SIL -->|"알고리즘이 맞나?"| HIL
    HIL -->|"속도 · 메모리 · 전력 · 통신이 버티나?"| R["🤖 실물"]
```

| | SIL | HIL |
|---|---|---|
| 무엇을 확인 | 알고리즘이 **맞는지** | 실제 로봇 컴퓨터에서 **버티는지** (속도 · 메모리 · 전력 · 통신) |
| 어디서 돌림 | 개발 PC 하나 | Jetson + 시뮬레이터 PC (과정에서는 PC 두 대로 흉내, Day 07) |
| Isaac Sim 방법 | ① OmniGraph ② Python API ③ ROS 패키지 직접 실행 | |

**Jetson 모듈**: Orin Nano 34 TOPS ~ AGX Orin 275 TOPS ~ Thor. (TOPS = Tera Operations Per Second). Nova Carter 실제 제품은 AGX Orin.

## ROS 2 핵심 — `Twist` 와 sim time

```text
geometry_msgs/Twist
  linear.x   ← 앞뒤 [m/s]
  angular.z  ← 회전 [rad/s], + 는 왼쪽(반시계)
  (차동 구동 로봇은 이 두 개만 씀)
```

- **sim time**: 노드가 벽시계 대신 Isaac Sim 시계(`/clock`)를 따름 → `use_sim_time:=true`.

## 5-3 · OmniGraph 로 Nova Carter 구동

```mermaid
flowchart LR
    T["① On Playback Tick"] --> SUB["ROS2 Subscribe Twist<br/>topic: cmd_vel"]
    T --> AC
    CTX["ROS2 Context<br/>(Domain ID)"] --> SUB
    SUB -->|linearVelocity| SC["Scale To/From<br/>Stage Units"] --> BX["Break Vector3 .x"]
    SUB -->|angularVelocity| BZ["Break Vector3 .z"]
    BX --> DC["Differential Controller<br/>wheelRadius 0.14<br/>wheelDistance 0.413"]
    BZ --> DC
    DC -->|velocityCommand| AC["Articulation Controller<br/>/Nova_Carter/chassis_link"]
    K1["Constant Token<br/>joint_wheel_left"] --> MA["Make Array<br/>(input0 + input1)"]
    K2["Constant Token<br/>joint_wheel_right"] --> MA --> AC
```

노드 11개 · 연결 13개 (실행 흐름 3 + 데이터 흐름 10). 강의 표는 12개로 셈.

```bash
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.2}}"   # 0.2 m/s 로 5초 → 약 0.84 m (강사 PC)
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{}"            # 멈추기
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

> [!WARNING]
> **함정 (강사 PC 확인)**
> - Make Array 에 `input1` 을 추가하지 않으면 `shape mismatch: value array of shape (1,2) could not be broadcast ...` → 로봇이 안 움직임.
> - `ros2 topic pub` 을 Ctrl+C 해도 **마지막 명령대로 계속 감** → 0 을 `--once` 로 보내야 멈춤.

## 5-4 · Python 스크립팅

같은 "바닥 + 떨어지는 상자"를 두 API 로:

| USD API (`pxr`) | Core API (`isaacsim.core.api`) |
|---|---|
| 약 20줄 — Prim · 속성을 하나씩 | **4줄** — `World`, `DynamicCuboid` 등 고수준 |
| 모든 걸 제어 가능 | 빠르게 만들기 좋음 |

- Script Editor 의 탭끼리 Python 환경을 공유함.
- import 이름 변경: `omni.isaac.core...` → **`isaacsim.core.api...`** (옛 이름은 경고, 6.0 에서 제거).

---

## 확장 실습 — Action Graph 를 코드로 (✅ 원본과 차이 0건)

GUI 로 만든 5-3 그래프를 분석해 `og.Controller.edit()` 한 번으로 다시 만드는 스크립트 → [`build_cmdvel_graph.py`](code/build_cmdvel_graph.py)

```python
og.Controller.edit(graph, {
    keys.CREATE_NODES:      [...],   # 노드 11개
    keys.CREATE_ATTRIBUTES: [...],   # Make Array 의 input1 (GUI 의 "+" 버튼)
    keys.SET_VALUES:        [...],   # 바퀴 반지름 · 간격 · 토픽 · 관절 이름
    keys.CONNECT:           [...],   # 연결 13개
})
```

- 사본 그래프를 만들어 원본과 비교 → 노드 · 연결 · 입력값 · 그래프 설정 **차이 0건** ✅
- 빈 장면에서 스크립트만으로 만들어 teleop 운전 ⚠️ 아직 안 해 봄
- 🔑 `ConstructArray.inputs:input1` 은 **동적 속성** → 코드에서는 `CREATE_ATTRIBUTES` 로 직접 만들어야 함. 빠지면 위 `shape mismatch` 가 남.
- 스크립트 맨 위 설정값(관절 이름 · 바퀴 치수 · 토픽)만 바꾸면 다른 차동구동 로봇에도 재사용 (예: Day 03 Carter `left_wheel`/`right_wheel`, 간격 0.62).

### 내 실습 기록 (2026-11-30)

- 실행 중인 장면의 `/World/ActionGraph` 노드 · 연결 · 입력값 · 그래프 설정을 읽어 분석 → 같은 그래프를 만드는 스크립트 작성 → `/World/ActionGraph_verify` 사본을 만들어 비교 후 삭제.
- 그래프를 코드로 만들거나 지우면 Stage 가 "수정됨" 상태가 되므로 저장할 때 주의.
- [ ] 빈 장면 + Nova Carter 에서 스크립트만으로 그래프를 만들고 teleop 으로 운전되는지 확인
- [ ] 같은 스크립트를 Day 03 URDF Carter(관절 `left_wheel` · `right_wheel`, 간격 0.62)에 적용

## 해 볼 것

- 공식 과정(Isaac Sim 4.5 · Humble) 과 이 과정(5.1 · Jazzy) 의 차이 표를 먼저 읽기 — 버전 차이로 막히는 곳이 거의 다 여기.
- "강사 PC" 수치를 내 결과와 비교 — 크게 다르면 설정 문제 신호.
