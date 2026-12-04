#!/usr/bin/env python3
"""Day 09 자습 과제 9-3 — TwistStamped → Twist 시각 필터 중계 ROS 2 노드.

보낸 시각(header.stamp)이 max_age(기본 0.2 s)보다 오래되거나 미래 시각이면
명령을 버리고 즉시 0 을 발행한다. 수신 자체가 rx_timeout(기본 0.5 s) 끊겨도 정지한다.

실행 예 (Isaac Sim 과 같은 ROS_DOMAIN_ID):
    source /opt/ros/jazzy/setup.bash
    export ROS_DOMAIN_ID=27
    python3 twist_stamped_relay_node.py
    # 지연 주입 테스트 (0.5 s 오래된 것처럼 시험):
    python3 twist_stamped_relay_node.py --ros-args -p inject_delay_sec:=0.5
"""
import signal
import sys

import rclpy
from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus, KeyValue
from geometry_msgs.msg import Twist, TwistStamped
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions

from stamp_filter_policy import StampFilterConfig, StampFilterPolicy, StampState


class TwistStampedRelayNode(Node):
    def __init__(self):
        super().__init__("twist_stamped_relay")
        d = StampFilterConfig()
        for name, default in vars(d).items():
            self.declare_parameter(name, default)
        self.declare_parameter("in_topic", "cmd_vel_stamped")
        self.declare_parameter("out_topic", "cmd_vel")
        self.declare_parameter("rate", 20.0)
        self.declare_parameter("inject_delay_sec", 0.0)

        cfg = StampFilterConfig(**{k: float(self.get_parameter(k).value) for k in vars(d)})
        self.policy = StampFilterPolicy(cfg)
        self.inject_delay_sec = float(self.get_parameter("inject_delay_sec").value)
        if self.inject_delay_sec < 0.0:
            raise ValueError(f"inject_delay_sec 는 0 이상이어야 합니다 (지금 {self.inject_delay_sec})")

        rate = float(self.get_parameter("rate").value)
        if not 5.0 <= rate <= 100.0:
            raise ValueError(f"rate 는 5~100 Hz 여야 합니다 (지금 {rate})")

        in_topic = str(self.get_parameter("in_topic").value)
        out_topic = str(self.get_parameter("out_topic").value)
        self.sub = self.create_subscription(TwistStamped, in_topic, self.on_msg, 10)
        self.pub = self.create_publisher(Twist, out_topic, 10)
        self.diag_pub = self.create_publisher(DiagnosticArray, "/diagnostics", 10)

        self.create_timer(1.0 / rate, self.on_tick)
        self.create_timer(1.0, self.on_diag)
        self.last_state = None
        self.last_out = self.policy.step(self.now())

        self.get_logger().info(
            f"relay ready: {in_topic} -> {out_topic} "
            f"(max_age={cfg.max_age}s, rx_timeout={cfg.rx_timeout}s, inject_delay={self.inject_delay_sec}s)"
        )

    def now(self) -> float:
        return self.get_clock().now().nanoseconds * 1e-9

    def _publish(self, linear: float, angular: float) -> None:
        msg = Twist()
        msg.linear.x = linear
        msg.angular.z = angular
        self.pub.publish(msg)

    def _log_transition(self, out) -> None:
        if out.state == self.last_state:
            return
        age_str = "n/a" if out.age_ms is None else f"{out.age_ms:.1f}ms"
        if out.state == StampState.PASS:
            self.get_logger().info(f"state -> {out.state.value} (age={age_str})")
        elif out.state in (StampState.DROP_STALE, StampState.DROP_FUTURE, StampState.DROP_MISSING_STAMP):
            self.get_logger().warn(f"state -> {out.state.value} (age={age_str}) -> STOP")
        elif out.state in (StampState.STOP_TIMEOUT, StampState.DROP_INVALID):
            self.get_logger().error(f"state -> {out.state.value} -> STOP")
        self.last_state = out.state

    def on_msg(self, msg: TwistStamped) -> None:
        stamp_sec = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
        now_sec = self.now() + self.inject_delay_sec
        out = self.policy.on_command(stamp_sec, msg.twist.linear.x, msg.twist.angular.z, now_sec)
        self.last_out = out
        self._publish(out.linear, out.angular)
        self._log_transition(out)

    def on_tick(self) -> None:
        out = self.policy.step(self.now() + self.inject_delay_sec)
        self.last_out = out
        if out.state != StampState.PASS:
            self._publish(0.0, 0.0)
        self._log_transition(out)

    def on_diag(self) -> None:
        out = self.last_out
        arr = DiagnosticArray()
        arr.header.stamp = self.get_clock().now().to_msg()
        st = DiagnosticStatus()
        st.name = "twist_stamped_relay"
        st.hardware_id = "cmd_vel_gate"
        if out.state in (StampState.PASS, StampState.WAIT):
            st.level = DiagnosticStatus.OK
        elif out.state in (StampState.DROP_STALE, StampState.DROP_FUTURE, StampState.DROP_MISSING_STAMP):
            st.level = DiagnosticStatus.WARN
        else:
            st.level = DiagnosticStatus.ERROR
        st.message = out.state.value
        st.values = [
            KeyValue(key="age_ms", value="n/a" if out.age_ms is None else f"{out.age_ms:.1f}"),
            KeyValue(key="dropped_stale", value=str(out.dropped_stale)),
            KeyValue(key="dropped_future", value=str(out.dropped_future)),
            KeyValue(key="dropped_missing", value=str(out.dropped_missing)),
            KeyValue(key="dropped_invalid", value=str(out.dropped_invalid)),
        ]
        arr.status.append(st)
        self.diag_pub.publish(arr)

    def send_stop(self, times: int = 3) -> None:
        for _ in range(times):
            self._publish(0.0, 0.0)


def main() -> None:
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    stop_flag = {"quit": False}

    def on_signal(_signum, _frame):
        stop_flag["quit"] = True

    signal.signal(signal.SIGINT, on_signal)
    signal.signal(signal.SIGTERM, on_signal)

    node = None
    try:
        node = TwistStampedRelayNode()
        while rclpy.ok() and not stop_flag["quit"]:
            rclpy.spin_once(node, timeout_sec=0.05)
    except ValueError as e:
        print(f"설정 오류: {e}", file=sys.stderr)
        sys.exit(2)
    finally:
        if node is not None:
            node.send_stop()
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
