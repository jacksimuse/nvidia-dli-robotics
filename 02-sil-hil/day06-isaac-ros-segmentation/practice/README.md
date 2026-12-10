# Day 06 자습 · 산업 예제 — 사람 감지 안전 감속

[← Day 06 노트](../README.md) · [자습 방법](../../../PRACTICE.md)

> **상황** 창고 AMR(Autonomous Mobile Robot)이 사람과 같은 통로를 쓴다. 카메라 분할 결과로 사람을 보고 속도를 줄이는 기능을, 수업의 `mask_counter.py` 수준에서 **현장에 올릴 수 있는 수준**으로 만든다.
> 참고 맥락: 산업용 AMR 안전 표준(ISO 3691-4)은 사람 감지 시 감속 · 정지와 고장 감지를 요구한다. 이 예제는 그 **개념**을 연습하는 것이고, 인증된 안전 기능(안전 PLC · 안전 라이다)을 대신하지 않는다.

## 한눈에

<div class="grid cards" markdown>

-   **단위 테스트 16개**

    일부러 넣은 버그 4종을 모두 잡음 (돌연변이 테스트) ✅

-   **시나리오 10단계 통과**

    출발 · 감속 · 깜빡임 · 근접 정지 · 끊김 정지 · 종료 시 0 발행 ✅

-   **블라인드 거리 0.58 m**

    0.5 m/s · timeout 1 s · 감속 1.5 m/s² 일 때 끊김 뒤 더 가는 거리

-   **[실험실 열기](https://jacksimuse.github.io/nvidia-dli-robotics/02-sil-hil/day06-isaac-ros-segmentation/lab/index.html)**

    블라인드 거리 · 속도표를 직접 바꿔 보기

</div>

| | 무엇 | 상태 |
|---|---|---|
| 🔧 **6-1 풀이 예제** | 안전 감속 노드 고도화 — 비대칭 응답 · 히스테리시스 · 가감속 제한 · 워치독 · `/diagnostics` · 단위 테스트 | ✅ 구현 · 테스트 · 실행 확인 |
| 📝 6-2 자습 과제 | rosbag 회귀 테스트 — 녹화한 마스크로 "속도 결정이 바뀌지 않았나" 자동 확인 | ⏳ |
| 📝 6-3 자습 과제 | 화면 영역별 감속 — 진행 방향 앞의 사람만 강하게 반응 | ⏳ |

---

## 6-1 풀이 예제 · 안전 감속 노드 고도화

### 수업 버전의 문제 → 요구사항

| 수업 `mask_counter.py` 의 문제 | 현장에서 생기는 일 | 요구사항 |
|---|---|---|
| 사람 수가 바뀌면 속도도 즉시 바뀜 (양방향) | 경계에 선 사람이 깜빡이면 속도가 출렁임 | **비대칭**: 감속 · 정지는 즉시, 가속 · 재출발은 `confirm_frames` 연속 확인 후 |
| 정지 기준이 하나 (0.15) | 0.15 근처에서 멈췄다 섰다 반복 | **히스테리시스**: 0.15 이상이면 정지, 0.10 미만이어야 해제 |
| 목표 속도를 그대로 발행 | 급가속 · 급정지 (짐 낙하 · 바퀴 미끄럼) | **가감속 제한**: 가속 0.3 m/s², 감속 1.5 m/s² |
| 1초 끊기면 정지만 | 인식이 '느려지는' 고장은 못 잡음 · 복구 즉시 최고 속도 | **워치독 2단**: 끊김 → 정지(ERROR), 주기 < 5 Hz → 속도 상한(WARN), 복구 후 재확인 |
| 로그 문자열만 | 운영자가 상태를 모름 | **`/diagnostics`** 로 상태 · 사람 수 · 입력 Hz · 지연 보고 |
| 설정 검사 없음 | `speeds` 를 거꾸로 넣어도 그대로 동작 | **시작 시 설정 검사** — 잘못되면 노드가 뜨지 않음 |

### 구조 — 로직과 ROS 를 나눈다

```mermaid
flowchart LR
    M["/unet/raw_segmentation_mask"] --> C["count_people<br/>(연결 성분)"]
    C --> P["SpeedPolicy<br/>speed_policy.py<br/>ROS 없음 · pytest"]
    P --> V["/cmd_vel 10 Hz"]
    P --> D["/diagnostics 1 Hz"]
    P --> H["/speed_hint"]
```

```mermaid
stateDiagram-v2
    [*] --> WAIT
    WAIT --> CLEAR: 사람 0명 · 5프레임 확인
    WAIT --> PEOPLE: 사람 n명 · 5프레임 확인
    CLEAR --> PEOPLE: 사람 등장 (즉시)
    PEOPLE --> CLEAR: 사람 사라짐 (5프레임 확인)
    CLEAR --> STOP_NEAR: 비율 ≥ 0.15 (즉시)
    PEOPLE --> STOP_NEAR: 비율 ≥ 0.15 (즉시)
    STOP_NEAR --> PEOPLE: 비율 < 0.10 · 확인
    CLEAR --> DEGRADED: 입력 < 5 Hz
    DEGRADED --> CLEAR: 입력 회복
    CLEAR --> STOP_STALE: 입력 1 s 끊김
    PEOPLE --> STOP_STALE: 입력 1 s 끊김
    STOP_STALE --> WAIT: 입력 복구
```

| 파일 | 하는 일 |
|---|---|
| [`speed_policy.py`](speed_policy.py) | 판단 로직 (상태 · 목표 · 가감속 · 워치독 · 설정 검사). ROS 를 import 하지 않음 |
| [`test_speed_policy.py`](test_speed_policy.py) | 요구사항 = 테스트 (16개) |
| [`safety_speed_node.py`](safety_speed_node.py) | ROS 2 노드 — 마스크 구독, `/cmd_vel` · `/diagnostics` · `/speed_hint` 발행 |
| [`fake_mask_pub.py`](fake_mask_pub.py) | Isaac Sim 없이 시나리오 마스크 발행 (빈 통로 → 사람 → 깜빡임 → 가까움 → 끊김 → 복구) |

### 실행

```bash
cd 02-sil-hil/day06-isaac-ros-segmentation/practice
python3 -m pytest -q                                    # ① 로직 테스트 (ROS 필요 없음)

source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=88 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST   # 다른 로봇 · 짝 PC 와 섞이지 않게
python3 safety_speed_node.py &                          # ② 노드
python3 fake_mask_pub.py                                # ③ 시나리오 재생 (약 22초)
ros2 run rqt_runtime_monitor rqt_runtime_monitor        #    상태 보기
```

Isaac Sim 과 함께: 6-4 장면 Play → UNet launch → `python3 safety_speed_node.py --ros-args -p use_sim_time:=true` (컨테이너면 `FASTDDS_BUILTIN_TRANSPORTS=UDPv4`).

### 결과 (✅ 2026-12-02)

**① 단위 테스트 16개 통과** — 그리고 테스트가 정말 버그를 잡는지 **로직을 일부러 망가뜨려(돌연변이 테스트)** 확인:

| 일부러 넣은 버그 | 잡은 테스트 |
|---|---|
| 가속도 확인 없이 즉시 적용 | 3개 실패 (첫 출발 · 깜빡임 · 히스테리시스) |
| 히스테리시스 제거 | 1개 실패 |
| 끊김 뒤 재확인 제거 | 1개 실패 |
| 감속 한계를 가속 한계로 바꿔치기 | 1개 실패 (비상 감속) |

**② 시나리오 재생 (10 Hz 마스크 · 노드 · 기록)**

| 시각 | 입력 | 상태 | `/cmd_vel` | 확인 |
|---|---|---|---|---|
| 0 ~ 1.3 s | 빈 통로 | WAIT → CLEAR | 0 → 5프레임 확인 후 출발 | ✅ |
| 1.3 ~ 3 s | 빈 통로 | CLEAR | 0.06 → 0.50 (0.3 m/s² 로 가속) | ✅ |
| 4.6 s | 멀리 1명 | PEOPLE | 0.50 → 0.30 즉시 | ✅ |
| 7 ~ 10 s | 1명 ↔ 0명 깜빡임 | PEOPLE 유지 | 0.30 유지 (빨라지지 않음) | ✅ |
| 10.6 s | 사람 비율 0.17 | STOP_NEAR (WARN) | 0 | ✅ |
| 12 ~ 14 s | 비율 0.12 | STOP_NEAR 유지 | 0 (히스테리시스) | ✅ |
| 15 s | 사람 없음 | CLEAR | 확인 후 재출발 | ✅ |
| 18.5 s | **인식 끊김** | STOP_STALE (**ERROR**) | 0.50 → 0 | ✅ |
| 19.1 s | 복구 | WAIT → CLEAR | 확인 후 재출발 | ✅ |
| 종료 (Ctrl+C) | — | — | **마지막에 0.0 발행** | ✅ |

### 실제로 돌려서 찾은 버그 2개 (단위 테스트로는 못 잡음)

| 증상 | 원인 | 고침 |
|---|---|---|
| 상태가 바뀌는 순간 노드가 죽음 `ValueError: Logger severity cannot be changed between calls.` | rclpy 는 **같은 코드 줄**에서 로그 수준(info/warn/error)을 바꿔 부르면 오류 | 수준마다 호출 줄을 따로 둠 |
| Ctrl+C 로 끄면 정지 명령이 안 나감 `RCLError: Failed to publish: publisher's context is invalid` | rclpy 기본 신호 처리가 Ctrl+C 때 통신을 먼저 닫음 → 로봇은 마지막 속도로 계속 감 (Day 05 함정과 같은 결과) | `rclpy.init(signal_handler_options=SignalHandlerOptions.NO)` 로 직접 처리 → 정지 명령 후 종료 |

> [!IMPORTANT]
> **"테스트 통과 = 끝"이 아니다.** 로직은 단위 테스트로, 통합 동작(로그 · 종료 · 통신)은 실제 실행으로 따로 확인해야 한다.

### 생각해 볼 설계 숫자 — 인식이 끊겼을 때 얼마나 더 가나

끊김을 알아채는 데 `timeout` 만큼 걸리고, 그동안 로봇은 계속 달린 뒤 감속한다.

```
블라인드 거리 = v · timeout + v² / (2 · max_decel)
            = 0.5 × 1.0 + 0.5² / (2 × 1.5) ≈ 0.58 m
```

`timeout` 을 0.3 s 로 줄이면 약 0.23 m. 대신 인식이 잠깐 흔들려도 멈추는 일이 잦아진다 → **안전 거리와 가동률의 균형**이 실제 튜닝 포인트. 실제 로봇에서는 카메라 시야 끝까지의 거리보다 블라인드 거리가 충분히 짧아야 한다.

---

## 6-2 자습 과제 · rosbag 회귀 테스트

**상황** 감속 노드를 고칠 때마다 Isaac Sim 을 띄워 눈으로 확인할 수는 없다. 현장 팀은 "기준 녹화"를 두고 코드 변경 후 같은 입력에서 같은 결정이 나오는지 자동으로 비교한다.

**해야 할 것**
1. 6-4 장면(UNet 실행)에서 `/unet/raw_segmentation_mask` 를 30초 이상 녹화 — Worker 를 Carter 앞으로 옮겨 가며.
2. 녹화를 재생하며 `safety_speed_node` 의 `/speed_hint` (또는 `/cmd_vel`) 를 기록 → 기준 결과 파일로 저장.
3. 스크립트 하나로 "재생 → 기록 → 기준과 비교 → 다르면 실패"를 자동화.

**합격 기준**
- [ ] 같은 코드로 3번 돌려 3번 모두 "같음" (재현성)
- [ ] `confirm_frames` 를 5 → 1 로 바꾸면 "다름"으로 실패
- [ ] 비교는 시각이 아니라 **프레임 순서 기준** (재생 속도가 달라도 같은 결과)

<details><summary>힌트</summary>

- `ros2 bag record /unet/raw_segmentation_mask -o mask_bag` · `ros2 bag play mask_bag --clock` + 노드에 `use_sim_time:=true`
- 녹화에 타이밍이 섞이므로, 더 단단하게 하려면 bag 을 직접 읽어(`rosbag2_py`) 마스크를 `SpeedPolicy` 에 프레임 시각과 함께 넣고 결과를 비교 — ROS 실행 없이 pytest 로 돌릴 수 있다.
- 기준 파일은 JSON 줄 단위 (`{"frame": 12, "state": "PEOPLE", "target": 0.3}`) 가 diff 보기 쉽다.
</details>

## 6-3 자습 과제 · 화면 영역별 감속

**상황** 통로 옆 선반 뒤에서 일하는 사람 때문에 로봇이 계속 느려진다. 진행 방향 앞의 사람에게만 강하게 반응하게 하고 싶다.

**해야 할 것**
- 화면을 **앞쪽(가운데 아래)** · **옆쪽** 영역으로 나누고, 영역마다 다른 속도표 · 정지 기준을 적용.
- 사람 덩어리의 **아래쪽 끝 y 좌표**(발 위치 ≈ 거리)도 판단에 써 보기.

**합격 기준**
- [ ] 옆쪽에만 사람이 있으면 0.3 m/s 이상 유지, 앞쪽에 사람이 있으면 기존처럼 감속 · 정지
- [ ] `test_speed_policy.py` 의 기존 테스트 16개가 그대로 통과 (기존 동작을 깨지 않음)
- [ ] 영역 경계에 선 사람이 깜빡여도 속도가 출렁이지 않음 (테스트로 증명)
- [ ] `fake_mask_pub.py` 에 '옆쪽 사람' 구간을 추가해 실제 실행으로 확인

<details><summary>힌트</summary>

- `cv2.connectedComponentsWithStats` 의 `stats` 에 덩어리마다 x · y · w · h 가 있다 → 아래쪽 끝 = `y + h`.
- 로직은 `count_people` 이 `people` 하나 대신 `(front_people, side_people, max_front_ratio)` 를 돌려주게 바꾸고, `SpeedPolicy.on_perception` 이 이를 받도록 확장.
- 카메라가 아래로 기울어 있으면 화면 아래쪽 = 가까움. Isaac Sim 의 Carter 카메라 높이 · 각도로 "아래 끝 y → 거리" 표를 직접 재서 만들어 볼 수 있다.
</details>
