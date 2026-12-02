"""Day 06 자습 도구: Isaac Sim · UNet 없이 '시나리오 마스크'를 발행해 감속 노드를 시험한다.

    python3 fake_mask_pub.py                       # 기본 시나리오 (아래 SCENARIO)
    python3 fake_mask_pub.py --hz 3                # 인식이 느린 상황 (DEGRADED 확인)

960 × 544 mono8 마스크를 /unet/raw_segmentation_mask 로 발행. 시나리오 = [(초, 사람 수, 사람 크기 비율, 깜빡임)] 구간.
"""
import argparse
import time

import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image

W, H = 960, 544
SCENARIO = [            # (구간 길이 s, 사람 수, 사람 하나의 화면 비율, 깜빡임)
    (4.0, 0, 0.00, False),   # 빈 통로 → 출발 · 가속
    (3.0, 1, 0.02, False),   # 멀리 1명 → 감속
    (3.0, 1, 0.02, True),    # 경계에서 보였다 말았다 → 다시 빨라지면 안 됨
    (2.0, 1, 0.17, False),   # 가까이 다가옴 → 정지
    (2.0, 1, 0.12, False),   # 조금 멀어짐 (해제 기준 0.10 위) → 계속 정지
    (3.0, 0, 0.00, False),   # 사라짐 → 확인 후 재출발
    (1.5, None, 0, False),   # 인식 끊김 → 정지 (ERROR)
    (3.0, 0, 0.00, False),   # 복구 → 확인 후 재출발
]


def make_mask(people, each_ratio):
    m = np.zeros((H, W), np.uint8)
    side = int((each_ratio * W * H) ** 0.5)
    for i in range(people):
        x = 40 + i * (side + 40)
        m[200:200 + side, x:x + side] = 1
    return m


class FakeMask(Node):
    def __init__(self, hz):
        super().__init__("fake_mask_pub")
        self.pub = self.create_publisher(Image, "/unet/raw_segmentation_mask", qos_profile_sensor_data)
        self.t0, self.k = time.time(), 0
        self.create_timer(1.0 / hz, self.tick)

    def tick(self):
        t = time.time() - self.t0
        acc = 0.0
        for dur, people, ratio, flicker in SCENARIO:
            acc += dur
            if t < acc:
                break
        else:
            self.get_logger().info("시나리오 끝")
            raise SystemExit
        self.k += 1
        if people is None:
            return                                   # 인식 끊김: 아무것도 발행하지 않음
        if flicker and self.k % 2:
            people = 0                               # 깜빡임: 한 프레임 걸러 사람 없는 마스크
        msg = Image(height=H, width=W, encoding="mono8", step=W)
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = "camera"
        msg.data = make_mask(people, ratio).tobytes()
        self.pub.publish(msg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hz", type=float, default=10.0)
    a, _ = ap.parse_known_args()
    rclpy.init()
    node = FakeMask(a.hz)
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, SystemExit):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
