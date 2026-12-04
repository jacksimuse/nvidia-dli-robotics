#!/usr/bin/env python3
"""Day 09 풀이 예제 9-1 통합 확인 — Isaac Sim(Play 중)에서 노드를 가상 터미널로 띄워 키를 누르고 측정.

    source /opt/ros/jazzy/setup.bash
    python3 integration_check.py            # 결과를 results/integration.json 에 저장

시나리오
  A. w 2 s 누름 → 손 뗌     : 최고 속도 · 가속 · 손 뗀 뒤 0 까지 시간 · 정지 거리
  B. s 2 s 누름 → Space      : 비상 정지까지 시간 · 정지 거리
  C. w 주행 중 SIGTERM        : 종료하면서 0 을 보내는가
  D. s 주행 중 kill -9        : 노드가 0 을 못 보낼 때 로봇은? (받는 쪽 한계 확인)
  E. 잘못된 설정              : 시작을 거부하는가 (종료 코드 2)

전진 · 후진을 번갈아 써서 로봇이 제자리 근처에 머문다. 시작 전 Isaac Sim 에서 Stop → Play 로
원위치시킬 것 (rova_carter_ROS2 씬은 x 2.5 m 에 콘이 있어 계속 전진하면 막혀서 측정이 틀어진다).
"""
import json
import math
import os
import pty
import signal
import sys
import threading
import time
from pathlib import Path

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node

HERE = Path(__file__).resolve().parent
NODE = HERE / "wasd_teleop_node.py"


class Recorder(Node):
    def __init__(self):
        super().__init__("teleop_integration_check")
        self.cmd = []    # (t, linear.x)
        self.odom = []   # (t, x, y, vx)
        self.create_subscription(Twist, "cmd_vel", self.on_cmd, 50)
        self.create_subscription(Odometry, "odom", self.on_odom, 50)
        self.stop_pub = self.create_publisher(Twist, "cmd_vel", 10)

    def on_cmd(self, m):
        self.cmd.append((time.monotonic(), m.linear.x))

    def on_odom(self, m):
        p = m.pose.pose.position
        self.odom.append((time.monotonic(), p.x, p.y, m.twist.twist.linear.x))

    def pos(self):
        return self.odom[-1][1:3] if self.odom else (float("nan"),) * 2

    def vx(self):
        return round(self.odom[-1][3], 3) if self.odom else None


def dist(a, b):
    return math.hypot(b[0] - a[0], b[1] - a[1])


def start_node(args=()):
    pid, fd = pty.fork()
    if pid == 0:
        os.execvp(sys.executable, [sys.executable, str(NODE), *args])
    return pid, fd


def press(fd, key, seconds, rate=30.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        os.write(fd, key.encode())
        time.sleep(1.0 / rate)
    return time.monotonic()


def first_zero_after(rec, t0):
    return next((t - t0 for t, v in rec.cmd if t > t0 and v == 0.0), None)


def wait_exit(pid, timeout=3.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        r, status = os.waitpid(pid, os.WNOHANG)
        if r == pid:
            return os.waitstatus_to_exitcode(status)
        time.sleep(0.05)
    return None


def main():
    rclpy.init()
    rec = Recorder()
    from rclpy.executors import SingleThreadedExecutor
    ex = SingleThreadedExecutor()
    ex.add_node(rec)
    th = threading.Thread(target=ex.spin, daemon=True)
    th.start()
    time.sleep(1.5)
    if not rec.odom:
        sys.exit("/odom 이 안 들어옵니다. Isaac Sim Play 상태와 ROS_DOMAIN_ID 를 확인하세요.")
    # Play 직후에는 Isaac Sim 이 잠깐 버벅여 /odom 이 늦게 온다 → 3 초 연속 30 Hz 이상일 때 시작
    for _ in range(20):
        n0 = len(rec.odom)
        time.sleep(3.0)
        hz = (len(rec.odom) - n0) / 3.0
        if hz >= 30:
            break
    else:
        sys.exit(f"/odom 이 {hz:.0f} Hz 로 불안정합니다. 잠시 뒤 다시 실행하세요.")
    res = {"ROS_DOMAIN_ID": os.environ.get("ROS_DOMAIN_ID"), "odom_hz_at_start": round(hz, 1)}

    # A. 누르고 → 손 뗌
    pid, fd = start_node()
    time.sleep(2.0)
    p0, ta = rec.pos(), time.monotonic()
    t_release = press(fd, "w", 2.0)
    p1 = rec.pos()
    time.sleep(2.5)
    p2 = rec.pos()
    seg = [(t, v) for t, v in rec.cmd if ta <= t <= t_release]
    acc = max(((v2 - v1) / (t2 - t1) for (t1, v1), (t2, v2) in zip(seg, seg[1:]) if t2 > t1), default=0)
    res["A_hold_release"] = {
        "peak_cmd_mps": round(max(v for _, v in seg), 3),
        "max_cmd_accel_mps2": round(acc, 2),
        "odom_peak_mps": round(max(vx for t, _, _, vx in rec.odom if ta <= t <= t_release), 3),
        "distance_while_held_m": round(dist(p0, p1), 3),
        "release_to_zero_cmd_s": round(first_zero_after(rec, t_release), 3),
        "distance_after_release_m": round(dist(p1, p2), 3),
    }
    if res["A_hold_release"]["odom_peak_mps"] < 0.8 * res["A_hold_release"]["peak_cmd_mps"]:
        print("⚠️ 명령보다 실제 속도가 많이 낮습니다 — 로봇이 막혔는지 확인 (Stop → Play)")

    # B. Space 비상 정지
    press(fd, "s", 2.0)
    vx_before_space = rec.vx()
    t_sp = time.monotonic()
    os.write(fd, b" ")
    pb1 = rec.pos()
    time.sleep(1.5)
    res["B_estop"] = {
        "odom_vx_before_space_mps": vx_before_space,
        "space_to_zero_cmd_s": round(first_zero_after(rec, t_sp), 3),
        "distance_after_space_m": round(dist(pb1, rec.pos()), 3),
    }

    # C. 주행 중 SIGTERM
    press(fd, "w", 1.5)
    t_term = time.monotonic()
    os.kill(pid, signal.SIGTERM)
    code = wait_exit(pid)
    time.sleep(0.5)
    res["C_sigterm"] = {"exit_code": code, "zero_sent_s": first_zero_after(rec, t_term) is not None}
    os.close(fd)

    # D. 주행 중 kill -9 (노드가 정지 명령을 못 보냄)
    pid, fd = start_node()
    time.sleep(2.0)
    press(fd, "s", 2.0)
    vx_before_kill = rec.vx()
    n_cmd = len(rec.cmd)
    os.kill(pid, signal.SIGKILL)
    wait_exit(pid)
    pd0 = rec.pos()
    time.sleep(2.0)
    moved = dist(pd0, rec.pos())
    res["D_sigkill"] = {"odom_vx_before_kill_mps": vx_before_kill,
                        "cmd_msgs_after_kill": len(rec.cmd) - n_cmd,
                        "odom_vx_1s_after_kill_mps": rec.vx(),
                        "distance_2s_after_kill_m": round(moved, 3),
                        "robot_kept_moving": moved > 0.2,
                        # 강제 종료된 노드는 DDS 탐색에서 바로 안 사라진다 (자기 stop_pub 1개 제외)
                        "stale_publishers_2s_after_kill": rec.count_publishers("cmd_vel") - 1}
    for _ in range(5):                       # 시험이 끝나면 직접 정지
        rec.stop_pub.publish(Twist())
        time.sleep(0.05)
    os.close(fd)

    # E. 잘못된 설정
    pid, fd = start_node(["--ros-args", "-p", "linear_speed:=5.0"])
    res["E_bad_config"] = {"exit_code": wait_exit(pid, 8.0)}
    os.close(fd)

    out = HERE / "results" / "integration.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(res, indent=2, ensure_ascii=False))
    print(json.dumps(res, indent=2, ensure_ascii=False))
    ex.shutdown()
    th.join(timeout=2.0)
    rec.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
