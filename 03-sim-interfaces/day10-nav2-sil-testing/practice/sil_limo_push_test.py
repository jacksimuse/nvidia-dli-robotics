"""챌린지 ⑦ (어려움): 공식 시나리오 — carter 가 테이블로 → 테이블 위 limo 가 큐브를 밀어 carter 상자에 떨어뜨림
→ carter 가 내려놓는 곳으로 → 큐브가 아직 상자 안인지.

    python3 sil_limo_push_test.py --robot carter1 --table Demo_table_1 --trials 3

시험 한 번 (trial)
  1. 로봇을 출발점으로 · initialpose · 코스트맵 비우기 (sil_delivery_test 와 같음)
  2. Nav2 로 테이블 남쪽 가장자리 앞 (approach m 떨어진 곳, +y 방향) 까지
  3. 마지막 도킹: Nav2 는 장애물(테이블)에 이렇게 바짝 못 붙으므로, /get_entity_state 로 상자(small_KLT)의
     실제 위치를 보며 /carterN/cmd_vel 로 천천히 전진 → 상자 중심이 테이블 가장자리 bin_gap m 바깥에 올 때 멈춤
  4. /spawn_entity  큐브를 테이블 위 가장자리 근처에, limo 를 그 뒤에 (entity_namespace=limoN → /limoN/cmd_vel)
     — 밀 줄(x)은 상자의 실제 x 에 맞춤 (도킹 오차를 흡수)
  5. limo 전진 · 큐브 z 감시 → 큐브가 테이블 높이 아래로 떨어지면 limo 정지
  6. 판정 ①: 큐브가 상자 안 (수평 거리 < 0.25 m · 높이)
  7. limo 지우고, carter 후진 → Nav2 로 내려놓는 곳 → 판정 ②: 큐브가 여전히 상자 안
"""
import argparse
import json
import math
import os
import random
import time

import rclpy
from geometry_msgs.msg import Twist
from simulation_interfaces.srv import SetEntityState, SpawnEntity

from sil_delivery_test import CUBE_USD, ROBOTS, SilTest, yaw_quat

LIMO_USD = os.path.expanduser("~/nvidia_dli/sim_interfaces_assets/limo/limo_ROS.usd")
DROP = {"carter1": (-1.5, -8.0, -math.pi / 2), "carter2": (7.5, -1.0, -math.pi / 2)}   # 내려놓는 곳
TABLE_TOP_Z = 1.19          # thor_table 상판 윗면
TABLE_HALF = (0.90, 0.76)   # 상판 반 크기 (x, y) — 0° 일 때. 프레임 충돌체(convexHull)는 0.02 m 더 큼
FRAME_PAD = 0.021
CUBE_HALF = 0.033
LIMO_HALF_LEN = 0.161


class PushTest(SilTest):
    def __init__(self, robot, limo_ns):
        super().__init__(robot)
        self.limo_ns = limo_ns
        self.limo = None
        self.cmd = self.create_publisher(Twist, f"/{robot}/cmd_vel", 10)
        self.limo_cmd = self.create_publisher(Twist, f"/{limo_ns}/cmd_vel", 10)

    def klt(self):
        return self.pose(ROBOTS[self.robot]["prim"] + "/small_KLT")

    def chassis_yaw(self):
        from simulation_interfaces.srv import GetEntityState
        q = self.call("get_entity_state", GetEntityState.Request(
            entity=ROBOTS[self.robot]["prim"] + "/chassis_link")).state.pose.orientation
        return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))

    def drive(self, pub, v, w=0.0):
        t = Twist(); t.linear.x = v; t.angular.z = w; pub.publish(t)

    def dock(self, target_y, timeout=40.0):
        """상자 중심 y 가 target_y 가 될 때까지 +y 로 천천히 전진 (방향은 +90° 로 붙잡음)."""
        t0 = time.time()
        while time.time() - t0 < timeout:
            _, ky, _ = self.klt()
            err = target_y - ky
            if err < 0.01:
                break
            yaw_err = math.atan2(math.sin(math.pi / 2 - self.chassis_yaw()), math.cos(math.pi / 2 - self.chassis_yaw()))
            self.drive(self.cmd, min(0.15, max(0.03, 0.6 * err)), 1.5 * yaw_err)
            self.sleep(0.05)
        for _ in range(5):
            self.drive(self.cmd, 0.0); self.sleep(0.05)
        self.sleep(1.0)
        return self.klt()

    def spawn(self, name, uri, x, y, z, yaw=0.0, ns=""):
        req = SpawnEntity.Request(name=name, allow_renaming=True, uri=uri, entity_namespace=ns)
        req.initial_pose.header.frame_id = "world"
        req.initial_pose.pose.position.x, req.initial_pose.pose.position.y, req.initial_pose.pose.position.z = x, y, z
        req.initial_pose.pose.orientation.z, req.initial_pose.pose.orientation.w = yaw_quat(yaw)
        return self.call("spawn_entity", req).entity_name

    def place_limo(self, x, y, z, yaw):
        """limo 는 처음 한 번만 소환하고, 그 뒤로는 순간이동만 한다.
        재생 중에 관절 로봇(limo)을 delete_entity 로 지우면 PhysX 의 공용 simulation view 가 무효화되어
        carter 들까지 바퀴가 멈춘다 ("Simulation view object is invalidated ... getDofPositionTargets")."""
        if self.limo is None:
            self.limo = self.spawn(f"/{self.limo_ns}", LIMO_USD, x, y, z, yaw, ns=self.limo_ns)
            self.sleep(1.0)
        req = SetEntityState.Request(entity=f"{self.limo}/chassis_link")
        req.state.header.frame_id = "world"
        req.state.pose.position.x, req.state.pose.position.y, req.state.pose.position.z = x, y, z + 0.15
        req.state.pose.orientation.z, req.state.pose.orientation.w = yaw_quat(yaw)
        self.call("set_entity_state", req)

    def park_limo(self):
        """밀기가 끝난 limo 는 테이블 위 북쪽으로 물려 둔다 (지우지 않음)."""
        if self.limo:
            _, ty, _ = self.table_xy
            self.place_limo(self.table_xy[0], ty + 0.45, TABLE_TOP_Z + 0.01, -math.pi / 2)

    def push(self, cube, speed, timeout=15.0):
        """limo 전진, 큐브 z 감시. 큐브가 테이블 아래로 떨어지기 시작하면 정지."""
        zs, t0 = [], time.time()
        while time.time() - t0 < timeout:
            self.drive(self.limo_cmd, speed)
            _, _, cz = self.pose(cube)
            zs.append(round(cz, 3))
            if cz < TABLE_TOP_Z - 0.10:
                break
            self.sleep(0.03)
        for _ in range(10):
            self.drive(self.limo_cmd, 0.0); self.sleep(0.03)
        self.sleep(2.0)                           # 큐브가 상자에 떨어져 멈추도록
        return zs, time.time() - t0

    def in_bin(self, cube):
        bx, by, bz = self.klt()
        cx, cy, cz = self.pose(cube)
        d = math.hypot(cx - bx, cy - by)
        return d < 0.25 and cz > bz - 0.15 and cz < bz + 0.25, round(d, 3), round(cz, 3)

    def push_trial(self, k, table, approach, bin_gap, speed, rng):
        self.delete_cubes()
        self.back_to_start(); self.sleep(2.0)
        self.set_initial_pose(); self.sleep(2.0)
        self.clear_costmaps(); self.sleep(1.0)
        tx, ty, tz = self.table_xy = self.pose(table if table.startswith("/") else f"/World/{table}")
        self.park_limo()
        edge_y = ty - TABLE_HALF[1] - FRAME_PAD                 # 테이블 남쪽 가장자리 (프레임 충돌체)
        # 2. Nav2 로 접근점까지 (상자 중심이 가장자리 approach m 앞 → 몸통은 0.315 m 더 뒤)
        ax, ay = tx + rng.uniform(-0.2, 0.2), edge_y - approach - 0.315
        ok_nav, why, dt = self.navigate(ax, ay, math.pi / 2)
        r = {"trial": k, "approach": [round(ax, 2), round(ay, 2)], "nav_to_table": why, "nav_time_s": round(dt, 1)}
        if not ok_nav:
            r["pass"] = False; print(f"[{self.robot}] trial {k}: 테이블 접근 실패 {why}", flush=True); return r
        # 3. 도킹
        kx, ky, kz = self.dock(edge_y - bin_gap)
        r["bin_after_dock"] = [round(kx, 3), round(ky, 3)]
        r["bin_gap_m"] = round(edge_y - ky, 3)
        # 4. 큐브 · limo 소환 (밀 줄 x = 상자의 실제 x)
        cy0 = edge_y + FRAME_PAD + CUBE_HALF + 0.035
        cube = self.spawn("/sil_cube", CUBE_USD, kx, cy0, TABLE_TOP_Z + CUBE_HALF + 0.01)
        self.cubes.append(cube)
        self.place_limo(kx, cy0 + CUBE_HALF + 0.015 + LIMO_HALF_LEN, TABLE_TOP_Z + 0.01, -math.pi / 2)
        self.sleep(2.0)
        # 5. 밀기
        zs, push_t = self.push(cube, speed)
        ok1, d1, z1 = self.in_bin(cube)
        r.update({"cube": cube, "limo": self.limo, "push_time_s": round(push_t, 1),
                  "cube_z_trace": [zs[0], min(zs), zs[-1]] if zs else [], "drop_in_bin": ok1,
                  "drop_cube_to_bin_m": d1, "drop_cube_z": z1})
        print(f"[{self.robot}] trial {k}: dock gap {r['bin_gap_m']:.2f} m · push {push_t:.1f}s · "
              f"cube z {zs[0] if zs else '?'}→{z1}  → 상자 {'IN' if ok1 else 'OUT'} ({d1:.2f} m)", flush=True)
        # 7. 내려놓는 곳으로
        self.park_limo()
        t0 = time.time()
        while time.time() - t0 < 3.0:                          # 테이블에서 0.6 m 쯤 후진
            self.drive(self.cmd, -0.2); self.sleep(0.05)
        self.drive(self.cmd, 0.0); self.sleep(1.0)
        ok_nav2, why2, dt2 = self.navigate(*DROP[self.robot]) if ok1 else (False, "skipped", 0.0)
        self.sleep(1.5)
        ok2, d2, z2 = self.in_bin(cube)
        r.update({"nav_to_drop": why2, "drop_nav_time_s": round(dt2, 1), "final_in_bin": ok2,
                  "final_cube_to_bin_m": d2, "pass": ok1 and ok_nav2 and ok2})
        print(f"[{self.robot}] trial {k}: → 내려놓는 곳 {DROP[self.robot][:2]} nav={why2} {dt2:.1f}s  "
              f"cube {d2:.2f} m {'IN' if ok2 else 'OUT'}  → {'PASS' if r['pass'] else 'FAIL'}", flush=True)
        return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--robot", default="carter1", choices=list(ROBOTS))
    ap.add_argument("--table", default="Demo_table_1")
    ap.add_argument("--limo-ns", default="limo1")
    ap.add_argument("--trials", type=int, default=3)
    ap.add_argument("--approach", type=float, default=1.0, help="Nav2 가 상자를 테이블 가장자리 몇 m 앞까지 데려올지")
    ap.add_argument("--bin-gap", type=float, default=0.26, help="도킹 후 상자 중심과 테이블 가장자리 사이 (m)")
    ap.add_argument("--speed", type=float, default=0.4, help="limo 미는 속도 (m/s)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="sil_push_result.json")
    a = ap.parse_args()
    rclpy.init()
    node = PushTest(a.robot, a.limo_ns)
    rng = random.Random(a.seed)
    results = []
    try:
        for k in range(a.trials):
            results.append(node.push_trial(k + 1, a.table, a.approach, a.bin_gap, a.speed, rng))
    finally:
        node.drive(node.limo_cmd, 0.0); node.drive(node.cmd, 0.0)
        node.park_limo(); node.delete_cubes()
        if node.limo:
            print(f"참고: {node.limo} 는 지우지 않고 테이블 위에 남겨 둠 (재생 중 삭제 시 carter 까지 멈춤). "
                  "치우려면 Stop 한 뒤 Stage 에서 지우기.", flush=True)
    n = sum(r.get("pass", False) for r in results)
    print(f"[{a.robot}] PASS {n}/{len(results)}", flush=True)
    json.dump({"robot": a.robot, "table": a.table, "bin_gap": a.bin_gap, "speed": a.speed, "results": results},
              open(a.out, "w"), indent=1)
    node.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
