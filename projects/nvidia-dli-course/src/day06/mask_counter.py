# 출처: PinkLAB NVIDIA DLI 과정 6일차 실습 파일 labs/mask_counter.py 를 확장 (2026-12-01, 사람 수 → /cmd_vel 속도 제어).
"""6일차 확장 실습: 분할 마스크에서 사람 수를 세고, 사람 수에 따라 Carter 속도를 정한다.

컨테이너 안에서 (호스트 Isaac Sim과 통신하려면 UDP 전송 필요):
    export FASTDDS_BUILTIN_TRANSPORTS=UDPv4
    python3 /workspaces/isaac_ros-dev/mask_counter.py --ros-args -p use_sim_time:=true

파라미터 예: -p speeds:="[0.5, 0.3, 0.15, 0.0]" -p min_blob:=0.002 -p near_ratio:=0.15
"""
import time

import cv2
import numpy as np
import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from std_msgs.msg import String


class MaskCounter(Node):
    def __init__(self):
        super().__init__("mask_counter")
        # speeds[i] = 사람 i명일 때 전진 속도(m/s). 마지막 값은 "그 이상"에도 적용.
        self.speeds = list(self.declare_parameter("speeds", [0.5, 0.3, 0.15, 0.0]).value)
        self.min_blob = self.declare_parameter("min_blob", 0.002).value     # 화면 대비 최소 덩어리 크기(잡음 제거)
        self.near_ratio = self.declare_parameter("near_ratio", 0.15).value  # 사람 픽셀이 이만큼 넘으면 가깝다 → 정지
        self.timeout = self.declare_parameter("timeout", 1.0).value         # 마스크가 끊기면 정지(초)

        self.create_subscription(Image, "/unet/raw_segmentation_mask", self.on_mask, qos_profile_sensor_data)
        self.cmd_pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self.hint_pub = self.create_publisher(String, "/speed_hint", 10)
        self.create_timer(0.1, self.on_timer)                               # 10 Hz로 속도 명령 발행

        self.target, self.last_mask = 0.0, None
        self.count, self.t0 = 0, time.time()

    def on_mask(self, msg):
        mask = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.width)
        person_px = (mask == 1).astype(np.uint8)                            # 클래스 1 = 사람
        ratio = float(person_px.sum()) / mask.size

        # 사람 픽셀 덩어리(연결 성분)를 세서 사람 수로 본다. 너무 작은 덩어리는 잡음으로 버림.
        n, _, stats, _ = cv2.connectedComponentsWithStats(person_px, connectivity=8)
        areas = stats[1:, cv2.CC_STAT_AREA]                                 # 0번은 배경
        people = int(np.count_nonzero(areas >= self.min_blob * mask.size))

        if ratio > self.near_ratio:
            self.target, reason = 0.0, "NEAR"
        else:
            self.target, reason = self.speeds[min(people, len(self.speeds) - 1)], f"{people}명"
        self.last_mask = self.get_clock().now()

        hint = String()
        hint.data = f"people={people} speed={self.target:.2f} ({reason})"
        self.hint_pub.publish(hint)

        now = self.get_clock().now().nanoseconds
        stamp = msg.header.stamp.sec * 10**9 + msg.header.stamp.nanosec
        delay_ms = (now - stamp) / 1e6
        self.count += 1
        rate = self.count / (time.time() - self.t0)
        self.get_logger().info(f"people={people} person={ratio * 100:.1f}% → speed={self.target:.2f} m/s ({reason})  "
                               f"delay={delay_ms:.0f} ms  rate={rate:.1f} Hz")

    def on_timer(self):
        cmd = Twist()
        fresh = self.last_mask is not None and \
            (self.get_clock().now() - self.last_mask).nanoseconds < self.timeout * 1e9
        cmd.linear.x = self.target if fresh else 0.0                        # 마스크가 끊기면 안전하게 정지
        self.cmd_pub.publish(cmd)

    def stop(self):
        self.cmd_pub.publish(Twist())


def main():
    rclpy.init()
    node = MaskCounter()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.stop()                                                         # 종료 시 로봇 멈춤
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
