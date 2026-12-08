# Day 10 · Nav2 두 대와 SIL 자동 시험 — 지도 · Simulation Interfaces · 챌린지

[← Day 09](../day09-ros2-sensors-teleop/README.md) · [DLI 3 모듈](../README.md) · [Day 11 →](../day11-isaac-manipulation/README.md) · [전체 로드맵](../../README.md)

> 공식 과정: 14-1 창고 지도(Occupancy Map) · 14-2 로봇 두 대 Nav2 · 14-3 Simulation Interfaces · 14-4 SIL 자동 시험 · 14-5 챌린지
> **오늘의 질문** — 시뮬레이터를 ROS 2 서비스로 조종할 수 있으면, "로봇이 큐브를 싣고 목적지까지 간다"를 사람 없이 몇 번이고 시험할 수 있을까?

## 한눈에

<div class="grid cards" markdown>

-   **챌린지 7/7 단계 · 42번 시험 PASS**

    ① carter2 시험 고리 ~ ⑦ limo 가 큐브를 밀어 상자에 떨어뜨리기까지 ✅

-   **라이다 시각 +160 s → 목표 0 초 거절**

    라이다만 Stop/Play 때 시계가 0 으로 안 돌아가 AMCL 이 스캔을 전부 버림 ✅ ([TS-004](../../troubleshooting/TS-004_lidar-clock-amcl-goal-rejected.md))

-   **RenderProduct 51 → 2 · 48.5 → 59.4 fps**

    Play 할 때마다 쌓이던 라이다 렌더 대상을 정리하자 화면 끊김이 사라짐 ✅ ([TS-005](../../troubleshooting/TS-005_lidar-renderproduct-buildup.md))

</div>

![carter1 같은 목적지 주행 시간 — 테이블을 길목으로 옮기면](assets/table_detour_time.svg)

지도에 없는 테이블을 길목에 놓아도 Nav2 는 라이다만으로 돌아서 갔다. 대신 (-4, 8) 까지 24.0 → 30.1 s 로 약 25 % 더 걸렸다 (②, 두 조건 모두 3/3 PASS).

> [!WARNING]
> **오늘의 함정** — 시뮬레이터 상태를 바꾼 뒤(Stop/Play · 저장 · 엔티티 삭제)에는 시험 대상(Nav2)까지 같이 흔들린다. 라이다 시각이 어긋나거나(TS-004), 저장 직후 타임라인이 멈추거나, 관절 로봇을 지우면 **다른 로봇의 바퀴까지** 멈춘다(TS-006). 세 경우 모두 시계와 odom 은 계속 나와서 겉으로는 "Nav2 실패"로만 보인다.

![Demo_table_1 위에 소환한 limo 와 테이블 큐브 (Isaac Sim 뷰포트)](assets/10-5_limo_on_table.jpg)

## 한 장 요약

```mermaid
flowchart LR
    subgraph SIM["Isaac Sim (Sim Control 확장)"]
        W["창고 장면<br/>carter1 · carter2 · 테이블 2개"]
    end
    subgraph TEST["SIL 시험 스크립트 (Python · rclpy)"]
        A["① 처음 상태로<br/>/set_entity_state<br/>/delete_entity"] --> B["② 조건 만들기<br/>/spawn_entity 큐브<br/>테이블 옮기기"]
        B --> C["③ 실행<br/>Nav2 navigate_to_pose"]
        C --> D["④ 판정<br/>/get_entity_state<br/>큐브가 상자 안?"]
        D --> E["⑤ 통과율 · JSON"]
        E -.->|"다음 시험"| A
    end
    TEST <-->|"ROS 2 서비스 · 액션"| SIM
    N["Nav2 × 2<br/>(네임스페이스 carter1 · carter2)"] <-->|"/scan · /odom · /cmd_vel"| SIM
    C --> N
```

## 수업 흐름

| 강의 | 한 일 | 핵심 |
|---|---|---|
| 14-1 창고 지도 | Isaac Sim **Occupancy Map** 으로 장면에서 바로 2D 지도(`warehouse_test_scene.png/.yaml`, 0.05 m/칸)를 만듦 | 로봇 · 테이블처럼 **움직일 물체는 Deactivate 하고** 만든다 — 지도에 찍히면 그 자리가 영원히 막힘 |
| 14-2 로봇 두 대 Nav2 | `multi_carter_nav2.launch.py` 로 로봇마다 Nav2 한 벌 (`/carter1/…` · `/carter2/…`) | 네임스페이스로 토픽을 나눔. Jazzy 에는 Nova Carter 설명 패키지가 없어 라이다 정적 TF 로 대신. `fastdds.xml`(UDP) |
| 14-3 Simulation Interfaces | ROS 2 표준 서비스로 시뮬레이터 조종: `/spawn_entity` · `/delete_entity` · `/get_entity_state` · `/set_entity_state` · `/set_simulation_state` · `/step_simulation` · `/simulate_steps`(액션) | 응답의 `result.result` 를 항상 확인 (1 = OK) |
| 14-4 SIL 자동 시험 | `sil_delivery_test.py`: 상자에 큐브 소환 → Nav2 로 목적지 → 큐브가 아직 상자 안인지 → 통과율 | `/reset_simulation` 은 시계를 0 으로 되돌려 Nav2 가 흔들림 (강사 PC 3번 중 2번 실패) → 로봇만 순간이동 |
| 14-5 챌린지 | 7 단계 (아래 자습) | 결과는 JSON 으로 남기고 통과율로 비교 |

<details><summary>💡 왜 "처음 상태로" 가 시뮬레이터만으로는 부족한가?</summary>

SIL(Software-in-the-Loop) 시험의 대상은 Nav2 같은 **소프트웨어**다. 시뮬레이터를 되돌려도 Nav2 의 AMCL 위치 · TF 버퍼 · 코스트맵에는 지난 시험의 흔적이 남는다. 그래서 시험 스크립트는 로봇을 순간이동한 뒤 `initialpose` 를 다시 보내고 코스트맵을 비운다. 시계를 되돌리는 리셋은 TF 버퍼를 통째로 흔들기 때문에 쓰지 않는다.
</details>

## 실습에서 직접 바꾼 것 (오전)

| 문제 | 조치 | 결과 |
|---|---|---|
| 라이다가 60° 조각으로 와서 스캔 하나의 유효점이 평균 36 개 (절반은 0 개) | 라이다 헬퍼 `fullScan = True` | 한 바퀴 단위, 유효점 약 300 개 ✅ |
| AMCL 이 스캔을 너무 안 믿음 | `carter_nav2_params.yaml`: `z_hit` 0.5 → 0.9, `z_rand` 0.5 → 0.1 | 위치가 통째로 틀어지는 일은 없어짐 ✅ |
| 라이다가 로봇 자기 몸(앞 상자 0.59~0.73 m)을 장애물로 찍음 | `pointcloud_to_laserscan` `range_min` 0.8 · 높이 -0.4~0.3 m · 360° | 자기 몸 점 제거 ✅ |
| 주행 중 0.3~0.8 m 서서히 밀리는 오차 | — | ⚠️ 남음: 지도에 없는 물체(테이블), 아래쪽 절반이 특징 없는 구역 |

## 막힌 것

- 시험 목적지가 0 초 만에 거절 — prim 이름 불일치 → 라이다 시각 +160 s → 저장 후 타임라인 정지 → [TS-004](../../troubleshooting/TS-004_lidar-clock-amcl-goal-rejected.md)
- 시험 중 화면이 뚝뚝 끊김 — 라이다 RenderProduct 51 개 누적, 실행 중에 지우면 라이다까지 멈춤 → [TS-005](../../troubleshooting/TS-005_lidar-renderproduct-buildup.md)
- 재생 중 limo 를 지우자 carter 두 대의 바퀴가 모두 멈춤 → [TS-006](../../troubleshooting/TS-006_delete-articulation-invalidates-physx-view.md)

## 자습

- [🏋️ 14-5 챌린지 ①~⑦ 풀이 — 시험 고리 · 테이블 · 큐브 두 개 · 동시 실행 · 단계 진행 · 상대 테이블 · limo 밀기](practice/)

## 해 볼 것

- [ ] `carter_nav2_params.yaml` 의 `inflation_radius` 를 바꿔 (4, 12) 좁은 통로 통과 시간이 어떻게 변하는지 JSON 으로 비교 (하나만 바꿔서)
- [ ] ⑦ limo 미는 속도(`--speed`)를 0.2 · 0.4 · 0.6 m/s 로 바꿔 큐브가 상자 중심에서 얼마나 떨어지는지
- [ ] 남은 AMCL 드리프트 0.3~0.8 m — 지도에 테이블을 넣은 지도와 뺀 지도로 같은 경로를 비교
