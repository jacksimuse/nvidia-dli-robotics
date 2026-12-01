# 달 랠리: 1) 달 중력  2) 움직이는 외계인(슬라임 점프 / 회색 외계인 추적)  3) 코스 타임어택 + 충돌 카운트
# Script Editor 나 isaac_exec.py 로 실행. 재실행 안전(이전 게임 인스턴스 정리). Isaac Sim 재시작 시 다시 실행 필요.
import builtins, math, random, time
import numpy as np
import carb, omni.kit.app, omni.physx, omni.timeline, omni.ui as ui, omni.usd
from pxr import Gf, PhysicsSchemaTools, PhysxSchema, UsdGeom, UsdPhysics, UsdShade, Sdf

stage = omni.usd.get_context().get_stage()
ROBOT, ALIENS, COURSE = "/World/SimpleRobot", "/World/Aliens", "/World/Course"
START_X, FINISH_X, HALF_W = 2.0, 38.0, 3.6
HIT_PENALTY = 5.0          # 충돌 1회당 +5초
MOON_G = 1.62

# ---------------- 1) 달 중력 ----------------
for p in stage.Traverse():
    if p.IsA(UsdPhysics.Scene):
        UsdPhysics.Scene(p).CreateGravityMagnitudeAttr(MOON_G)
        UsdPhysics.Scene(p).CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1))
# 달 중력에선 마찰 한계가 ~1.6 m/s^2 -> 컨트롤러 가감속을 그 아래로 (넘으면 바퀴가 미끄러져 스핀)
import omni.graph.core as og

def _usd_set(attr_path, value):   # OG 입력값은 USD 속성에 써야 저장/재로드 후에도 유지됨
    prim_path, attr = attr_path.rsplit(".", 1)
    omni.usd.get_context().get_stage().GetPrimAtPath(prim_path).GetAttribute(attr).Set(value)

_dc = "/Graphs/differential_controller/DifferentialController.inputs:"
_usd_set(_dc + "maxAcceleration", 1.4)
_usd_set(_dc + "maxDeceleration", 1.4)
_usd_set(_dc + "maxAngularAcceleration", 3.0)

# ---------------- 코스 게이트 (시각 전용) ----------------
terrain = UsdGeom.Mesh(stage.GetPrimAtPath("/World/Moon/Terrain"))
_pts = np.array(terrain.GetPointsAttr().Get())
_n = int(round(math.sqrt(len(_pts))))
_H = _pts[:, 2].reshape(_n, _n)
_x0, _res = float(_pts[0, 0]), float(_pts[_n, 0] - _pts[0, 0])


def ground(x, y):
    i = min(max(int(round((x - _x0) / _res)), 0), _n - 1)
    j = min(max(int(round((y - _x0) / _res)), 0), _n - 1)
    return float(_H[i, j])


def mk_mat(name, color, emissive=None, k=1.0):
    path = f"{COURSE}/Looks/{name}"
    m = UsdShade.Material.Define(stage, path)
    sh = UsdShade.Shader.Define(stage, path + "/Shader")
    sh.CreateIdAttr("UsdPreviewSurface")
    sh.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    sh.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.4)
    if emissive:
        sh.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*[c * k for c in emissive]))
    m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(), "surface")
    return m


def box(path, size, pos, mat):
    c = UsdGeom.Cube.Define(stage, path)
    c.CreateSizeAttr(1.0)
    c.AddTranslateOp().Set(Gf.Vec3d(*pos)); c.AddScaleOp().Set(Gf.Vec3f(*size))
    UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(mat)


stage.RemovePrim(COURSE)
UsdGeom.Xform.Define(stage, COURSE)
UsdGeom.Scope.Define(stage, f"{COURSE}/Looks")
MAT = {
    "green": mk_mat("GateGreen", (0.1, 1, 0.3), (0.1, 1.0, 0.3), 6),
    "white": mk_mat("CheckWhite", (0.95, 0.95, 0.95), (1, 1, 1), 2),
    "black": mk_mat("CheckBlack", (0.02, 0.02, 0.02)),
    "post":  mk_mat("GatePost", (0.75, 0.75, 0.78)),
}


def gate(name, x, kind):
    root = f"{COURSE}/{name}"
    UsdGeom.Xform.Define(stage, root)
    for s in (1, -1):
        y = s * HALF_W
        z0 = ground(x, y)
        box(f"{root}/Post{'L' if s > 0 else 'R'}", (0.12, 0.12, 2.6), (x, y, z0 + 1.3), MAT["post"])
    ztop = max(ground(x, HALF_W), ground(x, -HALF_W)) + 2.45
    cells = 14
    for c in range(cells):                       # 배너
        y = -HALF_W + (c + 0.5) * (2 * HALF_W / cells)
        for r in range(2):
            key = "green" if kind == "start" else ("white" if (c + r) % 2 == 0 else "black")
            box(f"{root}/Banner_{r}_{c}", (0.06, 2 * HALF_W / cells, 0.22), (x, y, ztop + 0.22 * r), MAT[key])
    for c in range(24):                          # 바닥 라인
        y = -HALF_W + (c + 0.5) * (2 * HALF_W / 24)
        key = "green" if kind == "start" else ("white" if c % 2 == 0 else "black")
        box(f"{root}/Line_{c}", (0.25, 2 * HALF_W / 24, 0.02), (x, y, ground(x, y) + 0.01), MAT[key])


gate("StartGate", START_X, "start")
gate("FinishGate", FINISH_X, "finish")

# ---------------- 충돌 감지 등록 ----------------
# 차체에만 적용: 바퀴에 걸면 삼각형 메시 지형과의 상시 접촉 때문에 PhysX 경고(getMaterialFromInternalFaceIndex)가 매 스텝 쏟아짐
for name in ("Front_left_wheel", "Front_right_wheel", "Rear_left_wheel", "Rear_right_wheel"):
    stage.GetPrimAtPath(f"{ROBOT}/{name}").RemoveAPI(PhysxSchema.PhysxContactReportAPI)
PhysxSchema.PhysxContactReportAPI.Apply(stage.GetPrimAtPath(f"{ROBOT}/Cube")).CreateThresholdAttr(0.0)

SLIMES = sorted(p.GetPath().pathString for p in stage.GetPrimAtPath(ALIENS).GetChildren() if p.GetName().startswith("Slime"))
GREYS = sorted(p.GetPath().pathString for p in stage.GetPrimAtPath(ALIENS).GetChildren() if p.GetName().startswith("Grey"))


# ---------------- 게임 로직 ----------------
class MoonGame:
    def __init__(self):
        self.best = None
        self._reset()
        app = omni.kit.app.get_app()
        self._subs = [
            omni.physx.get_physx_interface().subscribe_physics_step_events(self._on_step),
            omni.physx.get_physx_simulation_interface().subscribe_contact_report_events(self._on_contact),
            omni.timeline.get_timeline_interface().get_timeline_event_stream().create_subscription_to_pop(self._on_timeline),
            app.get_update_event_stream().create_subscription_to_pop(self._on_update),
        ]
        self._build_ui()

    # --- state ---
    def _reset(self):
        self.state = "READY"
        self.t = 0.0
        self.sim_t = 0.0
        self.hits = 0
        self.hit_log = {}
        self.speed = 0.0
        self.slimes = self.greys = None
        self.robot_xy = (0.0, 0.0)
        self.next_hop = {}
        self.home = {}

    def shutdown(self):
        self._subs = []
        if getattr(self, "win", None):
            self.win.destroy(); self.win = None

    # --- UI ---
    def _build_ui(self):
        self.win = ui.Window("Moon Rally", width=300, height=210, position_x=60, position_y=520)
        big = {"font_size": 26}
        with self.win.frame:
            with ui.VStack(spacing=4):
                self.l_state = ui.Label("", style={"font_size": 18, "color": 0xFF66FFFF})
                self.l_time = ui.Label("", style=big)
                self.l_hits = ui.Label("", style={"font_size": 18})
                self.l_speed = ui.Label("", style={"font_size": 16})
                self.l_best = ui.Label("", style={"font_size": 16, "color": 0xFF00D7FF})
        self._refresh_ui()

    def _refresh_ui(self):
        msg = {"READY": "READY - drive through the GREEN gate",
               "RUNNING": "GO! - reach the CHECKERED gate",
               "FINISHED": "FINISHED! (press Stop to reset)"}[self.state]
        self.l_state.text = msg
        self.l_time.text = f"TIME  {self.t:6.2f} s"
        self.l_hits.text = f"ALIEN HITS: {self.hits}  (+{self.hits * HIT_PENALTY:.0f}s penalty)"
        self.l_speed.text = f"SPEED {self.speed:4.1f} m/s   GRAVITY {MOON_G} m/s^2"
        self.l_best.text = "BEST  " + (f"{self.best:.2f} s" if self.best is not None else "-")

    # --- callbacks ---
    def _on_timeline(self, e):
        if e.type == int(omni.timeline.TimelineEventType.STOP):
            self._reset(); self._refresh_ui()

    def _on_update(self, e):
        tl = omni.timeline.get_timeline_interface()
        if tl.is_playing() and self.slimes is None:
            try:
                from isaacsim.core.prims import RigidPrim
                self.slimes = RigidPrim(SLIMES, name="moon_slimes") if SLIMES else None
                self.greys = RigidPrim(GREYS, name="moon_greys") if GREYS else None
                pos, _ = self.slimes.get_world_poses()
                for i, p in enumerate(pos):
                    self.home[i] = p.copy()
                    self.next_hop[i] = self.sim_t + random.uniform(0.5, 2.5)
            except Exception as ex:
                carb.log_warn(f"[moon_game] view init failed: {ex}")
                self.slimes = self.greys = None
        if self.win:
            self._refresh_ui()

    def _robot_pose(self):
        m = UsdGeom.Xformable(stage.GetPrimAtPath(f"{ROBOT}/Cube")).ComputeLocalToWorldTransform(0)
        t = m.ExtractTranslation()
        return float(t[0]), float(t[1])

    def _on_step(self, dt):
        self.sim_t += dt
        x, y = self._robot_pose()
        self.speed = 0.9 * self.speed + 0.1 * (math.hypot(x - self.robot_xy[0], y - self.robot_xy[1]) / dt)
        self.robot_xy = (x, y)
        # --- 타이머 ---
        if self.state == "READY" and x > START_X and abs(y) <= HALF_W:      # 게이트 안으로 통과해야 인정
            self.state, self.t = "RUNNING", 0.0
        elif self.state == "RUNNING":
            self.t += dt
            if x > FINISH_X and abs(y) <= HALF_W:
                self.state = "FINISHED"
                score = self.t + self.hits * HIT_PENALTY
                self.t = score
                self.best = score if self.best is None else min(self.best, score)
        if self.slimes is None:
            return
        try:
            self._slime_ai()
            self._grey_ai(x, y, dt)
        except Exception as ex:          # 뷰 무효화(정지 직후 등) 시 다음 재생에서 재생성
            carb.log_warn(f"[moon_game] step: {ex}")
            self.slimes = self.greys = None

    def _slime_ai(self):
        pos, quat = self.slimes.get_world_poses()
        vel = self.slimes.get_velocities()
        changed = False
        for i, p in enumerate(pos):
            upz = 1 - 2 * (quat[i, 1] ** 2 + quat[i, 2] ** 2)
            grounded = abs(vel[i, 2]) < 0.08 and p[2] - self.home[i][2] < 0.4
            if grounded and upz > 0.7 and self.sim_t >= self.next_hop[i]:
                to_home = self.home[i][:2] - p[:2]
                drift = to_home * 0.5 if np.linalg.norm(to_home) > 0.6 else np.random.uniform(-0.15, 0.15, 2)
                vel[i, :3] = [drift[0], drift[1], random.uniform(1.6, 2.4)]   # 달 중력: 최고 약 0.8~1.8 m, 체공 2~3 s
                vel[i, 3:] = 0.0
                self.next_hop[i] = self.sim_t + random.uniform(1.0, 3.0)
                changed = True
        if changed:
            self.slimes.set_velocities(vel)

    def _grey_ai(self, rx, ry, dt):
        if self.greys is None:
            return
        pos, quat = self.greys.get_world_poses()
        vel = self.greys.get_velocities()
        for i, p in enumerate(pos):
            w, qx, qy, qz = quat[i]
            upz = 1 - 2 * (qx * qx + qy * qy)
            if upz < 0.8:                       # 넘어졌으면 추적 중지
                continue
            dx, dy = rx - p[0], ry - p[1]
            d = math.hypot(dx, dy)
            if d > 12 or d < 1.2:
                vel[i, 0:2] *= 0.9
                vel[i, 5] = 0
                continue
            yaw = math.atan2(2 * (w * qz + qx * qy), 1 - 2 * (qy * qy + qz * qz))
            err = (math.atan2(dy, dx) - yaw + math.pi) % (2 * math.pi) - math.pi
            spd = 0.6 if abs(err) < 0.6 else 0.15   # 먼저 몸을 돌리고 걷기
            # 속도를 강제로 덮어쓰지 않고 가속도 제한(1.5 m/s^2 * 25kg ~ 37N)으로 접근 -> 로봇이 밀어낼 수 있음
            for k, target in ((0, spd * math.cos(yaw)), (1, spd * math.sin(yaw))):
                vel[i, k] += max(-1.5 * dt, min(1.5 * dt, target - vel[i, k]))
            wz = max(-1.5, min(1.5, 3.0 * err))
            vel[i, 5] += max(-3.0 * dt, min(3.0 * dt, wz - vel[i, 5]))
        self.greys.set_velocities(vel)

    def _on_contact(self, headers, data):
        if self.state != "RUNNING":
            return
        now = self.sim_t
        for h in headers:
            if h.type != omni.physx.bindings._physx.ContactEventType.CONTACT_FOUND:
                continue
            a = str(PhysicsSchemaTools.intToSdfPath(h.actor0))
            b = str(PhysicsSchemaTools.intToSdfPath(h.actor1))
            ca = str(PhysicsSchemaTools.intToSdfPath(h.collider0))
            cb = str(PhysicsSchemaTools.intToSdfPath(h.collider1))
            other = None
            if a.startswith(ROBOT):
                other = b if b.startswith(ALIENS) else cb
            elif b.startswith(ROBOT):
                other = a if a.startswith(ALIENS) else ca
            if not other or not other.startswith(ALIENS + "/"):
                continue
            alien = other.split("/")[3]
            if now - self.hit_log.get(alien, -99) > 3.0:     # 같은 외계인 3초 내 중복 무시
                self.hit_log[alien] = now
                self.hits += 1


old = getattr(builtins, "_moon_game", None)
if old:
    old.shutdown()
builtins._moon_game = MoonGame()
print(f"moon game ready: gravity {MOON_G}, slimes {len(SLIMES)}, greys {len(GREYS)}, course x {START_X}->{FINISH_X}")
