# Day 03 · 로봇 에셋 가져오기 — URDF 로봇으로 S자 코스 자율주행

[← Day 02](../day02-first-robot/README.md) · [전체 지도](../../README.md) · [Day 04 →](../day04-integration-mission/README.md)

> **공식 과정** Ingesting Robot Assets — URDF · 3D 모델을 Isaac Sim 에셋으로
> **오늘의 질문** 남이 만든 로봇(URDF)을 시뮬레이터로 가져와, 센서로 보고 스스로 달리게 하려면?
>
> ℹ️ 이 날의 강의 PDF 는 로컬에 없어 **내 실습 기록 위주**로 정리했습니다. 강의 자료를 받으면 개념 부분을 보강합니다.

## 한눈에

<div class="grid cards" markdown>

-   **11.87 s**

    S자 코스 랩 · 최고 1.6 m/s · 충돌 0 ✅

-   **24.43 → 11.87 s**

    첫 자율주행(0.7 m/s) 대비 절반 ✅

-   **2.0 m/s 이상 ❌**

    S자 코너에서 스핀아웃 — 상한을 1.6 m/s 로

</div>

![S자 코스 랩 기록](assets/lap_times.svg)

> [!WARNING]
> **오늘의 함정** — Script Editor 스크립트들은 같은 전역 변수 공간을 씀 — 상수 이름이 겹치면 서로 덮어씀 (`AD_` · `LR_` 접두어).


## 한 장 요약

```mermaid
flowchart LR
    U["📄 URDF<br/>carter.urdf + 메시"] -->|URDF Importer| A["🤖 carter.usd<br/>관절 · 바퀴 · 센서"]
    A --> C["🏁 S자 코스<br/>원통 · 원뿔 장애물"]
    C --> R["📡 ROS 2<br/>/clock /tf /scan /rgb"]
    R --> V["🖥️ RViz2<br/>라이다 + 코스 마커"]
    C --> AD["🚗 자율주행<br/>경로계획 + Pure Pursuit"]
    AD --> LR["⏱️ 랩 타이머<br/>시간 · 충돌 기록"]
```

## URDF → USD

| 개념 | 한 줄 |
|---|---|
| URDF (Unified Robot Description Format) | 링크(몸체) + 조인트(관절) + 메시 경로를 적은 XML. ROS 표준 로봇 설명 |
| URDF Importer | URDF → USD 변환. 링크는 Rigid Body, 조인트는 Physics Joint + Drive 로 |
| 질량이 없으면 | 밀도 1000 kg/m³(물)로 계산 → 비현실적으로 무거워짐 (Day 02 와 같은 함정) |

- 연습: Day 02 의 `SimpleRobot` (USD) 를 거꾸로 URDF 로 다시 씀 → 링크 8개 · 조인트 7개, 관성은 박스 · 원기둥 공식으로 직접 계산 ([`simplerobot.urdf`](../day02-first-robot/code/simplerobot.urdf)). ⚠️ XML · 트리 구조만 검사, 다시 임포트해 보지는 않음.
- 가져온 Carter: 바퀴 반지름 0.24 m, 바퀴 간격 0.62 m, 관절 `left_wheel` · `right_wheel`.

## ROS 2 그래프 · RViz2

[`ros2_setup.py`](code/ros2_setup.py) 하나로 그래프를 만든다.

| 토픽 | 타입 | 내용 |
|---|---|---|
| `/clock` | `rosgraph_msgs/Clock` | sim time |
| `/tf` | TF | `World → chassis_link → {Lidar, RGB_Sensor}` |
| `/scan` | `sensor_msgs/LaserScan` | frame `Lidar` |
| `/rgb` | `sensor_msgs/Image` | 640 × 480 |
| `/course_markers` | `visualization_msgs` | 장애물 · 목표 · 출발선 (ROS 노드 [`course_markers.py`](code/course_markers.py)) |

- Day 02 와 달리 `/tf` 가 있어서 RViz Fixed Frame 을 `World` 로 → 로봇이 지도 위에서 움직이는 모습으로 보임.
- [`lidar_view.py`](code/lidar_view.py): Isaac Sim 안에서 레이더처럼 라이다를 보는 창 (거리별 색, 가장 가까운 장애물 표시).

---

## 확장 실습 — 자율주행 + 랩 타이머 (✅ 측정으로 확인)

```mermaid
flowchart LR
    P["경로 미리 계산<br/>벽에서 멀수록 비용 ↓<br/>→ 통로 가운데"] --> PP["Pure Pursuit<br/>앞쪽 점을 겨눔<br/>lookahead ≥ 1 m"]
    PP --> L["속도 제한<br/>코너에서 v·ω ≤ 1.2"]
    L --> CMD["Differential<br/>Controller"]
```

| 버전 | 최고 속도 | 기록 | 충돌 |
|---|---|---|---|
| 첫 자율주행 | 0.7 m/s | 24.43 s (경로 18.7 m) | 0 |
| 속도 올림 | **1.6 m/s** | **11.87 s** | 0 |
| 2.0 · 2.5 · 3.0 m/s | — | ❌ 완주 실패 | S자 코너에서 스핀아웃 |

**배운 것**
- 🔑 Carter 는 뒤쪽에 무게가 쏠리고 캐스터가 있어 2.0 m/s 이상에서 코너 뒤가 미끄러짐 → 코너 감속 · 급가속 방지 · 마찰 재질을 넣어도 실패 → 상한을 1.6 m/s 로 묶음.
- 🔑 Script Editor 에서 돌리는 스크립트들은 **같은 전역 변수 공간**을 씀 → `auto_drive.py` 의 `GOAL` 이 랩 타이머의 `GOAL` 을 덮어써서 도착을 못 잡음 → 상수에 `AD_` · `LR_` 접두어.
- 랩 시간은 **시뮬레이션 시간(물리 스텝 합)** 으로 잼 → PC 속도와 무관하게 공정.
- 로봇 카메라가 차체 앞부분에 가려 노면이 검게 나옴 → (0.3, 0, 0.6) 으로 올리고 10° 숙임.

| 코드 | 하는 일 |
|---|---|
| [`auto_drive.py`](code/auto_drive.py) | Start/Stop 창, 경로 계산 + Pure Pursuit, Cube 앞 1.35 m 에서 정지 |
| [`lap_recorder.py`](code/lap_recorder.py) | 출발 게이트 통과 → 타이머 시작, 벽 충돌 카운트, 골 존 도착 → `runs.csv` |
| [`circuit_theme.py`](code/circuit_theme.py) | 잔디 · 아스팔트 · 연석 · 타이어 배리어 · 관람석 (시각 전용, 기록 영향 없음 ✅) |
