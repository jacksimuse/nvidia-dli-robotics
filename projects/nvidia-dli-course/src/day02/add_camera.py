# CamHead 위치에 전방 카메라를 달고, 카메라 시점 뷰포트 창을 띄운다 (재실행 안전)
import omni.kit.app, omni.usd, omni.ui as ui
from pxr import Gf, UsdGeom
from omni.kit.viewport.utility import create_viewport_window, get_viewport_from_window_name

stage = omni.usd.get_context().get_stage()
SENS = "/World/SimpleRobot/Cube/Sensors"          # Cube 의 scale(2,1,0.5) 상쇄 -> 로봇 좌표(m) 그대로
CAM = f"{SENS}/FrontCamera"
WIN = "Robot Camera"

if not stage.GetPrimAtPath(SENS):
    UsdGeom.Xform.Define(stage, SENS).AddScaleOp().Set(Gf.Vec3d(0.5, 1.0, 2.0))
stage.RemovePrim(CAM)
cam = UsdGeom.Camera.Define(stage, CAM)

# USD 카메라는 -Z 를 바라보고 +Y 가 위. 로봇 전방(+X)을 보도록, 10도 아래로 숙임
tilt = Gf.Rotation(Gf.Vec3d(0, 1, 0), 10)          # 로봇 Y축 기준 피치 다운
fwd = tilt.TransformDir(Gf.Vec3d(1, 0, 0))
up = tilt.TransformDir(Gf.Vec3d(0, 0, 1))
z_c = -fwd; y_c = up; x_c = Gf.Cross(y_c, z_c)
rot = Gf.Matrix3d(*x_c, *y_c, *z_c).ExtractRotation().GetQuat()
cam.AddTranslateOp().Set(Gf.Vec3d(0.78, 0.0, 0.61))   # CamHead 렌즈 앞면
cam.AddOrientOp(UsdGeom.XformOp.PrecisionDouble).Set(rot)
cam.CreateFocalLengthAttr(14.0)                        # 넓은 화각 (~74° 수평)
cam.CreateHorizontalApertureAttr(20.955)
cam.CreateVerticalApertureAttr(20.955 * 9 / 16)
cam.CreateClippingRangeAttr(Gf.Vec2f(0.05, 1000.0))

# 카메라 시점 뷰포트 창
vw = ui.Workspace.get_window(WIN)
if vw is None:
    vw = create_viewport_window(WIN, width=640, height=400, position_x=60, position_y=80, camera_path=CAM)
else:
    vw.visible = True
get_viewport_from_window_name(WIN).camera_path = CAM
for _ in range(10):
    await omni.kit.app.get_app().next_update_async()
print("camera:", CAM, "window:", WIN)
