# SimpleRobot 주행 튜닝 (재실행해도 안전)
# 1) 앞바퀴도 구동 (4륜 skid-steer)  2) 회전 배율/가속 제한  3) 바퀴 마찰 재질
import omni.usd, omni.graph.core as og
from pxr import PhysxSchema, Sdf, UsdPhysics, UsdShade


def _usd_set(attr_path, value):   # OG 입력값은 USD 속성에 써야 저장/재로드 후에도 유지됨
    prim_path, attr = attr_path.rsplit(".", 1)
    omni.usd.get_context().get_stage().GetPrimAtPath(prim_path).GetAttribute(attr).Set(value)

stage = omni.usd.get_context().get_stage()
R = "/World/SimpleRobot"
G = "/Graphs/differential_controller"

# ---------- 1) 앞바퀴 Drive (뒷바퀴와 동일 설정) ----------
for j in ("Front_left_wheel/Front_left_joint", "Front_right_wheel/Front_right_joint"):
    d = UsdPhysics.DriveAPI.Apply(stage.GetPrimAtPath(f"{R}/{j}"), "angular")
    d.CreateTypeAttr("force")
    d.CreateStiffnessAttr(0.0)
    d.CreateDampingAttr(10000.0)
    d.CreateMaxForceAttr(float("inf"))
    d.CreateTargetVelocityAttr(0.0)

# 앞바퀴용 ArticulationController 를 하나 더 두고 같은 [left, right] 명령을 받게 한다
keys = og.Controller.Keys
for n in ("ArrayNamesFront", "ArticulationControllerFront"):
    if og.get_node_by_path(f"{G}/{n}"):
        og.Controller.edit(G, {keys.DELETE_NODES: [n]})
og.Controller.edit(G, {
    keys.CREATE_NODES: [
        ("ArrayNamesFront", "omni.graph.nodes.ConstructArray"),
        ("ArticulationControllerFront", "isaacsim.core.nodes.IsaacArticulationController"),
    ],
    keys.CREATE_ATTRIBUTES: [("ArrayNamesFront.inputs:input1", "token")],
    keys.CONNECT: [
        (f"{G}/OnPlaybackTick.outputs:tick", "ArticulationControllerFront.inputs:execIn"),
        ("ArrayNamesFront.outputs:array", "ArticulationControllerFront.inputs:jointNames"),
        (f"{G}/DifferentialController.outputs:velocityCommand", "ArticulationControllerFront.inputs:velocityCommand"),
    ],
    keys.SET_VALUES: [
        ("ArrayNamesFront.inputs:arrayType", "token[]"),
        ("ArrayNamesFront.inputs:arraySize", 2),
        ("ArrayNamesFront.inputs:input0", "Front_left_joint"),
        ("ArrayNamesFront.inputs:input1", "Front_right_joint"),
    ],
})
stage.GetPrimAtPath(f"{G}/ArticulationControllerFront").GetRelationship("inputs:targetPrim").SetTargets([Sdf.Path(R)])

# ---------- 2) 회전 배율 / 가감속 제한 ----------
_usd_set(f"{G}/ScaleAngular.inputs:value", 2.0)        # 6.0 -> 2.0 rad/s
dc = f"{G}/DifferentialController.inputs:"
# 가속 제한은 dt 가 있어야 동작 (dt=0 이면 컨트롤러가 매 스텝 계산을 건너뜀)
dt_attr = og.Controller.attribute(dc + "dt")
if not dt_attr.get_upstream_connection_count():
    og.Controller.connect(f"{G}/OnPlaybackTick.outputs:deltaSeconds", dc + "dt")
_usd_set(dc + "maxAcceleration", 3.0)                 # m/s^2
_usd_set(dc + "maxDeceleration", 6.0)                 # m/s^2
_usd_set(dc + "maxAngularAcceleration", 6.0)          # rad/s^2

# ---------- 3) 바퀴 마찰 재질 ----------
PM = "/World/Looks/WheelRubberPhysics"
mat = UsdShade.Material.Define(stage, PM)
pm = UsdPhysics.MaterialAPI.Apply(mat.GetPrim())
pm.CreateStaticFrictionAttr(1.0)
pm.CreateDynamicFrictionAttr(0.9)
pm.CreateRestitutionAttr(0.0)
PhysxSchema.PhysxMaterialAPI.Apply(mat.GetPrim()).CreateFrictionCombineModeAttr("max")  # 바닥(0.5)과 평균내지 않음
for w in ("Front_left_wheel", "Front_right_wheel", "Rear_left_wheel", "Rear_right_wheel"):
    p = stage.GetPrimAtPath(f"{R}/{w}")
    UsdShade.MaterialBindingAPI.Apply(p).Bind(mat, UsdShade.Tokens.weakerThanDescendants, "physics")

print("tuned")
