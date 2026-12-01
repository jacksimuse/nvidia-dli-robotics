# 달 탐사 씬: 크레이터 지형(충돌 O) + 바위 + 별/지구 하늘 + 태양광 + 외계인 장애물
# 재실행 안전: /World/Moon, /World/Aliens 를 지우고 다시 만든다. 기존 GroundPlane 은 비활성화(삭제 X).
import math
import numpy as np
import omni.usd
from pxr import Gf, PhysxSchema, Sdf, UsdGeom, UsdLux, UsdPhysics, UsdShade, Vt

stage = omni.usd.get_context().get_stage()
rng = np.random.default_rng(7)
MOON, ALIENS, LOOKS = "/World/Moon", "/World/Aliens", "/World/Moon/Looks"
for p in (MOON, ALIENS):
    stage.RemovePrim(p)
UsdGeom.Xform.Define(stage, MOON)
UsdGeom.Xform.Define(stage, ALIENS)
UsdGeom.Scope.Define(stage, LOOKS)
stage.GetPrimAtPath("/World/GroundPlane").SetActive(False)


# ================= materials =================
def mat(name, color=(0.5, 0.5, 0.5), metallic=0.0, roughness=0.6, emissive=None, intensity=1.0,
        opacity=None, vertex_color=False):
    path = f"{LOOKS}/{name}"
    m = UsdShade.Material.Define(stage, path)
    sh = UsdShade.Shader.Define(stage, path + "/Shader")
    sh.CreateIdAttr("UsdPreviewSurface")
    if vertex_color:
        rd = UsdShade.Shader.Define(stage, path + "/ColorReader")
        rd.CreateIdAttr("UsdPrimvarReader_float3")
        rd.CreateInput("varname", Sdf.ValueTypeNames.Token).Set("displayColor")
        rd.CreateOutput("result", Sdf.ValueTypeNames.Float3)
        sh.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).ConnectToSource(rd.ConnectableAPI(), "result")
    else:
        sh.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    sh.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(metallic)
    sh.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(roughness)
    if emissive:
        sh.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*[c * intensity for c in emissive]))
    if opacity is not None:
        sh.CreateInput("opacity", Sdf.ValueTypeNames.Float).Set(opacity)
    m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(), "surface")
    return m


M = {
    "regolith": mat("Regolith", vertex_color=True, roughness=0.95),
    "rock":     mat("MoonRock", vertex_color=True, roughness=0.85),
    "earth":    mat("Earth", vertex_color=True, roughness=0.5, emissive=(0.05, 0.12, 0.3), intensity=1.0),
    "star":     mat("Star", (1, 1, 1), emissive=(1, 1, 1), intensity=40),
    # aliens
    "slime":    mat("AlienSlime", (0.2, 0.9, 0.25), roughness=0.15, emissive=(0.05, 0.4, 0.08), intensity=1.5),
    "eyewhite": mat("EyeWhite", (0.95, 0.95, 0.9), roughness=0.2),
    "pupil":    mat("Pupil", (0.01, 0.01, 0.01), roughness=0.05),
    "glow_g":   mat("GlowGreen", (0.3, 1, 0.3), emissive=(0.3, 1.0, 0.2), intensity=12),
    "grey":     mat("AlienGrey", (0.55, 0.58, 0.62), roughness=0.45),
    "almond":   mat("AlmondEye", (0.0, 0.0, 0.0), metallic=0.2, roughness=0.02),
    "crystal":  mat("Crystal", (0.8, 0.2, 1.0), roughness=0.1, emissive=(0.7, 0.1, 1.0), intensity=8),
    "pod_base": mat("PodBase", (0.2, 0.12, 0.25), roughness=0.8),
    "tentacle": mat("Tentacle", (0.55, 0.12, 0.35), roughness=0.35),
    "sucker":   mat("Sucker", (1.0, 0.6, 0.2), emissive=(1.0, 0.45, 0.1), intensity=6),
}


def bind(prim, key):
    prim = prim.GetPrim() if hasattr(prim, "GetPrim") else prim
    UsdShade.MaterialBindingAPI.Apply(prim).Bind(M[key])


# ================= terrain =================
SIZE, RES = 140.0, 0.5           # 140m x 140m, 0.5m 격자
FLAT_R = 4.0                     # 로봇 시작점 주변 평지 반경

waves = [(rng.uniform(0.03, 0.25), rng.uniform(0, 2 * math.pi), rng.uniform(0, 2 * math.pi)) for _ in range(14)]
craters = []
while len(craters) < 38:
    cx, cy = rng.uniform(-60, 60, 2)
    R = float(rng.choice([rng.uniform(1.2, 3.0), rng.uniform(3.0, 9.0)], p=[0.6, 0.4]))
    if math.hypot(cx, cy) < FLAT_R + R + 2:
        continue
    if 0 < cx < 36 and abs(cy) < R + 3.5:   # 외계인 코스(+X 방향 직선)는 비워둠
        continue
    craters.append((cx, cy, R))


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def height(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    r = np.hypot(x, y)
    h = np.zeros_like(x)
    for f, ang, ph in waves:                               # 완만한 기복
        h += (0.06 / (f * 4 + 0.5)) * np.sin(f * (x * math.cos(ang) + y * math.sin(ang)) + ph)
    h *= 1.0 + 6.0 * smoothstep(25, 65, r)                 # 멀수록 언덕이 커짐
    for cx, cy, R in craters:                              # 크레이터: 오목한 바닥 + 솟은 테두리
        d = np.hypot(x - cx, y - cy) / R
        depth, rim = 0.13 * R, 0.05 * R
        h += np.where(d < 1, -depth * (1 - d * d), 0) + rim * np.exp(-((d - 1) / 0.22) ** 2)
    return h * smoothstep(FLAT_R, FLAT_R + 4, r)           # 시작점 평탄화


n = int(SIZE / RES) + 1
xs = np.linspace(-SIZE / 2, SIZE / 2, n)
X, Y = np.meshgrid(xs, xs, indexing="ij")
H = height(X, Y)
gx, gy = np.gradient(H, RES)
N = np.dstack([-gx, -gy, np.ones_like(H)]); N /= np.linalg.norm(N, axis=2, keepdims=True)
# 색: 기본 회색 + 노이즈, 크레이터 안쪽 어둡게 / 테두리 밝게
shade = 0.30 + 0.05 * np.sin(X * 0.9 + Y * 0.4) * np.cos(Y * 1.3 - X * 0.2) + rng.normal(0, 0.015, H.shape)
for cx, cy, R in craters:
    d = np.hypot(X - cx, Y - cy) / R
    shade += np.where(d < 0.9, -0.08, 0) + 0.10 * np.exp(-((d - 1.05) / 0.15) ** 2)
shade = np.clip(shade, 0.12, 0.6)
col = np.dstack([shade * 1.0, shade * 0.98, shade * 0.95])

pts = np.dstack([X, Y, H]).reshape(-1, 3)
idx = np.arange(n * n).reshape(n, n)
quads = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], axis=-1).reshape(-1, 4)
terrain = UsdGeom.Mesh.Define(stage, f"{MOON}/Terrain")
terrain.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(pts.astype(np.float32)))
terrain.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(quads), 4, np.int32)))
terrain.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(quads.reshape(-1).astype(np.int32)))
terrain.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(N.reshape(-1, 3).astype(np.float32)))
terrain.SetNormalsInterpolation(UsdGeom.Tokens.vertex)
terrain.CreateSubdivisionSchemeAttr("none")
terrain.CreateDisplayColorPrimvar(UsdGeom.Tokens.vertex).Set(Vt.Vec3fArray.FromNumpy(col.reshape(-1, 3).astype(np.float32)))
bind(terrain, "regolith")
UsdPhysics.CollisionAPI.Apply(terrain.GetPrim())
UsdPhysics.MeshCollisionAPI.Apply(terrain.GetPrim()).CreateApproximationAttr("none")   # 정적 삼각형 메시
gmat = UsdShade.Material.Define(stage, f"{LOOKS}/RegolithPhysics")
gm = UsdPhysics.MaterialAPI.Apply(gmat.GetPrim())
gm.CreateStaticFrictionAttr(0.8); gm.CreateDynamicFrictionAttr(0.7); gm.CreateRestitutionAttr(0.0)
UsdShade.MaterialBindingAPI(terrain.GetPrim()).Bind(gmat, UsdShade.Tokens.weakerThanDescendants, "physics")


# ================= procedural meshes =================
def icosphere(sub):
    t = (1 + 5 ** 0.5) / 2
    v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
         (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
         (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
         (8, 6, 7), (9, 8, 1)]
    v = [np.array(p, float) / np.linalg.norm(p) for p in v]
    for _ in range(sub):
        cache, nf = {}, []
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                m_ = v[a] + v[b]; v.append(m_ / np.linalg.norm(m_)); cache[k] = len(v) - 1
            return cache[k]
        for a, b, c in f:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        f = nf
    return np.array(v), np.array(f)


def mesh(path, verts, faces, colors=None, key=None):
    m = UsdGeom.Mesh.Define(stage, path)
    m.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(verts.astype(np.float32)))
    m.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(faces), 3, np.int32)))
    m.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(faces.reshape(-1).astype(np.int32)))
    m.CreateSubdivisionSchemeAttr("none")
    if colors is not None:
        m.CreateDisplayColorPrimvar(UsdGeom.Tokens.vertex).Set(Vt.Vec3fArray.FromNumpy(colors.astype(np.float32)))
    if key:
        bind(m, key)
    return m


# ================= rocks =================
UsdGeom.Xform.Define(stage, f"{MOON}/Rocks")
IV, IF = icosphere(2)
placed = 0
while placed < 70:
    x, y = rng.uniform(-55, 55, 2)
    if math.hypot(x, y) < FLAT_R + 1:
        continue
    s = float(rng.choice([rng.uniform(0.08, 0.25), rng.uniform(0.25, 0.6), rng.uniform(0.6, 1.4)], p=[0.55, 0.35, 0.10]))
    if 0 < x < 36 and abs(y) < 2.5 and s > 0.25:          # 코스 위에는 작은 돌만
        continue
    # 노이즈로 울퉁불퉁하게
    k = rng.normal(size=(3, 3))
    bump = 1 + 0.18 * np.sin(IV @ k[0] * 3) * np.cos(IV @ k[1] * 2.5) + 0.08 * np.sin(IV @ k[2] * 7)
    verts = IV * bump[:, None] * np.array([1.0, rng.uniform(0.7, 1.1), rng.uniform(0.45, 0.75)]) * s
    g = 0.36 + rng.uniform(-0.06, 0.05) + 0.05 * (verts[:, 2] / s)
    colors = np.stack([g, g * 0.98, g * 0.94], 1)
    r = mesh(f"{MOON}/Rocks/Rock_{placed:02d}", verts, IF, colors, "rock")
    r.AddTranslateOp().Set(Gf.Vec3d(x, y, float(height(x, y)) - 0.25 * s))
    r.AddRotateXYZOp().Set(Gf.Vec3f(*rng.uniform(-15, 15, 2), rng.uniform(0, 360)))
    UsdPhysics.CollisionAPI.Apply(r.GetPrim())
    UsdPhysics.MeshCollisionAPI.Apply(r.GetPrim()).CreateApproximationAttr("convexHull")
    placed += 1


# ================= sky: stars + earth =================
UsdGeom.Xform.Define(stage, f"{MOON}/Sky")
proto_path = f"{MOON}/Sky/Stars/StarProto"
NS = 1800
d = rng.normal(size=(NS, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
d[:, 2] = np.abs(d[:, 2]) * 0.98 + 0.02                  # 위쪽 반구
d /= np.linalg.norm(d, axis=1, keepdims=True)
inst = UsdGeom.PointInstancer.Define(stage, f"{MOON}/Sky/Stars")
star = UsdGeom.Sphere.Define(stage, proto_path)
star.CreateRadiusAttr(1.0); bind(star, "star")
inst.CreatePrototypesRel().SetTargets([Sdf.Path(proto_path)])
inst.CreateProtoIndicesAttr(Vt.IntArray([0] * NS))
inst.CreatePositionsAttr(Vt.Vec3fArray.FromNumpy((d * 650).astype(np.float32)))
sc = rng.choice([0.9, 1.4, 2.2, 3.5], size=NS, p=[0.55, 0.28, 0.13, 0.04])
inst.CreateScalesAttr(Vt.Vec3fArray.FromNumpy(np.repeat(sc[:, None], 3, 1).astype(np.float32)))

EV, EF = icosphere(4)
lat = EV[:, 2]; lon = np.arctan2(EV[:, 1], EV[:, 0])
land = (np.sin(lon * 3 + 1) * np.cos(lat * 4) + 0.5 * np.sin(lon * 7 + lat * 5)) > 0.45
cloud = (np.sin(lon * 11 + lat * 9) * np.cos(lat * 13 - lon * 3)) > 0.55
polar = np.abs(lat) > 0.85
ecol = np.where(land[:, None], [0.22, 0.42, 0.15], [0.05, 0.18, 0.55])
ecol = np.where((cloud | polar)[:, None], [0.92, 0.94, 0.97], ecol)
earth = mesh(f"{MOON}/Sky/Earth", EV * 38, EF, ecol, "earth")
el, az = math.radians(8), math.radians(18)
earth.AddTranslateOp().Set(Gf.Vec3d(560 * math.cos(el) * math.cos(az), 560 * math.cos(el) * math.sin(az), 560 * math.sin(el)))
earth.AddRotateXYZOp().Set(Gf.Vec3f(23, 0, 40))

# ================= lighting =================
stage.GetPrimAtPath("/Environment/defaultLight").SetActive(False)
sun = UsdLux.DistantLight.Define(stage, f"{MOON}/Sun")
sun.CreateIntensityAttr(2200); sun.CreateAngleAttr(0.53)
sun.CreateColorAttr(Gf.Vec3f(1.0, 0.98, 0.94))
sun.AddRotateXYZOp().Set(Gf.Vec3f(68, 0, -125))           # 낮은 고도 -> 긴 그림자
fill = UsdLux.DomeLight.Define(stage, f"{MOON}/EarthshineFill")
fill.CreateIntensityAttr(25); fill.CreateColorAttr(Gf.Vec3f(0.6, 0.7, 1.0))
fill.CreateSpecularAttr(0.0)
UsdGeom.Imageable(fill).CreateVisibilityAttr("inherited")
fill.GetPrim().CreateAttribute("visibleInPrimaryRay", Sdf.ValueTypeNames.Bool).Set(False)


# ================= aliens =================
def xf(path, pos=(0, 0, 0), rot=None, scale=None):
    x = UsdGeom.Xform.Define(stage, path)
    x.AddTranslateOp().Set(Gf.Vec3d(*pos))
    if rot is not None:
        x.AddRotateXYZOp().Set(Gf.Vec3f(*rot))
    if scale is not None:
        x.AddScaleOp().Set(Gf.Vec3f(*scale))
    return x


def sph(path, r, pos, key, scale=None, collide=False):
    s = UsdGeom.Sphere.Define(stage, path)
    s.CreateRadiusAttr(r); s.AddTranslateOp().Set(Gf.Vec3d(*pos))
    if scale:
        s.AddScaleOp().Set(Gf.Vec3f(*scale))
    bind(s, key)
    if collide and not scale:
        UsdPhysics.CollisionAPI.Apply(s.GetPrim())
    elif collide:   # 비균등 스케일 구는 PhysX 미지원 -> 숨김 원기둥 충돌체로 대체
        c = UsdGeom.Cylinder.Define(stage, path + "_Collider")
        c.CreateRadiusAttr(r * max(scale[0], scale[1])); c.CreateHeightAttr(2 * r * scale[2]); c.CreateAxisAttr("Z")
        c.AddTranslateOp().Set(Gf.Vec3d(*pos))
        c.CreateVisibilityAttr("invisible")
        UsdPhysics.CollisionAPI.Apply(c.GetPrim())
    return s


def capsule(path, r, h, pos, key, rot=None, collide=False):
    c = UsdGeom.Capsule.Define(stage, path)
    c.CreateRadiusAttr(r); c.CreateHeightAttr(h); c.CreateAxisAttr("Z")
    c.AddTranslateOp().Set(Gf.Vec3d(*pos))
    if rot:
        c.AddRotateXYZOp().Set(Gf.Vec3f(*rot))
    bind(c, key)
    if collide:
        UsdPhysics.CollisionAPI.Apply(c.GetPrim())
    return c


def dynamic(root, mass):
    p = stage.GetPrimAtPath(root)
    UsdPhysics.RigidBodyAPI.Apply(p)
    UsdPhysics.MassAPI.Apply(p).CreateMassAttr(mass)


def alien_slime(root):        # 외눈 슬라임 (밀림)
    sph(f"{root}/Body", 0.5, (0, 0, 0.42), "slime", scale=(1.0, 1.0, 0.85), collide=True)
    sph(f"{root}/EyeWhite", 0.2, (0.38, 0, 0.62), "eyewhite")
    sph(f"{root}/Pupil", 0.09, (0.55, 0, 0.64), "pupil")
    for i, a in enumerate((-35, 0, 35)):
        ar = math.radians(a)
        capsule(f"{root}/Stalk{i}", 0.025, 0.35, (-0.05 + 0.1 * math.cos(ar), 0.25 * math.sin(ar), 0.95),
                "slime", rot=(-a * 0.8, -10, 0))
        sph(f"{root}/StalkTip{i}", 0.05, (-0.05 + 0.1 * math.cos(ar), 0.38 * math.sin(ar), 1.15), "glow_g")
    dynamic(root, 15)
    UsdPhysics.MassAPI(stage.GetPrimAtPath(root)).CreateCenterOfMassAttr(Gf.Vec3f(0, 0, 0.12))  # 오뚝이


def alien_grey(root):         # 키 큰 회색 외계인 (밀림, 넘어질 수 있음)
    for s, side in ((1, "L"), (-1, "R")):
        capsule(f"{root}/Leg{side}", 0.06, 0.5, (0, s * 0.12, 0.31), "grey", collide=True)
        capsule(f"{root}/Arm{side}", 0.04, 0.55, (0.05, s * 0.27, 0.95), "grey", rot=(s * 12, -15, 0))
        sph(f"{root}/Eye{side}", 0.11, (0.27, s * 0.12, 1.66), "almond", scale=(0.45, 0.8, 1.35))
    capsule(f"{root}/Torso", 0.17, 0.45, (0, 0, 1.0), "grey", collide=True)
    capsule(f"{root}/Neck", 0.05, 0.12, (0, 0, 1.38), "grey")
    sph(f"{root}/Head", 0.3, (0.03, 0, 1.68), "grey", scale=(0.95, 0.85, 1.05), collide=True)
    feet = UsdGeom.Cylinder.Define(stage, f"{root}/Feet_Collider")      # 넓은 발판(숨김) -> 혼자 서 있게
    feet.CreateRadiusAttr(0.28); feet.CreateHeightAttr(0.04); feet.CreateAxisAttr("Z")
    feet.AddTranslateOp().Set(Gf.Vec3d(0, 0, 0.02)); feet.CreateVisibilityAttr("invisible")
    UsdPhysics.CollisionAPI.Apply(feet.GetPrim())
    dynamic(root, 25)
    UsdPhysics.MassAPI(stage.GetPrimAtPath(root)).CreateCenterOfMassAttr(Gf.Vec3f(0, 0, 0.35))  # 무게중심 낮춤


def alien_crystal(root):      # 빛나는 크리스털 포자 (고정)
    sph(f"{root}/Base", 0.6, (0, 0, 0.05), "pod_base", scale=(1, 1, 0.45), collide=True)
    for i in range(7):
        a = i * 360 / 7 + rng.uniform(-15, 15)
        lean = rng.uniform(10, 35) if i else 0
        hgt = rng.uniform(0.6, 1.3) if i else 1.6
        c = UsdGeom.Cone.Define(stage, f"{root}/Crystal{i}")
        c.CreateRadiusAttr(rng.uniform(0.08, 0.16)); c.CreateHeightAttr(hgt); c.CreateAxisAttr("Z")
        rr = 0.0 if i == 0 else 0.25
        c.AddTranslateOp().Set(Gf.Vec3d(rr * math.cos(math.radians(a)), rr * math.sin(math.radians(a)), 0.15))
        c.AddRotateZOp().Set(a); c.AddRotateYOp().Set(lean)
        c.AddTranslateOp(opSuffix="up").Set(Gf.Vec3d(0, 0, hgt / 2))
        bind(c, "crystal")
        UsdPhysics.CollisionAPI.Apply(c.GetPrim())


def alien_tentacle(root):     # 촉수 생물 (고정)
    sph(f"{root}/Mound", 0.55, (0, 0, 0.1), "tentacle", scale=(1, 1, 0.7), collide=True)
    sph(f"{root}/EyeWhite", 0.12, (0.42, 0, 0.42), "eyewhite")
    sph(f"{root}/Pupil", 0.06, (0.52, 0, 0.44), "glow_g")
    for t in range(6):
        a = math.radians(t * 60 + 20)
        curl = 1 if t % 2 else -1
        for k in range(11):
            u = k / 10
            r = 0.35 + 0.35 * u
            z = 0.35 + 1.3 * u - 0.6 * u ** 3
            ang = a + curl * 0.9 * u ** 2
            rad = 0.11 * (1 - 0.75 * u)
            sph(f"{root}/T{t}_{k}", rad, (r * math.cos(ang), r * math.sin(ang), z), "tentacle")
            if k % 3 == 1:
                sph(f"{root}/T{t}_s{k}", rad * 0.4, ((r + rad * 0.7) * math.cos(ang), (r + rad * 0.7) * math.sin(ang), z), "sucker")


KINDS = {"slime": alien_slime, "grey": alien_grey, "crystal": alien_crystal, "tentacle": alien_tentacle}
COURSE = [  # (종류, x, y)  로봇 전방 +X 슬라롬 코스
    ("slime", 7, 1.6), ("tentacle", 11, -1.8), ("grey", 15, 1.3), ("crystal", 19, -1.2),
    ("slime", 23, 2.0), ("grey", 27, -1.6), ("tentacle", 31, 0.6), ("crystal", 35, 2.2),
    # 주변 여기저기
    ("grey", -6, 6), ("slime", 4, -8), ("crystal", -10, -5), ("tentacle", 10, 12),
    ("slime", -14, 3), ("crystal", 22, -9),
]
for i, (kind, x, y) in enumerate(COURSE):
    root = f"{ALIENS}/{kind.capitalize()}_{i:02d}"
    yaw = math.degrees(math.atan2(-y, -x))                 # 시작점(로봇)을 바라보게
    xf(root, (x, y, float(height(x, y)) + 0.02), rot=(0, 0, yaw))
    KINDS[kind](root)

import carb.settings
for vpn in ("Viewport", "Robot Camera"):
    carb.settings.get_settings().set(f"/persistent/app/viewport/{vpn}/Viewport0/guide/grid/visible", False)
print(f"moon scene: terrain {n}x{n}, craters {len(craters)}, rocks {placed}, stars {NS}, aliens {len(COURSE)}")
