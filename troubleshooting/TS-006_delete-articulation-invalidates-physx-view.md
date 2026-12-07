---
type: troubleshooting
id: TS-006
title: 재생 중 limo 를 delete_entity 로 지우자 모든 로봇이 멈춤 — PhysX simulation view 무효화
date: 2026-12-07
project: general
tags: [isaac-sim, sil, ros2, physx]
status: solved
related: [TS-004, TS-005]
---

# TS-006 · 재생 중 limo 를 delete_entity 로 지우자 모든 로봇이 멈춤 — PhysX simulation view 무효화

Day 10 챌린지 ⑦은 테이블 위의 limo 가 큐브를 밀어 carter 상자에 떨어뜨리는 시험이다. 시험이 끝날 때 `/delete_entity` 로 limo 를 지웠더니, 그 뒤 carter1 이 내려놓는 곳으로 가지 못하고 150 초 시간 초과로 실패했다.

## 증상
```text
[carter1] trial 1: dock gap 0.27 m · push 3.0s · cube z 1.203→0.272  → 상자 IN (0.04 m)
[carter1] trial 1: → 내려놓는 곳 (-1.5, -8.0) nav=timeout 150.0s  cube 0.04 m IN  → FAIL
```
- `/carter1/cmd_vel` 로 `-0.2 m/s` 를 직접 4 초 보내도 위치가 `y=-0.6660…` 에서 그대로였고, odom 도 바뀌지 않았다.
- `/carter2/cmd_vel` 도 마찬가지 — **모든 로봇**이 움직이지 않았다. 그런데 `/clock` 과 odom 발행은 계속됐다.
- Isaac Sim 로그(`~/.nvidia-omniverse/logs/Kit/Isaac-Sim Full/5.1/kit_*.log`)에 같은 오류가 수만 줄:
```text
[Error] [omni.physx.tensors.plugin] Simulation view object is invalidated and cannot be used again to call getDofPositionTargets
```
- 바로 앞의 로그:
```text
[Info] [isaacsim.ros2.sim_control.impl.simulation_control] Successfully deleted entity: /limo1
```

## 환경
| 항목 | 값 |
|---|---|
| OS | Ubuntu 24.04.5 LTS |
| 관련 소프트웨어 · 버전 | Isaac Sim 5.1.0-rc.19 · `isaacsim.ros2.sim_control` (Simulation Interfaces) · `omni.physx.tensors` |
| 장면 | Nova Carter 2대 + `/spawn_entity` 로 소환한 limo (`limo_ROS.usd`, `entity_namespace=limo1`) |

## 원인
- Nova Carter 의 `IsaacArticulationController` 같은 관절 로봇 제어 노드는 PhysX 의 **공용 simulation view**(텐서 API)를 통해 관절 목표를 읽고 쓴다.
- 재생 중에 **관절 로봇(articulation)** 하나를 지우면 이 view 가 무효화된다. 그러면 지운 limo 뿐 아니라 **다른 로봇들의 컨트롤러도** 관절 명령을 쓰지 못해 바퀴가 멈춘다.
- 시계와 odom 은 계속 나오기 때문에 겉으로는 "Nav2 시간 초과"처럼 보인다.
- 관절이 없는 강체 큐브는 지워도 문제가 없었다 (같은 날 `delete_entity` 를 수십 번 호출).

## 해결
- 복구: **Stop → Play** 로 simulation view 를 다시 만들고, Nav2 를 다시 세운다 (TS-004 의 명령).
- 시험 스크립트(`sil_limo_push_test.py`)를 바꿨다: limo 는 **처음에 한 번만 소환**하고, 시험마다 `/set_entity_state` 로 `<limo>/chassis_link` 를 순간이동한다. 시험이 끝나도 지우지 않고 테이블 위에 물려 둔다.
```python
def place_limo(self, x, y, z, yaw):
    if self.limo is None:
        self.limo = self.spawn(f"/{self.limo_ns}", LIMO_USD, x, y, z, yaw, ns=self.limo_ns)
    req = SetEntityState.Request(entity=f"{self.limo}/chassis_link")
    req.state.pose.position.z = z + 0.15      # limo chassis_link 높이
    ...
```

## 확인 방법
- Stop → Play 후 `/carter1/cmd_vel` 로 회전 명령을 보내자 위치가 바뀜 ✅
- 바꾼 스크립트로 3번 시험: `[carter1] PASS 3/3` (내려놓는 곳까지 18.5~18.7 s, 큐브는 상자 중심에서 0.05~0.12 m) ✅
- 시험 뒤 로그의 `invalidated` 오류 증가 0 건 (3 초 측정), carter2 와 limo 도 명령에 반응 ✅

## 시도했지만 안 된 것
- 시험 끝에 limo 를 지운 뒤 carter 후진시키기 — 바퀴가 이미 멈춘 상태라 후진도 되지 않았다.

## 재발 방지
- **재생 중에는 관절 로봇을 `delete_entity` 하지 않는다.** 치워야 하면 Stop 한 뒤 Stage 에서 지운다.
- 소환한 관절 로봇은 순간이동으로 다시 쓰고, 강체만 지운다.
- "시계와 odom 은 나오는데 로봇이 안 움직임"이면 Isaac Sim 로그에서 `invalidated` 를 먼저 찾는다:
  `grep -c invalidated "$(ls -t ~/.nvidia-omniverse/logs/Kit/*/*/*.log | head -1)"`

## 검색 키워드
`Simulation view object is invalidated`, `getDofPositionTargets`, `omni.physx.tensors`, `delete_entity`, `articulation`, `limo`, `로봇이 안 움직임`
