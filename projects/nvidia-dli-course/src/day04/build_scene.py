# 픽앤플레이스 셀 씬 생성 스크립트
# 실행: ~/nvidia_dli/isaacsim/python.sh build_scene.py
# 결과: ../pick_place_cell.usd  (창고 + sortbot 작업대 + 공구상자 + UR10e/그리퍼 + 머그컵 3개 + KLT 상자)
import os

from isaacsim import SimulationApp

app = SimulationApp({"headless": True})

from isaacsim.storage.native import get_assets_root_path
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdShade

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "pick_place_cell.usd"))  # day04/ 에 저장 -> 상대경로 유지

# 경로는 OUT(day04/) 기준 상대경로
WAREHOUSE = "../../LOUSD_RBP/starting_point/small_warehouse_digital_twin/small_warehouse_digital_twin.usd"
HOUSING = "../../LOUSD_RBP/starting_point/sortbot_housing/sortbot_housing.usd"
TOOLBOX = "../../LOUSD_RBP/starting_point/Collected_tooblox/tooblox.usd"
MUG = "../../LOUSD_RBP/starting_point/Collected_tooblox/Collected_SM_Mug_A2/SM_Mug_A2.usd"
ROBOT = "./ur/ur.usd"  # 그리퍼(ee_link variant)가 조립된 UR10e
KLT = get_assets_root_path() + "/Isaac/Props/KLT_Bin/small_KLT.usd"

TABLE_Z = 0.658  # 작업대 상판 높이 (레이캐스트로 측정)
ROBOT_POS = (-3.98, -4.715, 1.175)
# 상판 빈 자리 (x, y, yaw): 손잡이(에셋 +Y)를 작업대 바깥쪽(±X)으로 돌려 그리퍼 손가락(Y방향)과 겹치지 않게 함
MUG_POSITIONS = [(-4.20, -5.20, 90.0), (-3.98, -5.30, 90.0), (-3.76, -5.20, 90.0)]
TOOLBOX_POS = (-4.75, -5.10, 0.0)  # 상판 위에 있으면 손목 링크가 걸려서 작업대 옆 바닥으로 옮김
KLT_POS = (-3.30, -4.95)  # 작업대 +x 쪽 바닥


def add_ref(stage, path, asset, translate=(0, 0, 0), yaw_deg=0.0):
    prim = stage.DefinePrim(path, "Xform")
    prim.GetReferences().AddReference(asset)
    xf = UsdGeom.Xformable(prim)
    xf.ClearXformOpOrder()

    def prec(attr_name):
        # 참조한 에셋에 이미 있는 xformOp 정밀도(float/double)를 따른다
        a = prim.GetAttribute(attr_name)
        if a and a.GetTypeName() in (Sdf.ValueTypeNames.Float3, Sdf.ValueTypeNames.Quatf):
            return UsdGeom.XformOp.PrecisionFloat
        return UsdGeom.XformOp.PrecisionDouble

    p = prec("xformOp:translate")
    xf.AddTranslateOp(p).Set(Gf.Vec3d(*translate) if p == UsdGeom.XformOp.PrecisionDouble else Gf.Vec3f(*translate))
    p = prec("xformOp:orient")
    q = Gf.Rotation(Gf.Vec3d(0, 0, 1), yaw_deg).GetQuat()
    xf.AddOrientOp(p).Set(Gf.Quatd(q) if p == UsdGeom.XformOp.PrecisionDouble else Gf.Quatf(q))
    p = prec("xformOp:scale")
    xf.AddScaleOp(p).Set(Gf.Vec3d(1, 1, 1) if p == UsdGeom.XformOp.PrecisionDouble else Gf.Vec3f(1, 1, 1))
    return prim


stage = Usd.Stage.CreateNew(OUT)
UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
UsdGeom.SetStageMetersPerUnit(stage, 1.0)
world = UsdGeom.Xform.Define(stage, "/World").GetPrim()
stage.SetDefaultPrim(world)

scene = UsdPhysics.Scene.Define(stage, "/World/PhysicsScene")
scene.CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1))
scene.CreateGravityMagnitudeAttr(9.81)

add_ref(stage, "/World/small_warehouse", WAREHOUSE)
add_ref(stage, "/World/sortbot_housing", HOUSING, (-4.0, -5.0, 0.0))
add_ref(stage, "/World/tooblox", TOOLBOX, TOOLBOX_POS)

robot = stage.DefinePrim("/World/robot", "Xform")
robot.GetPayloads().AddPayload(ROBOT)
_ops = {op.GetOpName(): op for op in UsdGeom.Xformable(robot).GetOrderedXformOps()}
if "xformOp:translate" in _ops:  # 로봇 에셋에 이미 translate/orient/scale op가 있음
    _ops["xformOp:translate"].Set(Gf.Vec3d(*ROBOT_POS))
else:
    UsdGeom.Xformable(robot).AddTranslateOp().Set(Gf.Vec3d(*ROBOT_POS))

# 머그컵: 잘 미끄러지지 않도록 마찰 큰 물리 재질을 바인딩
mat = UsdShade.Material.Define(stage, "/World/PhysicsMaterials/grip_friction")
mapi = UsdPhysics.MaterialAPI.Apply(mat.GetPrim())
mapi.CreateStaticFrictionAttr(1.2)
mapi.CreateDynamicFrictionAttr(1.0)
mapi.CreateRestitutionAttr(0.0)

UsdGeom.Scope.Define(stage, "/World/Mugs")
for i, (x, y, yaw) in enumerate(MUG_POSITIONS):
    mug = add_ref(stage, f"/World/Mugs/mug_{i}", MUG, (x, y, TABLE_Z + 0.002), yaw)
    UsdShade.MaterialBindingAPI.Apply(mug).Bind(
        mat, UsdShade.Tokens.weakerThanDescendants, "physics"
    )

add_ref(stage, "/World/KLT_Bin", KLT, (KLT_POS[0], KLT_POS[1], 0.0735))

# 창고 바닥 메시 콜리전이 동적 물체를 받쳐주지 못해서(상자가 바닥을 뚫고 떨어짐)
# 작업 영역에 보이지 않는 정적 충돌 바닥을 깐다 (윗면 z=0)
floor = UsdGeom.Cube.Define(stage, "/World/CellFloorCollider")
floor.CreateSizeAttr(1.0)
fxf = UsdGeom.Xformable(floor)
fxf.AddTranslateOp().Set(Gf.Vec3d(-3.6, -5.0, -0.05))
fxf.AddScaleOp().Set(Gf.Vec3f(4.0, 4.0, 0.1))
floor.CreatePurposeAttr(UsdGeom.Tokens.guide)  # 렌더링 안 함
UsdPhysics.CollisionAPI.Apply(floor.GetPrim())

stage.GetRootLayer().Save()
print(f"saved: {OUT}", flush=True)
app.close()
