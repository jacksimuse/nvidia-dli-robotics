# SimpleRobot 외형 꾸미기 (시각 전용 부품만 추가, 물리/충돌/질량 변경 없음)
# 다시 실행해도 안전: 기존 Visuals 를 지우고 새로 만든다.
import math
import omni.usd
from pxr import Gf, Sdf, UsdGeom, UsdShade

stage = omni.usd.get_context().get_stage()
ROBOT = "/World/SimpleRobot"
LOOKS = "/World/Looks"


# ---------- materials ----------
def make_mat(name, color, metallic=0.0, roughness=0.5, emissive=None, intensity=1.0):
    path = f"{LOOKS}/{name}"
    stage.RemovePrim(path)
    mat = UsdShade.Material.Define(stage, path)
    sh = UsdShade.Shader.Define(stage, path + "/Shader")
    sh.CreateIdAttr("UsdPreviewSurface")
    sh.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    sh.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(metallic)
    sh.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(roughness)
    if emissive:
        sh.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).Set(
            Gf.Vec3f(*[c * intensity for c in emissive]))
    mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(), "surface")
    return mat


UsdGeom.Scope.Define(stage, LOOKS)
M = {
    "body":   make_mat("Body_Graphite", (0.06, 0.07, 0.08), metallic=0.6, roughness=0.35),
    "panel":  make_mat("Panel_White",   (0.85, 0.87, 0.90), metallic=0.1, roughness=0.3),
    "accent": make_mat("Accent_Orange", (1.0, 0.35, 0.02), metallic=0.3, roughness=0.3),
    "chrome": make_mat("Chrome",        (0.8, 0.8, 0.82), metallic=1.0, roughness=0.12),
    "rubber": make_mat("Tire_Rubber",   (0.02, 0.02, 0.02), metallic=0.0, roughness=0.9),
    "dark":   make_mat("Dark_Plastic",  (0.12, 0.12, 0.13), metallic=0.0, roughness=0.6),
    "head":   make_mat("Light_White",   (1, 1, 1), emissive=(1.0, 0.97, 0.9), intensity=8),
    "cyan":   make_mat("Light_Cyan",    (0, 0.6, 1), emissive=(0.0, 0.75, 1.0), intensity=10),
    "red":    make_mat("Light_Red",     (1, 0, 0), emissive=(1.0, 0.03, 0.02), intensity=8),
}


def bind(prim, key):
    UsdShade.MaterialBindingAPI.Apply(prim.GetPrim())
    UsdShade.MaterialBindingAPI(prim.GetPrim()).Bind(M[key])


# ---------- helpers ----------
def visuals_root(parent, comp_scale):
    """부모의 비균등 scale 을 상쇄한 Xform. 이 아래 좌표는 부모 원점 기준 실제 미터."""
    path = f"{parent}/Visuals"
    stage.RemovePrim(path)
    x = UsdGeom.Xform.Define(stage, path)
    x.AddScaleOp().Set(Gf.Vec3d(*comp_scale))
    return path


def box(root, name, size, pos, key, rot_z=0.0):
    c = UsdGeom.Cube.Define(stage, f"{root}/{name}")
    c.CreateSizeAttr(1.0)
    c.AddTranslateOp().Set(Gf.Vec3d(*pos))
    if rot_z:
        c.AddRotateZOp().Set(rot_z)
    c.AddScaleOp().Set(Gf.Vec3d(*size))
    bind(c, key)
    return c


def cyl(root, name, r, h, pos, key, axis="Z"):
    c = UsdGeom.Cylinder.Define(stage, f"{root}/{name}")
    c.CreateRadiusAttr(r); c.CreateHeightAttr(h); c.CreateAxisAttr(axis)
    c.AddTranslateOp().Set(Gf.Vec3d(*pos))
    bind(c, key)
    return c


def sphere(root, name, r, pos, key):
    s = UsdGeom.Sphere.Define(stage, f"{root}/{name}")
    s.CreateRadiusAttr(r)
    s.AddTranslateOp().Set(Gf.Vec3d(*pos))
    bind(s, key)
    return s


# ---------- body ----------
# 몸체(Cube): 로봇 좌표계에서 x ±1, y ±0.5, z ±0.25. 전방 = +X
body = stage.GetPrimAtPath(f"{ROBOT}/Cube")
bind(UsdGeom.Mesh(body), "body")
V = visuals_root(f"{ROBOT}/Cube", (0.5, 1.0, 2.0))

TOP = 0.25
# 상판 패널 + 주황 라인
box(V, "TopPanel",     (1.5, 0.84, 0.03),  (0.1, 0, TOP + 0.015), "panel")
box(V, "TopStripe",    (1.5, 0.12, 0.032), (0.1, 0, TOP + 0.016), "accent")
# 후방 장비 모듈
box(V, "RearModule",   (0.55, 0.7, 0.18),  (-0.6, 0, TOP + 0.12), "dark")
box(V, "RearModuleLid",(0.5, 0.64, 0.02),  (-0.6, 0, TOP + 0.22), "panel")
for i, y in enumerate((-0.22, -0.11, 0.0, 0.11, 0.22)):          # 방열 핀
    box(V, f"Fin{i}", (0.42, 0.025, 0.04), (-0.6, y, TOP + 0.25), "chrome")
# 측면 주황 스트라이프 / 하단 스커트
for s, side in ((1, "L"), (-1, "R")):
    box(V, f"SideStripe{side}", (1.7, 0.01, 0.05), (0, s * 0.505, 0.06), "accent")
    box(V, f"SideSkirt{side}",  (1.9, 0.02, 0.08), (0, s * 0.51, -0.2), "dark")
# 범퍼
box(V, "FrontBumper", (0.08, 1.0, 0.14), (1.04, 0, -0.14), "dark")
box(V, "RearBumper",  (0.08, 1.0, 0.14), (-1.04, 0, -0.14), "dark")
box(V, "FrontPlate",  (0.02, 0.6, 0.06), (1.085, 0, -0.14), "accent")
# 라이트
for s, side in ((1, "L"), (-1, "R")):
    box(V, f"Headlight{side}", (0.02, 0.2, 0.08), (1.01, s * 0.3, 0.1), "head")
    box(V, f"Taillight{side}", (0.02, 0.18, 0.05), (-1.01, s * 0.32, 0.12), "red")
box(V, "LightBar", (0.015, 0.84, 0.025), (1.008, 0, 0.21), "cyan")
# 센서 마스트 + 카메라 헤드 + 라이다
cyl(V, "Mast", 0.03, 0.3, (0.65, 0, TOP + 0.15), "chrome")
box(V, "CamHead", (0.14, 0.34, 0.12), (0.68, 0, TOP + 0.36), "panel")
for s, side in ((1, "L"), (-1, "R")):
    cyl(V, f"Lens{side}", 0.035, 0.03, (0.755, s * 0.09, TOP + 0.36), "cyan", axis="X")
cyl(V, "LidarBase", 0.11, 0.05, (0.25, 0, TOP + 0.055), "dark")
cyl(V, "Lidar",     0.09, 0.08, (0.25, 0, TOP + 0.12), "chrome")
cyl(V, "LidarRing", 0.092, 0.015, (0.25, 0, TOP + 0.12), "cyan")
# 안테나
cyl(V, "Antenna", 0.008, 0.45, (-0.85, 0.36, TOP + 0.225), "chrome")
sphere(V, "AntennaTip", 0.022, (-0.85, 0.36, TOP + 0.46), "red")

# ---------- wheels ----------
# 바퀴 로컬: 회전축 = 로컬 Z, scale 상쇄 후 반지름 0.375, 폭 0.25
for w in ("Front_left_wheel", "Front_right_wheel", "Rear_left_wheel", "Rear_right_wheel"):
    wp = f"{ROBOT}/{w}"
    bind(UsdGeom.Cylinder(stage.GetPrimAtPath(wp)), "rubber")
    WV = visuals_root(wp, (1 / 0.75, 1 / 0.75, 1 / 0.25))
    cyl(WV, "Rim",    0.25, 0.258, (0, 0, 0), "dark")
    cyl(WV, "Hub",    0.12, 0.27,  (0, 0, 0), "accent")
    cyl(WV, "HubCap", 0.05, 0.28,  (0, 0, 0), "chrome")
    for k in range(5):                                              # 스포크 (회전이 눈에 보이게)
        a = k * 72.0
        r = 0.185
        box(WV, f"Spoke{k}", (0.13, 0.035, 0.264),
            (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), 0), "chrome", rot_z=a)
    for k in range(16):                                             # 트레드 블록
        a = k * 22.5
        box(WV, f"Tread{k}", (0.03, 0.09, 0.24),
            (0.372 * math.cos(math.radians(a)), 0.372 * math.sin(math.radians(a)), 0), "rubber", rot_z=a)

print("styled:", ROBOT)
