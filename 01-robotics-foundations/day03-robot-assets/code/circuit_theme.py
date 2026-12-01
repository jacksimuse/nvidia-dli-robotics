# Circuit theme for the S-course in carter.usd  (Window > Script Editor 에서 Run, 다시 Run 하면 새로 만듦)
# Everything added here is VISUAL ONLY (no colliders): lidar, physics, triggers and lap timing are unaffected.
#   - grass field + asphalt surface along the corridor
#   - red/white kerbs inside both walls, red/white tyre barriers (cylinders), orange traffic cones
#   - chequered start / finish lines with gantries
#   - sky dome + sun, grandstand, trees
import math, random
import omni.usd
from pxr import Gf, Sdf, UsdGeom, UsdLux, UsdShade, Vt

CT_ROOT = "/World/Circuit"
CT_WALLS = ["/World/Course/LeftWall", "/World/Course/RightWall"]

ct_stage = omni.usd.get_context().get_stage()
if ct_stage.GetPrimAtPath(CT_ROOT).IsValid():
    ct_stage.RemovePrim(CT_ROOT)
UsdGeom.Xform.Define(ct_stage, CT_ROOT)
UsdGeom.Scope.Define(ct_stage, f"{CT_ROOT}/Looks")


def ct_mat(name, rgb, rough=0.6, metal=0.0, emissive=None):
    path = f"{CT_ROOT}/Looks/{name}"
    m = UsdShade.Material.Define(ct_stage, path)
    sh = UsdShade.Shader.Define(ct_stage, path + "/Shader")
    sh.CreateIdAttr("UsdPreviewSurface")
    sh.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*rgb))
    sh.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(rough)
    sh.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(metal)
    if emissive:
        sh.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emissive))
    m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(), "surface")
    return m


CT_M = {
    "grass": ct_mat("Grass", (0.16, 0.42, 0.12), 0.95),
    "asphalt": ct_mat("Asphalt", (0.07, 0.07, 0.08), 0.85),
    "red": ct_mat("KerbRed", (0.85, 0.06, 0.05), 0.5),
    "white": ct_mat("KerbWhite", (0.93, 0.93, 0.93), 0.5),
    "black": ct_mat("Black", (0.02, 0.02, 0.02), 0.6),
    "orange": ct_mat("ConeOrange", (1.0, 0.18, 0.0), 0.45),
    "steel": ct_mat("Steel", (0.55, 0.57, 0.6), 0.35, 0.8),
    "concrete": ct_mat("Concrete", (0.55, 0.55, 0.52), 0.9),
    "trunk": ct_mat("Trunk", (0.30, 0.18, 0.08), 0.9),
    "leaf": ct_mat("Leaf", (0.08, 0.30, 0.08), 0.9),
    "sky": ct_mat("SkyBackdrop", (0.45, 0.66, 0.95), 1.0, 0.0, (0.9, 1.3, 1.9)),
}
CROWD = [ct_mat(f"Crowd{i}", c, 0.8) for i, c in enumerate(
    [(0.9, 0.2, 0.2), (0.2, 0.4, 0.9), (0.95, 0.8, 0.1), (0.9, 0.9, 0.9), (0.2, 0.7, 0.3)])]


def ct_bind(prim, m):
    UsdShade.MaterialBindingAPI.Apply(prim).Bind(m)


def ct_box(path, center, size, m, yaw_deg=0.0):
    c = UsdGeom.Cube.Define(ct_stage, path)
    c.CreateSizeAttr(1.0)
    x = UsdGeom.Xformable(c)
    x.AddTranslateOp().Set(Gf.Vec3d(*center))
    x.AddRotateZOp().Set(yaw_deg)
    x.AddScaleOp().Set(Gf.Vec3f(*size))
    ct_bind(c.GetPrim(), m)
    return c


def ct_cyl(path, center, r, h, m, axis="Z"):
    c = UsdGeom.Cylinder.Define(ct_stage, path)
    c.CreateRadiusAttr(r); c.CreateHeightAttr(h); c.CreateAxisAttr(axis)
    UsdGeom.Xformable(c).AddTranslateOp().Set(Gf.Vec3d(*center))
    ct_bind(c.GetPrim(), m)
    return c


def ct_mesh(path, quads, m):
    """quads: list of 4 (x,y,z) corners, counter-clockwise seen from above."""
    pts, idx = [], []
    for q in quads:
        base = len(pts)
        pts += [Gf.Vec3f(*p) for p in q]
        idx += [base, base + 1, base + 2, base + 3]
    mesh = UsdGeom.Mesh.Define(ct_stage, path)
    mesh.CreatePointsAttr(Vt.Vec3fArray(pts))
    mesh.CreateFaceVertexCountsAttr(Vt.IntArray([4] * len(quads)))
    mesh.CreateFaceVertexIndicesAttr(Vt.IntArray(idx))
    mesh.CreateDoubleSidedAttr(True)
    mesh.CreateSubdivisionSchemeAttr("none")
    ct_bind(mesh.GetPrim(), m)
    return mesh


def ct_quad(cx, cy, ux, uy, length, width, z):
    """rectangle centred at (cx,cy), long axis along unit (ux,uy)."""
    nx, ny = -uy, ux
    hl, hw = length / 2, width / 2
    return [(cx - ux * hl - nx * hw, cy - uy * hl - ny * hw, z), (cx + ux * hl - nx * hw, cy + uy * hl - ny * hw, z),
            (cx + ux * hl + nx * hw, cy + uy * hl + ny * hw, z), (cx - ux * hl + nx * hw, cy - uy * hl + ny * hw, z)]


cache = UsdGeom.XformCache()
walls = []
for w in CT_WALLS:
    walls.append([(p, tuple(cache.GetLocalToWorldTransform(p).ExtractTranslation()[:2]))
                  for p in ct_stage.GetPrimAtPath(w).GetChildren()])
L = [xy for _, xy in walls[0]]
R = [xy for _, xy in walls[1]]
goal = tuple(cache.GetLocalToWorldTransform(ct_stage.GetPrimAtPath("/World/Cube")).ExtractTranslation()[:2])

# ---------------- ground: hide grid look, add grass + asphalt
grid_vis = ct_stage.GetPrimAtPath("/FlatGrid/Environment/Geometry")
if grid_vis.IsValid():
    UsdGeom.Imageable(grid_vis).MakeInvisible()
ct_box(f"{CT_ROOT}/Grass", (4.5, 5.0, -0.011), (160, 160, 0.02), CT_M["grass"])

asphalt = []
for i in range(len(L) - 1):                       # corridor between the two walls
    asphalt.append([(*L[i], 0.003), (*R[i], 0.003), (*R[i + 1], 0.003), (*L[i + 1], 0.003)])
xs = [p[0] for p in L + R]
asphalt.append(ct_quad((L[0][0] + R[0][0]) / 2, L[0][1] - 2.5, 1, 0, R[0][0] - L[0][0] + 1.0, 5.5, 0.003))   # start apron
asphalt.append(ct_quad((L[-1][0] + R[-1][0]) / 2, (L[-1][1] + goal[1]) / 2 + 1.0, 1, 0,
                       R[-1][0] - L[-1][0] + 2.0, goal[1] - L[-1][1] + 4.0, 0.003))                        # finish apron
ct_mesh(f"{CT_ROOT}/Asphalt", asphalt, CT_M["asphalt"])


# ---------------- kerbs: red/white strips just inside each wall
def seg_dist(p, a, b):
    ax, ay = a; bx, by = b
    t = max(0.0, min(1.0, ((p[0] - ax) * (bx - ax) + (p[1] - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
    return math.hypot(p[0] - ax - t * (bx - ax), p[1] - ay - t * (by - ay))


def dist_to_poly(p, poly):
    return min(seg_dist(p, a, b) for a, b in zip(poly[:-1], poly[1:]))


kerb_red, kerb_white = [], []
for poly, other in ((L, R), (R, L)):
    n_piece = 0
    for a, b in zip(poly[:-1], poly[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        seg = math.hypot(dx, dy); ux, uy = dx / seg, dy / seg
        nx, ny = -uy, ux
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if dist_to_poly((mid[0] + nx, mid[1] + ny), other) > dist_to_poly((mid[0] - nx, mid[1] - ny), other):
            nx, ny = -nx, -ny                      # make the normal point into the corridor
        pieces = max(2, round(seg / 0.6))
        for k in range(pieces):
            t = (k + 0.5) / pieces
            cx, cy = a[0] + dx * t + nx * 0.72, a[1] + dy * t + ny * 0.72
            (kerb_red if n_piece % 2 == 0 else kerb_white).append(ct_quad(cx, cy, ux, uy, seg / pieces, 0.3, 0.006))
            n_piece += 1
ct_mesh(f"{CT_ROOT}/KerbRed", kerb_red, CT_M["red"])
ct_mesh(f"{CT_ROOT}/KerbWhite", kerb_white, CT_M["white"])

# ---------------- obstacles: red/white tyre barriers, orange cones
for wall in walls:
    n_cyl = 0
    for prim, _ in wall:
        if prim.GetTypeName() == "Cylinder":
            ct_bind(prim, CT_M["red"] if n_cyl % 2 == 0 else CT_M["white"])
            n_cyl += 1
        else:
            ct_bind(prim, CT_M["orange"])


# ---------------- chequered lines + gantries
def chequer(path, x0, x1, y, rows=2, sq=0.25):
    cols = max(2, round((x1 - x0) / sq)); w = (x1 - x0) / cols
    blk, wht = [], []
    for r in range(rows):
        for c in range(cols):
            q = ct_quad(x0 + (c + 0.5) * w, y + (r - (rows - 1) / 2) * sq, 1, 0, w, sq, 0.008)
            (blk if (r + c) % 2 == 0 else wht).append(q)
    ct_mesh(path + "_Black", blk, CT_M["black"])
    ct_mesh(path + "_White", wht, CT_M["white"])


def gantry(path, x0, x1, y):
    for i, x in enumerate((x0, x1)):
        ct_cyl(f"{path}/Post{i}", (x, y, 1.75), 0.12, 3.5, CT_M["steel"])
    ct_box(f"{path}/Beam", ((x0 + x1) / 2, y, 3.55), (x1 - x0 + 0.3, 0.3, 0.45), CT_M["red"])
    ct_box(f"{path}/Stripe", ((x0 + x1) / 2, y, 3.55), (x1 - x0 + 0.32, 0.32, 0.12), CT_M["white"])


start_y = -1.6
old_line = ct_stage.GetPrimAtPath("/World/Course/StartLine")
if old_line.IsValid():
    start_y = old_line.GetAttribute("xformOp:translate").Get()[1]
    UsdGeom.Imageable(old_line).MakeInvisible()
chequer(f"{CT_ROOT}/StartLine", L[2][0] + 0.55, R[0][0] - 0.45, start_y)
gantry(f"{CT_ROOT}/StartGantry", L[2][0] - 0.2, R[0][0] + 0.7, start_y)
finish_y = L[-1][1] + 0.45
chequer(f"{CT_ROOT}/FinishLine", L[-1][0] + 0.45, R[-1][0] - 0.45, finish_y)
gantry(f"{CT_ROOT}/FinishGantry", L[-1][0] - 0.9, R[-1][0] + 0.9, finish_y)

# ---------------- grandstand along the right side
gs_x, gs_y0, gs_y1 = max(xs) + 4.0, -2.0, 12.0
for t in range(4):
    ct_box(f"{CT_ROOT}/Grandstand/Tier{t}", (gs_x + t * 0.8, (gs_y0 + gs_y1) / 2, 0.25 + t * 0.5),
           (0.8, gs_y1 - gs_y0, 0.5 + t * 1.0), CT_M["concrete"])
rng = random.Random(7)
for t in range(4):
    for j in range(int((gs_y1 - gs_y0) / 0.7)):
        if rng.random() < 0.75:
            ct_box(f"{CT_ROOT}/Grandstand/Fan_{t}_{j}", (gs_x + t * 0.8, gs_y0 + 0.35 + j * 0.7, 0.75 + t * 1.0 + 0.25),
                   (0.35, 0.35, 0.5), rng.choice(CROWD))
ct_box(f"{CT_ROOT}/Grandstand/Roof", (gs_x + 1.4, (gs_y0 + gs_y1) / 2, 5.2), (4.2, gs_y1 - gs_y0 + 1, 0.15), CT_M["steel"])

# ---------------- trees on the grass, away from the course
placed = 0
while placed < 28:
    x, y = rng.uniform(-14, 24), rng.uniform(-14, 26)
    if -5 < x < max(xs) + 8.5 and -7 < y < goal[1] + 4:
        continue
    s = rng.uniform(0.8, 1.4)
    ct_cyl(f"{CT_ROOT}/Trees/T{placed}_trunk", (x, y, 0.6 * s), 0.15 * s, 1.2 * s, CT_M["trunk"])
    cone = UsdGeom.Cone.Define(ct_stage, f"{CT_ROOT}/Trees/T{placed}_leaves")
    cone.CreateRadiusAttr(0.9 * s); cone.CreateHeightAttr(2.4 * s)
    UsdGeom.Xformable(cone).AddTranslateOp().Set(Gf.Vec3d(x, y, 1.2 * s + 1.2 * s))
    ct_bind(cone.GetPrim(), CT_M["leaf"])
    placed += 1

# ---------------- sky + sun
sky = UsdLux.DomeLight.Define(ct_stage, f"{CT_ROOT}/Sky")
sky.CreateIntensityAttr(1200.0)
sky.CreateColorAttr(Gf.Vec3f(0.55, 0.75, 1.0))
sun = UsdLux.DistantLight.Define(ct_stage, f"{CT_ROOT}/Sun")
sun.CreateIntensityAttr(2500.0)
sun.CreateColorAttr(Gf.Vec3f(1.0, 0.95, 0.85))
sun.CreateAngleAttr(1.0)
UsdGeom.Xformable(sun).AddRotateXYZOp().Set(Gf.Vec3f(-35.0, 25.0, 0.0))
# sky backdrop: huge emissive sphere seen by cameras only (no shadows, invisible to lighting/reflection rays)
backdrop = UsdGeom.Sphere.Define(ct_stage, f"{CT_ROOT}/SkyBackdrop")
backdrop.CreateRadiusAttr(130.0)
UsdGeom.Xformable(backdrop).AddTranslateOp().Set(Gf.Vec3d(4.5, 5.0, 0.0))
ct_bind(backdrop.GetPrim(), CT_M["sky"])
pv = UsdGeom.PrimvarsAPI(backdrop.GetPrim())
pv.CreatePrimvar("doNotCastShadows", Sdf.ValueTypeNames.Bool).Set(True)
pv.CreatePrimvar("invisibleToSecondaryRays", Sdf.ValueTypeNames.Bool).Set(True)
backdrop.CreateDoubleSidedAttr(True)
grid_light = ct_stage.GetPrimAtPath("/FlatGrid/SphereLight")
if grid_light.IsValid():
    UsdGeom.Imageable(grid_light).MakeInvisible()

print(f"[circuit_theme] built {CT_ROOT}: asphalt {len(asphalt)} quads, kerbs {len(kerb_red) + len(kerb_white)}, trees {placed}")
