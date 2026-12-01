#!/usr/bin/env python3
"""Publish the S-course (obstacles, goal cube, start line) as RViz markers on /course_markers.

  source /opt/ros/jazzy/setup.bash
  python3 ~/nvidia_dli/work/day03/course_markers.py

Reads course.json written by ros2_setup.py (same folder). Frame: World.
"""
import json, math, os
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy
from geometry_msgs.msg import Point
from std_msgs.msg import ColorRGBA
from visualization_msgs.msg import Marker, MarkerArray

COLORS = {("left", "Cylinder"): (0.80, 0.10, 0.10), ("left", "Cone"): (1.00, 0.55, 0.45),
          ("right", "Cylinder"): (0.10, 0.25, 0.85), ("right", "Cone"): (0.55, 0.70, 1.00)}


def cone_triangles(r, h, n=24):
    pts = []
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p0 = Point(x=r * math.cos(a0), y=r * math.sin(a0), z=-h / 2.0)
        p1 = Point(x=r * math.cos(a1), y=r * math.sin(a1), z=-h / 2.0)
        pts += [p0, p1, Point(z=h / 2.0)]              # side
        pts += [p1, p0, Point(z=-h / 2.0)]             # base
    return pts


class CourseMarkers(Node):
    def __init__(self):
        super().__init__("course_markers")
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "course.json")
        self.course = json.load(open(path))
        qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL, reliability=ReliabilityPolicy.RELIABLE)
        self.pub = self.create_publisher(MarkerArray, "course_markers", qos)
        self.msg = self.build()
        self.pub.publish(self.msg)
        self.create_timer(1.0, lambda: self.pub.publish(self.msg))
        self.get_logger().info(f"publishing {len(self.msg.markers)} markers from {path}")

    def marker(self, mid, mtype, xyz, scale, rgb, ns, alpha=1.0):
        m = Marker()
        m.header.frame_id = "World"
        m.ns, m.id, m.type, m.action = ns, mid, mtype, Marker.ADD
        m.pose.position.x, m.pose.position.y, m.pose.position.z = (float(v) for v in xyz)
        m.pose.orientation.w = 1.0
        m.scale.x, m.scale.y, m.scale.z = (float(v) for v in scale)
        m.color = ColorRGBA(r=float(rgb[0]), g=float(rgb[1]), b=float(rgb[2]), a=float(alpha))
        m.frame_locked = True
        return m

    def build(self):
        arr = MarkerArray()
        for i, o in enumerate(self.course["obstacles"]):
            r, h = o["radius"], o["height"]
            rgb = COLORS[(o["side"], o["type"])]
            x, y = o["xy"]
            if o["type"] == "Cone":
                m = self.marker(i, Marker.TRIANGLE_LIST, (x, y, h / 2), (1, 1, 1), rgb, "obstacles")
                m.points = cone_triangles(r, h)
            else:
                m = self.marker(i, Marker.CYLINDER, (x, y, h / 2), (2 * r, 2 * r, h), rgb, "obstacles")
            arr.markers.append(m)
            t = self.marker(i, Marker.TEXT_VIEW_FACING, (x, y, h + 0.3), (0, 0, 0.3), (1, 1, 1), "labels")
            t.text = o["name"].split("_")[0]
            arr.markers.append(t)
        gx, gy = self.course["goal"]
        arr.markers.append(self.marker(0, Marker.CUBE, (gx, gy, 0.5), (1, 1, 1), (0.1, 0.9, 0.2), "goal"))
        arr.markers.append(self.marker(1, Marker.CUBE, (gx, gy, 0.005), (2.5, 2.5, 0.01), (0.2, 0.7, 0.3), "goal", 0.5))
        sx, sy = self.course["start_line"]
        arr.markers.append(self.marker(0, Marker.CUBE, (sx, sy, 0.005), (2.2, 0.15, 0.01), (0.95, 0.95, 0.95), "start"))
        return arr


def main():
    rclpy.init()
    node = CourseMarkers()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
