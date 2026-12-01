# ROS 2 publishing graph for carter.usd  (Window > Script Editor 에서 Run, Stop 상태에서 실행 권장)
#   /clock  rosgraph_msgs/Clock      sim time
#   /tf     World -> chassis_link -> {Lidar, RGB_Sensor}
#   /scan   sensor_msgs/LaserScan    frame "Lidar"
#   /rgb    sensor_msgs/Image        frame "RGB_Sensor" (640x480)
# Also writes course.json (obstacles / goal / start line) next to the stage for course_markers.py.
# Re-running rebuilds the graph from scratch.
import json, os
import omni.graph.core as og, omni.usd
from pxr import Sdf, UsdGeom

GRAPH = "/Graphs/ROS2"
CHASSIS = "/World/carter/chassis_link"
LIDAR = f"{CHASSIS}/Lidar"
CAMERA = f"{CHASSIS}/RGB_Sensor"

ctx = omni.usd.get_context()
st = ctx.get_stage()
if st.GetPrimAtPath(GRAPH).IsValid():
    st.RemovePrim(GRAPH)

K = og.Controller.Keys
og.Controller.edit(
    {"graph_path": GRAPH, "evaluator_name": "execution"},
    {
        K.CREATE_NODES: [
            ("tick", "omni.graph.action.OnPlaybackTick"),
            ("sim_time", "isaacsim.core.nodes.IsaacReadSimulationTime"),
            ("clock", "isaacsim.ros2.bridge.ROS2PublishClock"),
            ("tf_robot", "isaacsim.ros2.bridge.ROS2PublishTransformTree"),
            ("tf_sensors", "isaacsim.ros2.bridge.ROS2PublishTransformTree"),
            ("lidar_read", "isaacsim.sensors.physx.IsaacReadLidarBeams"),
            ("scan", "isaacsim.ros2.bridge.ROS2PublishLaserScan"),
            ("render", "isaacsim.core.nodes.IsaacCreateRenderProduct"),
            ("rgb", "isaacsim.ros2.bridge.ROS2CameraHelper"),
        ],
        K.CONNECT: [
            ("tick.outputs:tick", "clock.inputs:execIn"),
            ("tick.outputs:tick", "tf_robot.inputs:execIn"),
            ("tick.outputs:tick", "tf_sensors.inputs:execIn"),
            ("tick.outputs:tick", "lidar_read.inputs:execIn"),
            ("tick.outputs:tick", "render.inputs:execIn"),
            ("sim_time.outputs:simulationTime", "clock.inputs:timeStamp"),
            ("sim_time.outputs:simulationTime", "tf_robot.inputs:timeStamp"),
            ("sim_time.outputs:simulationTime", "tf_sensors.inputs:timeStamp"),
            ("sim_time.outputs:simulationTime", "scan.inputs:timeStamp"),
            ("lidar_read.outputs:execOut", "scan.inputs:execIn"),
            *[(f"lidar_read.outputs:{n}", f"scan.inputs:{n}") for n in (
                "azimuthRange", "depthRange", "horizontalFov", "horizontalResolution",
                "intensitiesData", "linearDepthData", "numCols", "numRows", "rotationRate")],
            ("render.outputs:execOut", "rgb.inputs:execIn"),
            ("render.outputs:renderProductPath", "rgb.inputs:renderProductPath"),
        ],
        K.SET_VALUES: [
            ("clock.inputs:topicName", "clock"),
            ("tf_robot.inputs:topicName", "tf"),
            ("tf_sensors.inputs:topicName", "tf"),
            ("scan.inputs:topicName", "scan"),
            ("scan.inputs:frameId", "Lidar"),
            ("render.inputs:width", 640),
            ("render.inputs:height", 480),
            ("rgb.inputs:type", "rgb"),
            ("rgb.inputs:topicName", "rgb"),
            ("rgb.inputs:frameId", "RGB_Sensor"),
        ],
    },
)

def target(node, attr, paths):
    st.GetPrimAtPath(f"{GRAPH}/{node}").GetRelationship(f"inputs:{attr}").SetTargets([Sdf.Path(p) for p in paths])

target("tf_robot", "parentPrim", ["/World"])          # World -> chassis_link
target("tf_robot", "targetPrims", [CHASSIS])
target("tf_sensors", "parentPrim", [CHASSIS])         # chassis_link -> Lidar, RGB_Sensor
target("tf_sensors", "targetPrims", [LIDAR, CAMERA])
target("lidar_read", "lidarPrim", [LIDAR])
target("render", "cameraPrim", [CAMERA])

# ---- course.json for the RViz marker node
cache = UsdGeom.XformCache()
def xy(path):
    t = cache.GetLocalToWorldTransform(st.GetPrimAtPath(path)).ExtractTranslation()
    return [round(t[0], 3), round(t[1], 3)]
course = {"obstacles": [], "goal": xy("/World/Cube"), "start_line": xy("/World/Course/StartLine")}
for side, wall in (("left", "/World/Course/LeftWall"), ("right", "/World/Course/RightWall")):
    for p in st.GetPrimAtPath(wall).GetChildren():
        course["obstacles"].append({"name": p.GetName(), "side": side, "type": p.GetTypeName(),
                                    "xy": xy(str(p.GetPath())), "radius": p.GetAttribute("radius").Get(),
                                    "height": p.GetAttribute("height").Get()})
out = os.path.join(os.path.dirname(ctx.get_stage_url()), "course.json")
json.dump(course, open(out, "w"), indent=1)
print(f"[ros2_setup] graph {GRAPH} built; course -> {out} ({len(course['obstacles'])} obstacles)")
