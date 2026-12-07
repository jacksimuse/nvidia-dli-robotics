# Day 10 자습 · 14-5 챌린지 ①~⑦ 풀이 — SIL 자동 시험 넓히기

[← Day 10 노트](../README.md) · [자습 방법](../../../PRACTICE.md)

> **상황** 창고에서 AMR 두 대가 상자(KLT)에 부품(큐브)을 싣고 나른다. 수업의 SIL 시험(`sil_delivery_test.py`)은 "로봇 한 대 · 큐브 한 개 · 정해진 목적지"만 시험한다. 실제 현장처럼 **배치가 바뀌고 · 짐이 늘고 · 두 대가 동시에 다니고 · 다른 로봇이 짐을 실어 주는** 경우까지 같은 틀로 시험하고, 결과를 JSON 과 통과율로 남긴다.

## 한눈에

<div class="grid cards" markdown>

-   **7 단계 · 42 번 시험 전부 PASS**

    결과 JSON 14 개 (`results/`) ✅

-   **120 프레임 = 정확히 2.00 s**

    일시정지 후 `/simulate_steps 120` → 시뮬레이션 시간 2.0 s, 멈춘 동안 큐브 이동 0.00 mm ✅

-   **limo 밀기 → 상자 중심 0.01~0.12 m**

    테이블 1.19 m 에서 떨어진 큐브가 3/3 상자 안, 내려놓는 곳까지 실은 채 18.6 s ✅

</div>

| 단계 | 할 일 | 내 풀이 | 결과 |
|---|---|---|---|
| ① | carter2 시험 고리 완성, 내려놓는 곳 (7.5, -1.0) · -90° | `GOALS["carter2"]` 수정, 실제 prim 경로로 | ✅ 3/3 (7.9~8.9 s) |
| ② | Demo_table_1 · 2 를 다른 자리 · 방향으로 옮긴 뒤 시험 | `--table NAME=x,y,yaw` → `/set_entity_state` | ✅ carter1 3/3 · carter2 3/3 |
| ③ | 한 번의 시험에서 상자에 큐브 두 개, 판정도 두 개 | `--cubes N` — 칸 나눠 소환 · 큐브마다 판정 | ✅ 3/3 · 3/3 |
| ④ | 두 로봇 모두 큐브 두 개, 동시에 | 프로세스 두 개 병렬 (터미널 두 개와 같음) | ✅ 3/3 · 3/3 (106 s 동안 겹쳐 주행) |
| ⑤ | 단계 진행: 소환 → 일시정지 → 120 프레임 → 상태 확인 | `sil_step_test.py` (새로 작성) | ✅ 3/3 · 3/3 |
| ⑥ | 각 로봇을 상대 로봇의 테이블로 (큐브 1 · 2 개) | `--to-table NAME` — 테이블 좌표를 `/get_entity_state` 로 읽어 목적지 계산 | ✅ 4 번 실행 모두 3/3 |
| ⑦ | limo 를 테이블 위에 소환해 큐브를 밀어 carter 상자에 떨어뜨리기 | `sil_limo_push_test.py` (새로 작성) | ✅ 3/3 |

> [!NOTE]
> 수업 스크립트 `sil_delivery_test.py` · `multi_carter_nav2.launch.py` 는 강의 자료라 올리지 않는다. 아래에는 **내가 추가한 함수만** 적었다. 새로 쓴 `sil_step_test.py` · `sil_limo_push_test.py` 는 수업 스크립트의 `SilTest` 클래스를 가져다 쓴다. 그래서 같은 폴더에 **아래 ②③⑥ 의 함수를 추가한** 수업 스크립트가 있어야 돌아간다 (`spawn_cube(…, slot, n_slots)` · `delete_cubes()` · `self.cubes`).

---

## 준비 (모든 단계 공통)

```bash
# Isaac Sim: warehouse 장면 + Sim Control 확장 (scripts/isaac-sim-ros.sh), ▶ Play
# Nav2 두 벌
source /opt/ros/jazzy/setup.bash && export ROS_DOMAIN_ID=27
ros2 launch multi_carter_nav2.launch.py use_rviz:=false
```
시험 전에 확인한 세 가지 (안 하면 [TS-004](../../../troubleshooting/TS-004_lidar-clock-amcl-goal-rejected.md) 처럼 0 초 거절):
- 스크립트의 `ROBOTS[...]["prim"]` = 장면의 실제 로봇 경로 (이 날은 `/World/rova_carter_ROS2_namespace`, `…_01`)
- 두 로봇 라이다 헬퍼 `fullScan` · `resetSimulationTimeOnStop` = True
- `clock · scan · odom` 시각이 1~2 초 안, `ros2 lifecycle get /carterN/bt_navigator` = `active [3]`

## ① carter2 시험 고리

```python
GOALS = {
    ...
    # 챌린지 ①: carter2 의 내려놓는 곳 = (7.5, -1.0), 방향 -90°
    "carter2": [(7.5, -1.0, -math.pi / 2)],
}
```
출발점 (7.0, -1.0, +90°) 에서 0.5 m 옆이지만 **방향이 반대**다. 먼 거리보다 "좁은 곳에서 180° 돌아설 때 큐브가 떨어지지 않는가"를 보는 시험이다.
```text
[carter2] trial 1: goal (7.5, -1.0)  nav=status 4   7.9s  cube-bin 0.04 m  → PASS
[carter2] PASS 3/3
```

## ② 테이블을 옮긴 뒤 시험

테이블은 14-1 지도에서 뺐으므로, 옮기면 Nav2 는 **지도에 없는 장애물을 라이다만으로** 피해야 한다.
```python
def place_table(self, name, x, y, yaw_deg):
    entity = name if name.startswith("/") else f"/World/{name}"
    before = self.pose(entity)
    req = SetEntityState.Request(entity=entity)
    req.state.header.frame_id = "world"
    req.state.pose.position.x, req.state.pose.position.y, req.state.pose.position.z = x, y, before[2]  # 높이는 그대로
    req.state.pose.orientation.z, req.state.pose.orientation.w = yaw_quat(math.radians(yaw_deg))
    self.call("set_entity_state", req)
    ...  # 다시 읽어서 before → after 출력 · JSON 에 "tables" 로 기록
```
```bash
python3 sil_delivery_test.py --robot carter1 --trials 3 \
  --table Demo_table_1=-4.0,3.0,45 --table Demo_table_2=7.0,1.6,30
```
| 목적지 | 테이블 원위치 | Demo_table_1 을 길목 (-4, 3) 45° 로 |
|---|---|---|
| (-4, 8) | 24.0 s | **30.1 s** (돌아감) |
| (-1.5, -8) | 14.8 s | 18.0 s |
| (4, 12) | 39.3 s | 47.6 s |

시험 뒤 테이블 위치가 그대로 → 밀고 지나간 게 아니라 돌아간 것 ✅

## ③ 큐브 두 개 · 판정 두 개

상자 51 × 47 cm, 큐브 약 6.5 cm. 큐브끼리 겹쳐 소환되면 튕겨 나가므로 칸을 나눈다.
```python
def spawn_cube(self, rng, offset, slot=0, n_slots=1):
    bx, by, bz = self.pose(ROBOTS[self.robot]["prim"] + "/small_KLT")
    sx = (slot - (n_slots - 1) / 2) * 0.18                   # x 로 0.18 m 간격 칸
    jx = offset if n_slots == 1 else min(offset, 0.02)       # 여러 개면 x 흔들림을 줄임
    ...
    req.initial_pose.pose.position.z = bz + 0.25 + 0.1 * slot  # 높이도 0.1 m 씩 엇갈림
```
판정은 큐브마다 (`in_bin = 거리 < 0.25 m and z > 상자 - 0.15`), **모두 IN 이어야 PASS**.
```text
[carter1] trial 1: goal (-4.0, 8.0)  nav=status 4  22.2s  /sil_cube 0.08 m IN  /sil_cube_1 0.09 m IN  → PASS
```
함께 고친 것: 실행이 끝나도 마지막 큐브가 남아, 다음 실행에서 로봇이 순간이동하면 **그 자리 바닥에 떨어져 쌓였다** (7 개 발견). 끝날 때 `delete_cubes()` (남기려면 `--keep-cubes`).

## ④ 두 로봇 동시에

```bash
python3 sil_delivery_test.py --robot carter1 --trials 3 --cubes 2 --out sil_result_ch4_carter1.json &
python3 sil_delivery_test.py --robot carter2 --trials 3 --cubes 2 --out sil_result_ch4_carter2.json &
wait
```
두 프로세스가 같은 `/spawn_entity` 를 같은 이름 `/sil_cube` 로 부르지만, `allow_renaming=True` 라 시뮬레이터가 `_1 · _2 · _3` 을 붙여 준다. 각자 받은 이름만 기억했다가 지우므로 남의 큐브를 지우지 않는다. 혼자 돌릴 때(③)와 주행 시간이 거의 같다 (carter1 22.5 · 14.3 · 34.7 s).

## ⑤ 단계 진행 — `sil_step_test.py`

```text
재생 중 큐브 소환 → /set_simulation_state 2 (일시정지)
  → 0.5 s 기다려도 큐브가 그대로인가 (정말 멈췄나)
  → /simulate_steps 120 (액션, 피드백으로 진행 프레임 수)
  → 큐브가 상자 안 · 속도 < 0.05 m/s · 시뮬레이션 시간이 120/60 = 2.0 s 만큼만 흘렀나
  → /set_simulation_state 1 (다시 재생 — 도중에 실패해도 finally 에서)
```
```text
[carter2] trial 1: paused=True drift=0.00 mm  steps 120/120  sim Δt 2.0 s (기대 2.00)
          /sil_cube z 0.54→0.28 v 0.00 IN  /sil_cube_1 z 0.67→0.28 v 0.00 IN  → PASS
```
- 힌트의 `/simulate_steps` 는 **액션**이고, 같은 일을 하는 서비스는 `/step_simulation` 이다 (`ros2 service list -t` · `ros2 action list -t` 로 확인).
- 재생 중에 `/simulate_steps` 를 부르면 실패한다 (`Calling with simulation unpaused will return OPERATION_FAILED`).
- `/set_simulation_state` 로 이미 그 상태면 `ALREADY_IN_TARGET_STATE`(101) 가 온다 — 실패로 보지 않는다.

## ⑥ 상대 로봇의 테이블로

```python
def table_goal(self, name, standoff):
    tx, ty, _ = self.pose(f"/World/{name}")                 # 테이블 좌표는 그때그때 읽음
    sx, sy, _ = ROBOTS[self.robot]["start"]
    d = math.hypot(tx - sx, ty - sy)
    ux, uy = (tx - sx) / d, (ty - sy) / d
    return (tx - ux * standoff, ty - uy * standoff, math.atan2(uy, ux))   # 중심 1.8 m 앞, 테이블을 바라봄
```
```bash
python3 sil_delivery_test.py --robot carter1 --to-table Demo_table_2 --cubes 1 &   # carter1 → carter2 쪽 테이블
python3 sil_delivery_test.py --robot carter2 --to-table Demo_table_1 --cubes 1 &   # carter2 → carter1 쪽 테이블
```
| 로봇 → 테이블 | 목적지 | 큐브 1 | 큐브 2 |
|---|---|---|---|
| carter1 → Demo_table_2 | (5.4, 0.8) | 3/3 · 21.4~21.8 s | 3/3 · 21.0~24.3 s |
| carter2 → Demo_table_1 | (-2.3, 2.4) | 3/3 · 33.6~**85.0** s | 3/3 · 35.6~**97.9** s |

carter2 는 동시에 달리는 carter1 과 길이 엇갈려 한 번씩 크게 늦었다 — 통과율은 같아도 **시간 분산**이 신호다.

## ⑦ limo 가 큐브를 밀어 carter 상자에 — `sil_limo_push_test.py`

```mermaid
flowchart LR
    A["carter1 출발점"] -->|"Nav2"| B["테이블 남쪽 1 m 앞"]
    B -->|"cmd_vel 도킹<br/>상자 위치를 보며"| C["상자 앞면이 테이블과 3 cm"]
    C --> D["큐브 · limo 를<br/>테이블 위에 (밀 줄 = 상자 x)"]
    D -->|"/limo1/cmd_vel 0.4 m/s<br/>큐브 z 감시"| E["큐브 낙하 → 상자"]
    E -->|"후진 · Nav2"| F["내려놓는 곳 (-1.5, -8)"]
```
잰 치수 (브리지로 Isaac Sim 에서 직접):

| 무엇 | 값 |
|---|---|
| 테이블 상판 높이 · 프레임 충돌체 | 1.19 m · `convexHull` (상판 아래로 못 들어감) |
| 상자(small_KLT) 중심 | carter 몸통 중심에서 **앞 0.315 m**, 윗면 0.415 m |
| limo 크기 · chassis_link 높이 | 0.32 × 0.22 × 0.25 m · 0.15 m |

- Nav2 는 장애물(테이블)에 이만큼 바짝 붙지 못한다 → 마지막 1 m 는 **상자의 실제 위치(`/get_entity_state`)를 보며 `cmd_vel` 로 도킹**. 상자 중심이 테이블 가장자리 0.26 m 바깥에 오면 정지.
- 도킹 오차는 "밀 줄"을 상자의 실제 x 에 맞춰 흡수한다.
- 큐브 z 가 테이블 높이 - 0.1 m 아래로 떨어지면 limo 를 바로 세운다 (limo 까지 떨어지지 않게).

```text
[carter1] trial 1: dock gap 0.27 m · push 3.1s · cube z 1.203→0.241  → 상자 IN (0.12 m)
[carter1] trial 1: → 내려놓는 곳 (-1.5, -8.0) nav=status 4 18.7s  cube 0.12 m IN  → PASS
[carter1] trial 2: dock gap 0.27 m · push 3.0s · cube z 1.203→0.275  → 상자 IN (0.01 m)
[carter1] trial 3: dock gap 0.27 m · push 3.1s · cube z 1.203→0.262  → 상자 IN (0.06 m)
[carter1] PASS 3/3
```

> [!WARNING]
> 처음 버전은 시험이 끝날 때 limo 를 `/delete_entity` 로 지웠다. 그러자 **carter 두 대의 바퀴가 모두 멈췄다** (`Simulation view object is invalidated … getDofPositionTargets`). 관절 로봇은 한 번만 소환하고 순간이동으로 다시 쓴다 → [TS-006](../../../troubleshooting/TS-006_delete-articulation-invalidates-physx-view.md)

## 결과 파일

| 파일 | 내용 |
|---|---|
| `results/sil_result_ch1_carter2.json` | ① |
| `results/sil_result_ch2_carter{1,2}.json` | ② (`tables` 에 옮기기 전 · 후 좌표) |
| `results/sil_result_ch3_carter{1,2}.json` | ③ (`cubes` 에 큐브별 판정) |
| `results/sil_result_ch4_carter{1,2}.json` | ④ |
| `results/sil_result_ch5_carter{1,2}.json` | ⑤ (`frozen_drift_m` · `sim_dt_s` · 큐브 속도) |
| `results/sil_result_ch6_carter{1,2}_c{1,2}.json` | ⑥ |
| `results/sil_result_ch7_carter1.json` | ⑦ (도킹 간격 · 큐브 z 궤적 · 두 번 판정) |

## 자습 과제

> [!NOTE]
> 아래는 아직 안 한 것 ⏳

- [ ] **⑦ 을 carter2 로** — Demo_table_2 는 30° 돌아가 있다. 테이블 방향에 맞춰 접근 방향 · 밀 방향을 계산하도록 일반화 (지금은 0° 테이블 남쪽 가장자리만)
- [ ] **실패를 일부러 만들기** — `--bin-gap 0.45` (상자를 멀리) · `--speed 0.15` (너무 느리게) 로 FAIL 이 제대로 나는지. 판정이 "항상 PASS"면 시험이 아니다
- [ ] **⑥ 시간 분산 줄이기** — 두 로봇이 엇갈리는 구간에서 한쪽이 기다리게 하는 규칙(우선순위)을 넣고 carter2 최대 시간이 줄어드는지

<details><summary>힌트</summary>

- 테이블 방향은 `/get_entity_state` 의 orientation 에서 yaw 를 구하고, 가장자리 법선 벡터를 회전시키면 된다.
- 판정 기준을 바꾸지 말고 조건만 바꿔라. 기준까지 바꾸면 무엇이 원인인지 모른다.
</details>
