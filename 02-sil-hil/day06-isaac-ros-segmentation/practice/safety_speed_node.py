"""Day 06 풀이 예제 6-1: 사람 인식 기반 안전 감속 노드 (mask_counter 의 제품 수준 버전).

    source /opt/ros/jazzy/setup.bash
    python3 safety_speed_node.py --ros-args -p use_sim_time:=true          # Isaac Sim 과 함께
    python3 safety_speed_node.py --ros-args -p confirm_frames:=3 -p timeout:=0.5

구독  /unet/raw_segmentation_mask (sensor_msgs/Image, mono8 · 클래스 1 = 사람)
발행  /cmd_vel (geometry_msgs/Twist, 10 Hz)     /speed_hint (std_msgs/String)
      /diagnostics (diagnostic_msgs/DiagnosticArray, 1 Hz) → rqt_runtime_monitor 로 확인
판단 로직은 speed_policy.py (ROS 없이 pytest 로 검증).
"""
import cv2
import numpy as np
import rclpy
from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus, KeyValue
from geometry_msgs.msg import Twist
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from std_msgs.msg import String

from speed_policy import PolicyConfig, SpeedPolicy, State


def count_people(mask: np.ndarray, min_blob: float):
    """마스크(클래스 1 = 사람)에서 사람 수와 사람 픽셀 비율. 화면의 min_blob 미만 덩어리는 잡음으로 버림."""
    person = (mask == 1).astype(np.uint8)
    ratio = float(person.sum()) / mask.size
    _, _, stats, _ = cv2.connectedComponentsWithStats(person, connectivity=8)
    people = int(np.count_nonzero(stats[1:, cv2.CC_STAT_AREA] >= min_blob * mask.size))
    return people, ratio


class SafetySpeedNode(Node):
    def __init__(self):
        super().__init__("safety_speed")
        d = PolicyConfig()
        p = lambda name, default: self.declare_parameter(name, default).value   # noqa: E731
        cfg = PolicyConfig(
            speeds=list(p("speeds", d.speeds)), near_ratio=p("near_ratio", d.near_ratio),
            near_release=p("near_release", d.near_release), confirm_frames=p("confirm_frames", d.confirm_frames),
            max_accel=p("max_accel", d.max_accel), max_decel=p("max_decel", d.max_decel),
            timeout=p("timeout", d.timeout), min_hz=p("min_hz", d.min_hz), degraded_speed=p("degraded_speed", d.degraded_speed))
        self.min_blob = p("min_blob", 0.002)
        try:
            self.policy = SpeedPolicy(cfg)          # 잘못된 설정이면 여기서 바로 종료
        except ValueError as e:
            self.get_logger().fatal(f"설정 오류: {e}")
            raise

        self.create_subscription(Image, "/unet/raw_segmentation_mask", self.on_mask, qos_profile_sensor_data)
        self.cmd_pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self.hint_pub = self.create_publisher(String, "/speed_hint", 10)
        self.diag_pub = self.create_publisher(DiagnosticArray, "/diagnostics", 10)
        self.create_timer(0.1, self.on_control)
        self.create_timer(1.0, self.on_diag)
        self.out, self.people, self.ratio, self.latency_ms = None, 0, 0.0, float("nan")
        self.prev_state = None

    def now(self):
        return self.get_clock().now().nanoseconds * 1e-9

    def on_mask(self, msg: Image):
        if msg.encoding not in ("mono8", "8UC1") or msg.width * msg.height != len(msg.data):
            self.get_logger().warn(f"마스크 형식이 예상과 다름: {msg.encoding} {msg.width}x{msg.height}", throttle_duration_sec=5.0)
            return
        mask = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.width)
        self.people, self.ratio = count_people(mask, self.min_blob)
        stamp = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
        if stamp > 0:
            self.latency_ms = (self.now() - stamp) * 1000.0      # 카메라 촬영 → 이 노드 도착
        self.policy.on_perception(self.people, self.ratio, self.now())

    def on_control(self):
        self.out = o = self.policy.step(self.now())
        cmd = Twist()
        cmd.linear.x = o.cmd
        self.cmd_pub.publish(cmd)
        if o.state != self.prev_state:                          # 상태가 바뀔 때만 로그 (로그 홍수 방지)
            text = f"{getattr(self.prev_state, 'value', None)} → {o.state.value}: {o.reason}"
            # rclpy 는 '같은 코드 줄'에서 로그 수준을 바꿔 부르면 ValueError → 수준마다 호출 줄을 따로 둔다
            if o.level == 2:
                self.get_logger().error(text)
            elif o.level == 1:
                self.get_logger().warn(text)
            else:
                self.get_logger().info(text)
            self.prev_state = o.state
        self.hint_pub.publish(String(data=f"{o.state.value} people={self.people} target={o.target:.2f} cmd={o.cmd:.2f}"))

    def on_diag(self):
        if self.out is None:
            return
        o = self.out
        st = DiagnosticStatus(level=bytes([o.level]), name="safety_speed: 사람 감지 감속",
                              message=f"{o.state.value} — {o.reason}", hardware_id="amr")
        kv = {"state": o.state.value, "target_mps": f"{o.target:.2f}", "cmd_mps": f"{o.cmd:.2f}",
              "people": str(self.people), "person_ratio": f"{self.ratio:.3f}",
              "input_hz": f"{o.input_hz:.1f}", "latency_ms": f"{self.latency_ms:.0f}"}
        st.values = [KeyValue(key=k, value=v) for k, v in kv.items()]
        arr = DiagnosticArray(status=[st])
        arr.header.stamp = self.get_clock().now().to_msg()
        self.diag_pub.publish(arr)

    def stop(self):
        self.cmd_pub.publish(Twist())                           # 종료 시 반드시 정지 명령


def main():
    # rclpy 기본 신호 처리는 Ctrl+C 때 통신을 먼저 닫아 마지막 정지 명령을 못 보낸다
    # → 신호 처리를 끄고 KeyboardInterrupt 로 받아서, 정지 명령을 보낸 뒤 직접 종료
    rclpy.init(signal_handler_options=rclpy.signals.SignalHandlerOptions.NO)
    node = SafetySpeedNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.stop()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
