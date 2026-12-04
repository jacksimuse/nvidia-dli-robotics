#!/usr/bin/env python3
"""Day 09 풀이 예제 9-1 — 데드맨 WASD 텔레옵 ROS 2 노드.

판단은 teleop_policy.TeleopPolicy 가 하고, 이 파일은 키 읽기 · 발행 · 종료 처리만 한다.

실행 (Isaac Sim 과 같은 ROS_DOMAIN_ID — 이 PC 는 27):
    source /opt/ros/jazzy/setup.bash
    python3 wasd_teleop_node.py
    python3 wasd_teleop_node.py --ros-args -p linear_speed:=0.3 -p topic:=/carter1/cmd_vel

키: w/s 전진·후진 · a/d 제자리 회전 · q/e 전진하며 회전 · +/- 속도 배율
    Space 비상 정지 · x 또는 Ctrl+C 종료
"""
import os
import signal
import sys
import termios
import tty

import rclpy
from geometry_msgs.msg import Twist, TwistStamped
from rclpy.node import Node

from keyio import read_available
from teleop_policy import TeleopConfig, TeleopPolicy

HELP = """
---------------------------------------------------
 WASD 데드맨 텔레옵  (누르고 있는 동안만 이동)
   q  w  e        +/- : 속도 배율
   a  s  d        Space : 비상 정지
                  x / Ctrl+C : 종료
---------------------------------------------------"""


class WasdTeleopNode(Node):
    def __init__(self):
        super().__init__("wasd_teleop")
        d = TeleopConfig()
        for name, default in vars(d).items():
            self.declare_parameter(name, default)
        self.declare_parameter("rate", 20.0)
        self.declare_parameter("topic", "cmd_vel")
        self.declare_parameter("stamped", False)
        self.declare_parameter("frame_id", "base_link")

        cfg = TeleopConfig(**{k: float(self.get_parameter(k).value) for k in vars(d)})
        self.policy = TeleopPolicy(cfg)          # 설정이 잘못되면 여기서 ValueError
        self.topic = self.get_parameter("topic").value
        self.stamped = bool(self.get_parameter("stamped").value)
        self.frame_id = str(self.get_parameter("frame_id").value)
        msg_type = TwistStamped if self.stamped else Twist
        self.pub = self.create_publisher(msg_type, self.topic, 10)
        rate = float(self.get_parameter("rate").value)
        if not 5.0 <= rate <= 100.0:
            raise ValueError(f"rate 는 5~100 Hz 여야 합니다 (지금 {rate})")
        self.create_timer(1.0 / rate, self.tick)
        self.create_timer(1.0, self.check_peers)
        self.last_status = None
        self.warned_peers = False

        domain = os.environ.get("ROS_DOMAIN_ID")
        print(HELP)
        mode = "TwistStamped" if self.stamped else "Twist"
        print(f" topic={self.pub.topic_name} ({mode})  ROS_DOMAIN_ID={domain if domain else '0 (설정 안 됨!)'}")
        if not domain:
            self.get_logger().warn("ROS_DOMAIN_ID 가 없어 도메인 0 을 씁니다. Isaac Sim 과 같은지 확인하세요.")

    def now(self):
        return self.get_clock().now().nanoseconds * 1e-9

    def read_keys(self):
        return list(read_available(sys.stdin.fileno()))   # keyio.py 의 함정 설명 참고

    def _publish_cmd(self, linear: float, angular: float):
        if self.stamped:
            msg = TwistStamped()
            msg.header.stamp = self.get_clock().now().to_msg()
            msg.header.frame_id = self.frame_id
            msg.twist.linear.x = linear
            msg.twist.angular.z = angular
        else:
            msg = Twist()
            msg.linear.x = linear
            msg.angular.z = angular
        self.pub.publish(msg)

    def tick(self):
        t = self.now()
        for k in self.read_keys():
            self.policy.on_key(k, t)
        out = self.policy.step(t)
        self._publish_cmd(out.linear, out.angular)

        status = (out.state, round(out.scale, 2))
        if status != self.last_status:
            c = self.policy.cfg
            v = min(c.linear_speed * out.scale, c.max_linear)
            w = min(c.angular_speed * out.scale, c.max_angular)
            print(f"\r [{out.state.value:8}] 배율 {out.scale:.1f} → 선 {v:.2f} m/s · 각 {w:.2f} rad/s     ",
                  end="", flush=True)
            self.last_status = status

    def check_peers(self):
        """같은 토픽에 다른 발행자가 있으면 명령이 섞인다 (예: teleop_twist_keyboard 가 켜져 있음)."""
        n = self.count_publishers(self.topic)
        if n > 1 and not self.warned_peers:
            self.get_logger().warn(f"{self.pub.topic_name} 발행자가 {n} 개입니다. 다른 텔레옵을 끄세요.")
            self.warned_peers = True
        elif n <= 1:
            self.warned_peers = False

    def send_stop(self, times=3):
        self.policy.stop_now()
        for _ in range(times):                   # 한 번은 유실될 수 있어 여러 번
            self._publish_cmd(0.0, 0.0)


def main():
    if not sys.stdin.isatty():
        sys.exit("터미널에서 직접 실행하세요 (키 입력을 읽어야 함).")
    saved = termios.tcgetattr(sys.stdin)
    rclpy.init()
    node = None
    try:
        node = WasdTeleopNode()

        def on_signal(signum, _frame):           # 터미널 닫힘(SIGHUP) · kill(SIGTERM)
            node.policy.quit = True
        signal.signal(signal.SIGTERM, on_signal)
        signal.signal(signal.SIGHUP, on_signal)

        tty.setcbreak(sys.stdin.fileno())
        attrs = termios.tcgetattr(sys.stdin)
        attrs[3] &= ~termios.ISIG                # Ctrl+C 도 글자로 받아 정지 후 종료
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, attrs)
        while rclpy.ok() and not node.policy.quit:
            rclpy.spin_once(node, timeout_sec=0.05)
    except ValueError as e:
        print(f"설정 오류: {e}", file=sys.stderr)
        sys.exit(2)
    finally:
        if node is not None:
            node.send_stop()
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, saved)
        print("\n정지 명령을 보내고 종료합니다.")
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
