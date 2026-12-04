# Day 09 자습 · 산업 예제 — 데드맨 키보드 텔레옵

[← Day 09 노트](../README.md) · [자습 방법](../../../PRACTICE.md)

> **상황** 창고 AMR 을 정비 · 이동 모드에서 사람이 직접 몬다. 수업에서 쓴 `teleop_twist_keyboard` 는 키를 한 번 누르면 **손을 떼도 그 속도로 계속 간다**. 현장 조종기의 "누르고 있는 동안만 움직이는" 데드맨(enable) 스위치처럼 동작하는 키보드 텔레옵을, Isaac Sim 의 `/cmd_vel` 그래프는 그대로 둔 채 **보내는 쪽만** 직접 만든다.
> 참고 맥락: 이동 로봇 안전 표준(ISO 3691-4)의 수동 조작 · 정지 개념을 연습하는 것이고, 인증된 안전 기능(하드웨어 비상 정지 · 안전 PLC)을 대신하지 않는다.

## 한눈에

<div class="grid cards" markdown>

-   **단위 테스트 21개**

    일부러 넣은 버그 8종을 모두 잡음 (처음엔 1종을 놓쳐 테스트를 고침) ✅

-   **Space 비상 정지 ≤ 0.05 s**

    0.5 m/s 후진 중 · 3회 최악 0.047 s · 정지 거리 ≤ 0.07 m ✅

-   **손 떼면 ≤ 0.91 s 안에 0**

    데드맨 0.6 s + 감속 · 그 사이 더 가는 거리 ≤ 0.32 m

-   **kill -9 이면 로봇이 계속 간다**

    노드가 0 을 못 보내면 2 초에 0.7~0.8 m — 받는 쪽 워치독이 필요 (9-2)

</div>

| | 무엇 | 상태 |
|---|---|---|
| 🔧 **9-1 풀이 예제** | 데드맨 텔레옵 — 손 떼면 정지 · 비상 정지 · 가감속 제한 · 속도 상한 · 설정 검사 · 종료 시 0 · 단위/통합 테스트 | ✅ 구현 · 테스트 · Isaac Sim 실행 확인 |
| 📝 9-2 자습 과제 | 받는 쪽 워치독 — `/cmd_vel` 이 끊기면 Isaac Sim 그래프에서 스스로 정지 | ⏳ |
| 🔧 **9-3 풀이 예제** | 시각이 찍힌 명령(`TwistStamped`)으로 오래된 · 미래 · 누락 명령 버리기 + 수신 워치독 + `/diagnostics` | ✅ 로직 · 돌연변이 테스트 21개 / ⚠️ Isaac Sim 실행 확인 대기 |

---

## 9-1 풀이 예제 · 데드맨 키보드 텔레옵

### 수업 버전의 문제 → 요구사항

| `teleop_twist_keyboard` 의 동작 | 현장에서 생기는 일 | 요구사항 |
|---|---|---|
| 키를 떼도 마지막 속도 유지 | 조종자가 한눈팔거나 손을 떼도 로봇이 계속 감 | **데드맨**: 마지막 이동 키 뒤 `key_timeout` 0.6 s 지나면 목표 0 |
| 정지는 `k` 를 눌러야 함 | 급할 때 정지 키를 찾음 | **비상 정지**: Space 는 가감속 제한 없이 **즉시 0** |
| 목표 속도로 바로 점프 | 급가속 · 급반전 (짐 낙하 · 바퀴 미끄럼) | **가감속 제한**: 가속 1.0 m/s², 감속 2.0 m/s² (정지 쪽이 더 빠르게), 전진↔후진은 0 을 거쳐 |
| 속도 배율을 끝없이 올릴 수 있음 | 실수로 위험한 속도 | **상한**: 배율 0.1~2.0, 선 1.0 m/s · 각 2.0 rad/s 넘지 않음 |
| 설정 검사 없음 | `linear_speed:=5.0` 도 그대로 동작 | **시작 시 설정 검사** — 틀리면 종료 코드 2 로 뜨지 않음 |
| Ctrl+C 로 끄면 마지막 명령이 남을 수 있음 | 꺼진 뒤에도 로봇이 감 | **종료 시 0** — `x` · Ctrl+C · SIGTERM · 터미널 닫힘(SIGHUP) 모두 정지 명령 3회 |
| 도메인 · 다른 발행자 안 알려 줌 | 명령이 엉뚱한 도메인으로 가거나 두 텔레옵이 섞임 | 시작할 때 `ROS_DOMAIN_ID` 표시, 같은 토픽에 발행자가 2개 이상이면 경고 |

### 구조 — 로직과 ROS 를 나눈다

```mermaid
flowchart LR
    K["키보드<br/>(터미널)"] --> R["read_available<br/>keyio.py"]
    R --> P["TeleopPolicy<br/>teleop_policy.py<br/>ROS 없음 · pytest"]
    P --> N["wasd_teleop_node.py<br/>20 Hz"]
    N --> V["/cmd_vel"]
    V --> G["Isaac Sim 그래프<br/>Subscribe Twist → Differential Controller<br/>(수업 그대로)"]
```

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> DRIVE: 이동 키
    DRIVE --> DRIVE: 키 반복 입력 (0.6 s 안)
    DRIVE --> STOPPING: 0.6 s 동안 이동 키 없음
    STOPPING --> IDLE: 감속 끝 (2.0 m/s²)
    DRIVE --> ESTOP: Space (즉시 0)
    STOPPING --> ESTOP: Space
    ESTOP --> DRIVE: 이동 키
```

| 파일 | 하는 일 |
|---|---|
| [`teleop_policy.py`](teleop_policy.py) | 판단 로직 (키 → 목표 → 가감속 → 출력, 데드맨 · 비상 정지 · 상한 · 설정 검사). ROS 를 import 하지 않음 |
| [`keyio.py`](keyio.py) | 터미널에서 지금 와 있는 글자를 모두 읽기 (아래 함정 ①) |
| [`wasd_teleop_node.py`](wasd_teleop_node.py) | ROS 2 노드 — 파라미터 → 설정, 20 Hz 발행, 다른 발행자 경고, 종료 처리 |
| [`test_teleop_policy.py`](test_teleop_policy.py) · [`test_keyio.py`](test_keyio.py) | 요구사항 = 테스트 (19 + 2개) |
| [`integration_check.py`](integration_check.py) | Isaac Sim 에서 노드를 가상 터미널로 띄워 키를 누르고 `/cmd_vel` · `/odom` 측정 |

### 실행

```bash
cd 03-sim-interfaces/day09-ros2-sensors-teleop/practice
python3 -m pytest -q                       # ① 로직 테스트 (ROS · Isaac Sim 필요 없음)

source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=27                    # Isaac Sim 과 같은 도메인 (TS-002)
python3 wasd_teleop_node.py                # ② 직접 조종 (Isaac Sim Play 중)
python3 wasd_teleop_node.py --ros-args -p linear_speed:=0.3 -p key_timeout:=0.4

python3 integration_check.py               # ③ 통합 확인 (Stop → Play 로 원위치 후, 다른 텔레옵은 끄고)
```

| 키 | 동작 | | 파라미터 | 기본값 |
|---|---|---|---|---|
| `w` / `s` | 전진 / 후진 | | `linear_speed` · `angular_speed` | 0.5 m/s · 1.0 rad/s |
| `a` / `d` | 제자리 좌 / 우회전 | | `max_linear` · `max_angular` | 1.0 m/s · 2.0 rad/s |
| `q` / `e` | 전진하며 좌 / 우회전 | | `max_accel` · `max_decel` · `max_ang_accel` | 1.0 · 2.0 m/s² · 4.0 rad/s² |
| `+` / `-` | 속도 배율 ±0.1 | | `key_timeout` | 0.6 s |
| `Space` | 비상 정지 | | `rate` · `topic` | 20 Hz · `cmd_vel` |
| `x` · Ctrl+C | 정지 후 종료 | | | |

### 결과

**① 단위 테스트 21개 통과 · 돌연변이 테스트** — 코드에 버그를 일부러 넣고 테스트가 실패하는지 확인

| 넣은 버그 | 실패한 테스트 수 |
|---|:---:|
| 데드맨 시간 검사 없음 | 3 ✅ |
| Space 가 즉시 0 으로 만들지 않음 | 1 ✅ |
| 가속 · 감속 한도 뒤바뀜 | 3 ✅ |
| 선속도 상한 없음 | 1 ✅ (처음엔 0 — 아래 함정 ②) |
| 각속도 상한 없음 | 1 ✅ |
| 아무 키나 데드맨 시간 연장 | 1 ✅ |
| 설정 검사 생략 | 6 ✅ |
| 키를 한 번에 한 글자만 읽기 | 1 ✅ |

**② Isaac Sim 통합 확인 3회** — 조건: Isaac Sim 5.1 · `rova_carter_ROS2.usd` · 매 회 Stop → Play 원위치 · ROS 2 Jazzy · FastDDS · 같은 PC · `/odom` 44~48 Hz ([`results/integration_summary.json`](results/integration_summary.json))

| 시나리오 | 측정 | 1회 | 2회 | 3회 | 판정 |
|---|---|:---:|:---:|:---:|:---:|
| A. `w` 2 s → 손 뗌 | 최고 명령 · 실제 속도 | 0.5 · 0.5 | 0.5 · 0.5 | 0.5 · 0.5 m/s | ✅ |
| | 명령 가속 최대 | 1.0 | 1.01 | 1.0 m/s² | ✅ 한도 1.0 |
| | 손 뗀 뒤 명령 0 까지 | 0.82 | 0.91 | 0.90 s | ✅ ≤ 0.6 + 0.25 + 주기 · 키 반복 여유 |
| | 손 뗀 뒤 더 간 거리 | 0.29 | 0.31 | 0.32 m | 데드맨의 대가 (아래) |
| B. `s` 2 s → Space | Space → 명령 0 | 0.013 | 0.004 | 0.047 s | ✅ |
| | Space 뒤 더 간 거리 | 0.062 | 0.062 | 0.070 m | ✅ |
| C. 주행 중 SIGTERM | 종료 코드 · 0 발행 | 0 · 예 | 0 · 예 | 0 · 예 | ✅ |
| D. 주행 중 **kill -9** | 그 뒤 명령 수 | 0 | 0 | 0 | — |
| | 2 초 동안 더 간 거리 | **0.70** | **0.80** | **0.78 m** | ❌ 로봇이 계속 감 → 9-2 |
| E. `linear_speed:=5.0` | 종료 코드 | 2 | 2 | 2 | ✅ 시작 거부 |

**데드맨 시간과 정지 거리의 거래** — 손을 뗀 뒤 더 가는 거리 ≈ `v × key_timeout + v² / (2 × max_decel)` = 0.5 × 0.6 + 0.0625 ≈ 0.36 m (측정 0.29~0.32 m). `key_timeout` 을 줄이면 거리는 줄지만, 터미널 키 반복이 시작되기 전(처음 누른 뒤 약 0.5 s) 공백보다 짧아지면 처음에 덜컥 멈췄다 간다. 급할 때는 Space.

### 실제로 겪은 함정

1. **Space 비상 정지가 0.91 s 늦게 먹혔다 (가장 중요)** — 처음 구현은 `select([sys.stdin])` 로 확인하고 `sys.stdin.read(1)` 로 읽었다. 파이썬 텍스트 버퍼가 도착한 글자를 한꺼번에 가져가서 운영체제 쪽엔 남은 게 없으니 `select` 는 "없음" → **버퍼에 남은 Space 가 처리되지 않고**, 데드맨 시간이 지나서야 멈췄다(0.41 m 더 감). 판단 로직 단위 테스트는 모두 통과했고, **실제 터미널로 띄운 통합 확인에서만** 드러났다. `os.read(fd)` 로 있는 만큼 모두 읽게 고친 뒤 0.004~0.047 s. 같은 버그를 [`test_keyio.py`](test_keyio.py) 로 재현해 둠.
2. **상한 테스트가 상한을 검사하지 못했다** — 기본값 0.5 m/s × 최대 배율 2.0 = 1.0 m/s 가 상한 1.0 과 같아서, 상한 코드를 지워도 테스트가 통과했다(돌연변이 테스트로 발견). 상한을 넘으려는 설정(0.8 × 2.0 = 1.6)으로 테스트를 바꿈.
3. **kill -9 로 노드가 죽으면 로봇은 마지막 명령으로 계속 간다** — Isaac Sim 의 `ROS2 Subscribe Twist` → `Differential Controller` 는 새 메시지가 없으면 마지막 값을 유지한다. 보내는 쪽에서 아무리 잘 만들어도 **프로세스가 강제 종료 · 네트워크 단절되면 막을 수 없다** → 받는 쪽 워치독(9-2)이 필요.
4. **죽은 노드가 발행자 목록에 남는다** — kill -9 뒤 2 초가 지나도 `count_publishers("cmd_vel")` 에 죽은 노드가 2개 더 잡혔다(DDS 탐색 정보가 바로 안 지워짐). "발행자 2개 이상이면 경고" 는 그래서 잘못 울릴 수 있다 — 참고용 경고로만 쓴다.
5. **측정이 장면에 막혔다** — 전진만 반복하다 x 2.1 m 에서 콘(x 2.5~3.5 m)에 막혀 바퀴만 2.3 rad/s 로 헛돌았고, 명령은 0.5 인데 실제 0.13 m/s 로 나왔다. 시나리오를 전진 · 후진 번갈아 바꾸고, 실제 속도가 명령의 80 % 미만이면 경고하게 함.
6. **Play 직후 `/odom` 이 늦게 온다** — Stop → Play 직후 측정하면 이동 거리가 절반으로 나온 회차가 있었다. `/odom` 이 3 초 연속 30 Hz 이상일 때 시작하도록 대기를 넣음.

### 쓰면 안 되는 곳 · 알려진 한계

- **인증된 안전 기능이 아니다.** 실제 로봇에는 하드웨어 비상 정지와 받는 쪽(모터 드라이버 · 제어기) 워치독이 따로 있어야 한다(함정 ③).
- 데드맨은 **터미널 키 반복**에 의존한다. 원격 접속(SSH) 지연이 크거나 키 반복이 꺼진 환경에서는 `key_timeout` 을 다시 정해야 한다.
- 키 두 개 동시 입력(예: w + a)은 터미널이 마지막 키만 반복하므로 안 된다 → 대각선은 `q` · `e`.

---

## 📝 9-2 자습 과제 · 받는 쪽 워치독

**상황** 9-1 의 D 시나리오처럼 텔레옵 프로세스가 죽거나 Wi-Fi 가 끊기면 로봇이 마지막 명령으로 계속 간다.

**해야 할 것** Isaac Sim `differential_controller` 그래프에서 `/cmd_vel` 이 일정 시간 안 오면 바퀴 명령을 0 으로 만든다 (보내는 쪽 코드는 건드리지 않음).

**합격 기준**
- [ ] `integration_check.py` 의 D 시나리오에서 kill -9 뒤 2 초 동안 더 간 거리 ≤ 0.3 m (지금 0.70~0.80 m)
- [ ] 정상 조종(A · B)의 결과가 바뀌지 않음
- [ ] 끊김 기준 시간을 그래프 안 한 곳에서 바꿀 수 있음

<details><summary>힌트</summary>

- `ROS2 Subscribe Twist` 의 `outputs:execOut` 은 **새 메시지가 왔을 때만** 실행된다. 이때 `Read Simulation Time` 값을 변수(`Write Variable`)에 저장해 두고, 매 틱마다 "지금 − 마지막 수신 시각 > 0.5 s" 면 0 을 넣는다.
- 비교는 `Compare` (`>`), 선택은 `Select If` 노드. 각속도 쪽도 같이 막아야 한다.
- 시뮬레이션 시간 기준이라 Stop → Play 때 시각이 0 으로 돌아가는 것도 확인.
</details>

## 🔧 9-3 풀이 예제 · 오래된 명령 버리기 (`TwistStamped`)

**상황** 네트워크가 잠깐 막혔다 풀리면 쌓여 있던 오래된 명령이 한꺼번에 도착해 로봇이 엉뚱하게 움직일 수 있다. ROS 2 Jazzy 의 `teleop_twist_keyboard` 와 Nav2 도 시각이 찍힌 `TwistStamped` 쪽으로 옮겨 가는 중이다.

### 구조 — 시각 검사 로직과 ROS 중계 노드를 나눈다

| 파일 | 하는 일 |
|---|---|
| [`stamp_filter_policy.py`](stamp_filter_policy.py) | 시각 필터(`max_age` · `max_future` · stamp 누락 · NaN/Inf 차단 · 상한 클램핑) + 수신 끊김 워치독(`rx_timeout`). ROS 미의존 |
| [`test_stamp_filter_policy.py`](test_stamp_filter_policy.py) | 요구사항 단위 테스트 21개 (정상 · 경계값 · 오래된/미래/누락/비유한 입력 · 워치독 · 복구 · 설정 검증) |
| [`wasd_teleop_node.py`](wasd_teleop_node.py) | `stamped:=true` 파라미터 추가 (기본 `false` 로 9-1 동작 100% 호환) — `TwistStamped` 발행 |
| [`twist_stamped_relay_node.py`](twist_stamped_relay_node.py) | `cmd_vel_stamped` 구독 → 필터 통과 시 `cmd_vel`(`Twist`) 중계 · `/diagnostics` 1 Hz · `inject_delay_sec` 지연 주입 시험 지원 |

### 실행

```bash
cd 03-sim-interfaces/day09-ros2-sensors-teleop/practice
python3 -m pytest -v test_stamp_filter_policy.py         # ① 로직 단위 테스트 (ROS · Isaac Sim 불필요)

# ② Isaac Sim 통합 확인 (⚠️ 로컬 ROS 2 Jazzy · Isaac Sim Play 상태에서 실행)
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=27
python3 twist_stamped_relay_node.py --ros-args -p max_age:=0.2 -p inject_delay_sec:=0.0
# 지연 시나리오(0.5 s 오래된 명령으로 모의): -p inject_delay_sec:=0.5
python3 wasd_teleop_node.py --ros-args -p stamped:=true -p topic:=cmd_vel_stamped
```

### 결과 (✅ 2026-12-04 로직 · 돌연변이 테스트 / ⚠️ Isaac Sim 실행 확인 대기)

- **단위 테스트 21개 통과** (Day 09 전체 42개 `0.04 s` 통과) ✅
- **돌연변이 테스트 7종 전원 탐지** ✅

| 넣은 버그 | 실패한 테스트 수 |
|---|:---:|
| 오래된 명령(`max_age`) 검사 제거 | 2 ✅ |
| 미래 시각(`max_future`) 검사 제거 | 1 ✅ |
| `stamp` 누락(`<= 0`) 검사 제거 | 1 ✅ |
| 수신 끊김(`rx_timeout`) 워치독 제거 | 1 ✅ |
| `NaN`/`Inf` 차단 제거 | 3 ✅ |
| 선속도 상한 클램핑 제거 | 1 ✅ |
| 설정 검사(`validate`) 생략 | 8 ✅ |

### 합격 기준
- [x] 판단 로직(시각 비교)을 ROS 없이 pytest 로 테스트 — 오래된 명령 · 미래 시각 명령 · 정상 명령 (✅ 21개 통과 + 돌연변이 7종)
- [ ] `tc` 나 `inject_delay_sec:=0.5` 로 0.5 s 지연을 만들었을 때 Isaac Sim 로봇이 정지 (⚠️ 작성만 함 — Isaac Sim 통합 실행 확인 필요)
- [x] 같은 PC 에서 시계 차이가 없을 때와, 두 PC(Day 07 HIL)에서 시계가 어긋날 때의 한계를 README 에 적음

### 시계 동기화 한계 (같은 PC vs 두 PC HIL)
- **같은 PC (SIL)**: 발행 노드와 중계 노드가 동일한 시스템 시계(또는 `/clock` sim time)를 보므로 `now - header.stamp` 가 실제 전송·큐 지연을 그대로 반영한다.
- **두 PC (Day 07 HIL · Jetson ↔ 워크스테이션)**: 두 PC 시계가 50 ms 이상 어긋나면 정상 명령이 `DROP_STALE` 또는 `DROP_FUTURE` 로 오차단된다. 반드시 **`chrony` / PTP(Precision Time Protocol)** 로 두 호스트 시계를 동기화하고, 동기화 오차 상한을 `max_future` 에 반영해야 한다. 시계 동기화를 보장할 수 없는 구간에서는 타임스탬프 비교 대신 **수신 간격 워치독(9-2 · `rx_timeout`)** 을 기본 안전망으로 사용한다.
