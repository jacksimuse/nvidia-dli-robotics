"""Nova Carter /cmd_vel -> 바퀴 속도 Action Graph를 코드로 생성한다.

/World/ActionGraph (수업 예제를 GUI로 만든 그래프)를 그대로 재현한 것.
Isaac Sim 5.1 Script Editor에서 실행하거나, 브리지로 보낸다:
    python3 ~/nvidia_dli/claude_bridge/isaac_exec.py -f build_cmdvel_graph.py

흐름:
  OnPlaybackTick ─▶ ROS2SubscribeTwist ─▶ DifferentialController ─▶ ArticulationController
                (twist.linear.x, twist.angular.z)      (좌/우 바퀴 각속도)     (joint_wheel_left/right)
"""
import omni.graph.core as og
import omni.usd
import usdrt.Sdf

# ── 설정값: 로봇/토픽이 바뀌면 여기만 고치면 된다 ──────────────────────────
GRAPH_PATH = "/World/ActionGraph"
ROBOT_ROOT = "/Nova_Carter/chassis_link"          # ArticulationRootAPI가 붙은 prim
LEFT_JOINT, RIGHT_JOINT = "joint_wheel_left", "joint_wheel_right"
TOPIC = "cmd_vel"
WHEEL_RADIUS = 0.14       # [m]
WHEEL_DISTANCE = 0.413    # 좌우 바퀴 간격 [m]
MAX_LINEAR = 2.0          # [m/s]
MAX_ANGULAR = 3.0         # [rad/s]
REPLACE_EXISTING = True   # 같은 경로에 그래프가 있으면 지우고 다시 만든다
# ─────────────────────────────────────────────────────────────────────────────

stage = omni.usd.get_context().get_stage()
if stage.GetPrimAtPath(GRAPH_PATH):
    if not REPLACE_EXISTING:
        raise RuntimeError(f"{GRAPH_PATH} already exists")
    stage.RemovePrim(GRAPH_PATH)

keys = og.Controller.Keys
og.Controller.edit(
    {
        "graph_path": GRAPH_PATH,
        "evaluator_name": "execution",   # Action Graph (push 그래프가 아니라 exec 기반)
        "pipeline_stage": og.GraphPipelineStage.GRAPH_PIPELINE_STAGE_SIMULATION,
    },
    {
        keys.CREATE_NODES: [
            # ① 트리거
            ("on_playback_tick", "omni.graph.action.OnPlaybackTick"),
            # ② 입력 (ROS2)
            ("ros2_context", "isaacsim.ros2.bridge.ROS2Context"),
            ("ros2_subscribe_twist", "isaacsim.ros2.bridge.ROS2SubscribeTwist"),
            # ③ 변환
            ("scale_to_from_stage_units", "isaacsim.core.nodes.OgnIsaacScaleToFromStageUnit"),
            ("break_3_vector", "omni.graph.nodes.BreakVector3"),      # linear  -> x 사용
            ("break_3_vector_01", "omni.graph.nodes.BreakVector3"),   # angular -> z 사용
            # ④ 로직
            ("differential_controller", "isaacsim.robot.wheeled_robots.DifferentialController"),
            # ⑤ 출력
            ("constant_token", "omni.graph.nodes.ConstantToken"),
            ("constant_token_01", "omni.graph.nodes.ConstantToken"),
            ("make_array", "omni.graph.nodes.ConstructArray"),
            ("articulation_controller", "isaacsim.core.nodes.IsaacArticulationController"),
        ],
        # ConstructArray의 두 번째 입력은 동적 속성이라 직접 만들어 줘야 한다 (GUI의 "+" 버튼)
        keys.CREATE_ATTRIBUTES: [
            ("make_array.inputs:input1", "token"),
        ],
        keys.SET_VALUES: [
            ("ros2_context.inputs:useDomainIDEnvVar", True),
            ("ros2_subscribe_twist.inputs:topicName", TOPIC),
            ("ros2_subscribe_twist.inputs:queueSize", 10),
            ("scale_to_from_stage_units.inputs:conversion", "Convert to stage units"),
            ("differential_controller.inputs:wheelRadius", WHEEL_RADIUS),
            ("differential_controller.inputs:wheelDistance", WHEEL_DISTANCE),
            ("differential_controller.inputs:maxLinearSpeed", MAX_LINEAR),
            ("differential_controller.inputs:maxAngularSpeed", MAX_ANGULAR),
            ("constant_token.inputs:value", LEFT_JOINT),
            ("constant_token_01.inputs:value", RIGHT_JOINT),
            ("make_array.inputs:arraySize", 2),
            ("articulation_controller.inputs:targetPrim", [usdrt.Sdf.Path(ROBOT_ROOT)]),
        ],
        keys.CONNECT: [
            # 실행 흐름 (언제)
            ("on_playback_tick.outputs:tick", "ros2_subscribe_twist.inputs:execIn"),
            ("on_playback_tick.outputs:tick", "articulation_controller.inputs:execIn"),
            ("ros2_subscribe_twist.outputs:execOut", "differential_controller.inputs:execIn"),
            # 데이터 흐름 (무엇을)
            ("ros2_context.outputs:context", "ros2_subscribe_twist.inputs:context"),
            ("ros2_subscribe_twist.outputs:linearVelocity", "scale_to_from_stage_units.inputs:value"),
            ("scale_to_from_stage_units.outputs:result", "break_3_vector.inputs:tuple"),
            ("ros2_subscribe_twist.outputs:angularVelocity", "break_3_vector_01.inputs:tuple"),
            ("break_3_vector.outputs:x", "differential_controller.inputs:linearVelocity"),
            ("break_3_vector_01.outputs:z", "differential_controller.inputs:angularVelocity"),
            ("constant_token.inputs:value", "make_array.inputs:input0"),
            ("constant_token_01.inputs:value", "make_array.inputs:input1"),
            ("make_array.outputs:array", "articulation_controller.inputs:jointNames"),
            ("differential_controller.outputs:velocityCommand", "articulation_controller.inputs:velocityCommand"),
        ],
    },
)
print(f"built {GRAPH_PATH}")
