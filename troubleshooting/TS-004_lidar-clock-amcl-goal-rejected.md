---
type: troubleshooting
id: TS-004
title: Nav2 목표가 바로 거절됨 — 라이다 시각이 /clock 보다 앞서 AMCL 이 스캔을 버림
date: 2026-12-07
project: general
tags: [isaac-sim, nav2, lidar, ros2, amr]
status: solved
related: [TS-002, TS-005]
---

# TS-004 · Nav2 목표가 바로 거절됨 — 라이다 시각이 /clock 보다 앞서 AMCL 이 스캔을 버림

Day 10 실습(14-4 SIL 자동 시험, `sil_delivery_test.py`)에서 Nova Carter 두 대를 Nav2 로 몰았다. 시험 스크립트는 로봇을 순간이동하고 큐브를 소환하는 데까지는 성공했다. 하지만 목적지를 보내자마자 **3번 모두 0.0 초 만에 거절**됐다. 원인은 세 겹이었다: ① prim 이름 → ② 라이다 시각 → ③ 저장 후 타임라인 정지.

## 증상

**① 처음 — 엔티티를 못 찾음**
```text
RuntimeError: /set_entity_state 실패: Entity '/World/nova_carter_ROS_1/chassis_link' does not exist
```

**② prim 경로를 고친 뒤 — 목적지가 바로 거절**
```text
[carter1] trial 1: goal (-4.0, 8.0)  nav=goal rejected   0.0s  cube-bin 0.04 m  → FAIL
[carter1] trial 2: goal (-1.5, -8.0)  nav=goal rejected   0.0s  cube-bin 0.03 m  → FAIL
[carter1] trial 3: goal (4.0, 12.0)  nav=goal rejected   0.0s  cube-bin 0.01 m  → FAIL
[carter1] PASS 0/3
```
```text
$ ros2 lifecycle get /carter1/bt_navigator
inactive [2]
$ ros2 lifecycle get /carter1/planner_server
inactive [2]
$ ros2 run tf2_ros tf2_echo map base_link   (/carter1/tf 로 리매핑)
Invalid frame ID "map" passed to canTransform argument target_frame - frame does not exist
```

**③ 시각 비교 — 라이다만 약 160 초 앞섬**
```text
/clock            183   186
/carter1/scan     345   349     ← header.stamp.sec
/carter1/odom     187   189
```

**④ 고친 뒤 "다른 이름으로 저장"하고 다시 시험 — 시간 초과와 가짜 성공**
```text
[carter1] trial 1: goal (-4.0, 8.0)  nav=timeout 150.0s  ...  → FAIL
[carter1] trial 2: goal (-1.5, -8.0)  nav=timeout 150.0s ...  → FAIL
[carter1] trial 3: goal (4.0, 12.0)  nav=status 4   0.1s  ...  → PASS   ← 16 m 를 0.1 초에?
```
이때 로봇은 90 초 동안 `(-4.00, -4.00)` 에서 움직이지 않았고, `/carter1/cmd_vel` 구독자는 0 개였다.

## 환경
| 항목 | 값 |
|---|---|
| OS | Ubuntu 24.04.5 LTS · RTX 5070 Ti Laptop GPU |
| 관련 소프트웨어 · 버전 | Isaac Sim 5.1.0-rc.19 · ROS 2 Jazzy · Nav2 (네임스페이스 `carter1` · `carter2`) · `ROS_DOMAIN_ID=27` |
| 장면 | `warehouse_test_scene.usd` + Nova Carter 2대 (XT-32 RTX 라이다 · `ROS2RtxLidarHelper`) |

## 원인
- **① prim 이름 불일치** — 장면의 로봇은 `/World/rova_carter_ROS2_namespace` 였는데 시험 스크립트는 `/World/nova_carter_ROS_1` 을 찾았다. `/set_entity_state` 는 prim 경로로 엔티티를 찾기 때문에 실패했다.
- **② 라이다 시각이 시뮬레이션 시계와 따로 감** — 이 로봇의 라이다 헬퍼(`ros2_rtx_lidar_helper`)에 `inputs:resetSimulationTimeOnStop` 이 꺼져 있었다. Stop → Play 를 하면 `/clock` 과 odom 은 0 부터 다시 센다. 그런데 라이다는 앱이 켜진 뒤 흐른 시간을 그대로 써서 약 160 초 앞섰다.
  → AMCL 이 "미래에서 온" 스캔을 TF 로 변환하지 못해 전부 버림 → `map → odom` TF 를 못 냄 → 전역 코스트맵을 활성화하지 못해 `planner_server` 와 `bt_navigator` 가 `inactive` → 목표 거절.
  오전에 carter 두 대에서 같은 문제를 고쳤다. 하지만 로봇 prim 을 새로 가져오면서 설정이 다시 빠졌다 (`fullScan` 도 함께 빠짐).
- **③ 다른 이름으로 저장하자 타임라인이 정지** — 브리지에서 `save_as_stage_async` 를 부른 뒤 시뮬레이션이 Stop 상태(시간 0)가 됐다. 정지 상태에서는 Action Graph 가 돌지 않으므로 `cmd_vel` 구독자가 없고, 로봇은 명령을 받지 못한다. 시계가 멈춘 상태라 Nav2 도 이상한 결과(0.1 초 "성공")를 냈다.

## 해결
```python
# Isaac Sim (Script Editor 또는 브리지) — 로봇마다 라이다 헬퍼 두 값 켜기
p = stage.GetPrimAtPath("/World/<로봇>/chassis_link/sensors/XT_32/ActionGraph/ros2_rtx_lidar_helper")
for n in ["inputs:fullScan", "inputs:resetSimulationTimeOnStop"]:
    (p.GetAttribute(n) or p.CreateAttribute(n, Sdf.ValueTypeNames.Bool)).Set(True)
# 그다음 Stop → Play (헬퍼 설정은 Play 할 때 반영됨)
```
```bash
# Nav2 를 다시 세우기 (로봇마다)
ros2 service call /carter1/lifecycle_manager_navigation/manage_nodes   nav2_msgs/srv/ManageLifecycleNodes "{command: 3}"   # RESET
ros2 service call /carter1/lifecycle_manager_localization/manage_nodes nav2_msgs/srv/ManageLifecycleNodes "{command: 3}"
ros2 service call /carter1/lifecycle_manager_localization/manage_nodes nav2_msgs/srv/ManageLifecycleNodes "{command: 0}"   # STARTUP
ros2 topic pub --once /carter1/initialpose geometry_msgs/msg/PoseWithCovarianceStamped \
  '{header: {frame_id: map}, pose: {pose: {position: {x: -4.0, y: -4.0}, orientation: {z: 0.7071068, w: 0.7071068}}}}'
ros2 service call /carter1/lifecycle_manager_navigation/manage_nodes   nav2_msgs/srv/ManageLifecycleNodes "{command: 0}"
```
- ① 은 시험 스크립트의 `ROBOTS["carter1"]["prim"]` 을 실제 경로로 바꿔서 해결.
- ③ 은 저장한 뒤 다시 ▶ Play 하고, 위 명령으로 Nav2 를 다시 세워서 해결.

## 확인 방법
- 시각: `clock 2 · scan 3 · odom 4` (1~2 초 차이, 라이다 10 Hz 주기 안) ✅
- `ros2 lifecycle get /carter1/bt_navigator` → `active [3]`, AMCL 위치 `(-3.99, -3.99)` ✅
- 같은 시험 다시: `[carter1] PASS 3/3` (24.0 · 14.8 · 39.3 s) ✅

## 시도했지만 안 된 것
- `initialpose` 만 다시 보내기 — 스캔이 계속 버려져서 `map` 프레임이 생기지 않았다.
- (14-4 강의) `/reset_simulation` 으로 처음 상태 만들기 — 시계가 0 으로 돌아가 Nav2 가 `Detected jump back in time` 을 겪는다 (강사 PC 에서 3번 중 2번 실패). 그래서 시험 스크립트는 로봇만 순간이동한다.

## 재발 방지
- 로봇 prim 을 새로 가져오면 라이다 헬퍼의 두 값(`fullScan` · `resetSimulationTimeOnStop`)부터 확인한다.
- 시험 전에 세 시각을 한 줄로 비교한다:
  `echo "$(ros2 topic echo --once --field clock.sec /clock) $(ros2 topic echo --once --field header.stamp.sec /carter1/scan) $(ros2 topic echo --once --field header.stamp.sec /carter1/odom)"`
- 장면을 저장한 뒤에는(특히 다른 이름으로 저장) Play 상태와 `cmd_vel` 구독자 수(`ros2 topic info /carter1/cmd_vel`)를 확인한다.
- "goal rejected" 가 0 초 만에 나오면 Nav2 노드의 lifecycle 상태와 `map` TF 부터 본다.

## 검색 키워드
`goal rejected`, `Invalid frame ID "map"`, `inactive [2]`, `resetSimulationTimeOnStop`, `fullScan`, `ROS2RtxLidarHelper`, `Entity ... does not exist`, `set_entity_state`
