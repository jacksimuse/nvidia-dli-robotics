"""챌린지 ⑤: 시뮬레이션을 단계 진행으로 — 큐브 소환 → 일시정지 → 120 프레임 → 상태 확인.

    python3 sil_step_test.py --robot carter2 --trials 3 --cubes 2 --steps 120

시험 한 번 (trial)
  1. 로봇을 출발점으로 (sil_delivery_test 와 같음), 지난 큐브 지우기
  2. /spawn_entity          — 상자 위 0.25 m 에 큐브 소환 (재생 중)
  3. /set_simulation_state 2 — 바로 일시정지
     /get_entity_state      — 0.5 초(벽시계) 기다려도 큐브가 그대로인지 = 정말 멈췄는지
  4. /simulate_steps 120    — 정확히 120 프레임만 진행 (액션 · 피드백으로 진행 프레임 수)
  5. /get_entity_state      — 큐브가 상자 안에 내려앉았는지 · 속도가 0 에 가까운지 → PASS / FAIL
     /clock                 — 시뮬레이션 시간이 120 프레임만큼만 (60 Hz 면 2.0 s) 흘렀는지
  6. /set_simulation_state 1 — 다시 재생 (Nav2 · 다른 로봇이 계속 돌 수 있게)
"""
import argparse
import json
import math
import random
import time

import rclpy
from rclpy.action import ActionClient
from rosgraph_msgs.msg import Clock
from simulation_interfaces.action import SimulateSteps
from simulation_interfaces.msg import Result, SimulationState
from simulation_interfaces.srv import GetEntityState, GetSimulationState, SetSimulationState

from sil_delivery_test import ROBOTS, SilTest

PHYSICS_HZ = 60.0   # warehouse PhysicsScene timeStepsPerSecond


class StepTest(SilTest):
    def __init__(self, robot):
        super().__init__(robot)
        self.cli["set_simulation_state"] = self.create_client(SetSimulationState, "/set_simulation_state")
        self.cli["get_simulation_state"] = self.create_client(GetSimulationState, "/get_simulation_state")
        self.steps_ac = ActionClient(self, SimulateSteps, "/simulate_steps")
        self.clock = None
        self.create_subscription(Clock, "/clock", self._on_clock, 10)

    def _on_clock(self, m):
        self.clock = m.clock.sec + m.clock.nanosec * 1e-9

    def sim_state(self):
        return self.call("get_simulation_state", GetSimulationState.Request()).state.state

    def set_state(self, s):
        req = SetSimulationState.Request()
        req.state.state = s
        c = self.cli["set_simulation_state"]
        c.wait_for_service(timeout_sec=10.0)
        fut = c.call_async(req)
        rclpy.spin_until_future_complete(self, fut, timeout_sec=10.0)
        res = fut.result()
        # 이미 그 상태면 ALREADY_IN_TARGET_STATE(101) — 실패로 보지 않음
        if res is None or res.result.result not in (Result.RESULT_OK, SetSimulationState.Response.ALREADY_IN_TARGET_STATE):
            raise RuntimeError(f"/set_simulation_state {s} 실패: {None if res is None else res.result.error_message}")

    def state_of(self, entity):
        st = self.call("get_entity_state", GetEntityState.Request(entity=entity)).state
        p, v = st.pose.position, st.twist.linear
        return (p.x, p.y, p.z), math.sqrt(v.x ** 2 + v.y ** 2 + v.z ** 2)

    def simulate_steps(self, n):
        if not self.steps_ac.wait_for_server(timeout_sec=10.0):
            raise RuntimeError("/simulate_steps 액션 없음")
        last = {"done": 0}
        fut = self.steps_ac.send_goal_async(SimulateSteps.Goal(steps=n),
                                            feedback_callback=lambda f: last.update(done=f.feedback.completed_steps))
        rclpy.spin_until_future_complete(self, fut, timeout_sec=10.0)
        gh = fut.result()
        if gh is None or not gh.accepted:
            raise RuntimeError("/simulate_steps 거절됨 — 일시정지 상태인가?")
        rf = gh.get_result_async()
        rclpy.spin_until_future_complete(self, rf, timeout_sec=120.0)
        res = rf.result().result.result
        if res.result != Result.RESULT_OK:
            raise RuntimeError(f"/simulate_steps 실패: {res.error_message}")
        return last["done"]

    def latest_clock(self, wait=0.3):
        self.sleep(wait)          # 멈춘 동안 마지막으로 나온 /clock 을 받아 둠
        return self.clock

    def step_trial(self, k, rng, offset, n_cubes, steps):
        self.set_state(SimulationState.STATE_PLAYING)
        self.delete_cubes()
        self.back_to_start(); self.sleep(2.0)
        _, _, bz = self.pose(ROBOTS[self.robot]["prim"] + "/small_KLT")

        # 2~3. 소환 → 바로 일시정지
        for i in range(n_cubes):
            self.cubes.append(self.spawn_cube(rng, offset, i, n_cubes))
        self.set_state(SimulationState.STATE_PAUSED)
        paused = self.sim_state() == SimulationState.STATE_PAUSED
        t0 = self.latest_clock()
        frozen_a = [self.state_of(c)[0] for c in self.cubes]
        self.sleep(0.5)
        frozen_b = [self.state_of(c)[0] for c in self.cubes]
        drift = max(math.dist(a, b) for a, b in zip(frozen_a, frozen_b))

        # 4. 정확히 N 프레임
        done = self.simulate_steps(steps)
        t1 = self.latest_clock()
        dt_sim = None if (t0 is None or t1 is None) else t1 - t0

        # 5. 상태 확인
        bx, by, bz = self.pose(ROBOTS[self.robot]["prim"] + "/small_KLT")
        checks = []
        for c, start in zip(self.cubes, frozen_b):
            (cx, cy, cz), speed = self.state_of(c)
            d = math.hypot(cx - bx, cy - by)
            checks.append({"cube": c, "z_before": round(start[2], 3), "z_after": round(cz, 3),
                           "cube_to_bin_m": round(d, 3), "speed": round(speed, 3),
                           "in_bin": d < 0.25 and cz > bz - 0.15, "at_rest": speed < 0.05})
        expect = steps / PHYSICS_HZ
        time_ok = dt_sim is not None and abs(dt_sim - expect) < 2.0 / PHYSICS_HZ
        ok = paused and drift < 1e-4 and done == steps and time_ok and all(c["in_bin"] and c["at_rest"] for c in checks)
        r = {"trial": k, "paused": paused, "frozen_drift_m": round(drift, 6), "steps_done": done,
             "sim_dt_s": None if dt_sim is None else round(dt_sim, 3), "sim_dt_expected_s": round(expect, 3),
             "cubes": checks, "pass": ok}

        # 6. 다시 재생
        self.set_state(SimulationState.STATE_PLAYING)

        detail = "  ".join(f"{c['cube']} z {c['z_before']:.2f}→{c['z_after']:.2f} v {c['speed']:.2f} "
                           f"{'IN' if c['in_bin'] else 'OUT'}" for c in checks)
        print(f"[{self.robot}] trial {k}: paused={paused} drift={drift * 1000:.2f} mm  steps {done}/{steps}  "
              f"sim Δt {r['sim_dt_s']} s (기대 {expect:.2f})  {detail}  → {'PASS' if ok else 'FAIL'}", flush=True)
        return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--robot", default="carter1", choices=list(ROBOTS))
    ap.add_argument("--trials", type=int, default=3)
    ap.add_argument("--cubes", type=int, default=1)
    ap.add_argument("--steps", type=int, default=120)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--offset", type=float, default=0.05)
    ap.add_argument("--out", default="sil_step_result.json")
    a = ap.parse_args()
    rclpy.init()
    node = StepTest(a.robot)
    rng = random.Random(a.seed)
    try:
        results = [node.step_trial(k + 1, rng, a.offset, a.cubes, a.steps) for k in range(a.trials)]
    finally:
        node.set_state(SimulationState.STATE_PLAYING)   # 도중에 실패해도 멈춘 채로 두지 않음
    node.delete_cubes()
    n = sum(r["pass"] for r in results)
    print(f"[{a.robot}] PASS {n}/{len(results)}", flush=True)
    json.dump({"robot": a.robot, "steps": a.steps, "cubes": a.cubes, "seed": a.seed, "results": results},
              open(a.out, "w"), indent=1)
    node.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
