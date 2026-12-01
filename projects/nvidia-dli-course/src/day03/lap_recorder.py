# Lap Recorder — S자 코스 주행 시간 · 충돌 횟수 기록
#
# 사용법: Isaac Sim 에서 carter.usd 를 연 상태로 Window > Script Editor 에서 이 파일을 열고 Run.
#   - 출발 게이트(흰 출발선 위치)를 로봇이 지나면 타이머 시작
#   - LeftWall / RightWall 장애물에 부딪힐 때마다 충돌 +1 (같은 장애물에 붙어 있는 동안은 1번만)
#   - 골 존(초록 패드 위)에 들어가면 타이머 정지 -> runs.csv 에 기록
#   - 도착 전에 Stop 하면 DNF 로 기록, Stop 하면 다음 주행 준비 상태로 초기화
# 시간은 시뮬레이션 시간(물리 스텝 합)이라 PC 속도와 무관하게 공정합니다.
# 다시 Run 해도 이전 기록기는 정리되고 새로 시작합니다.

import builtins, csv, datetime, os
import carb, omni.kit.app, omni.physx, omni.timeline, omni.ui as ui, omni.usd
from pxr import Gf, PhysicsSchemaTools, PhysxSchema, UsdGeom, UsdPhysics

LR_ROBOT = "/World/carter"
LR_WALLS = ["/World/Course/LeftWall", "/World/Course/RightWall"]
LR_TRIG_ROOT = "/World/Course/Triggers"
LR_START = f"{LR_TRIG_ROOT}/StartGate"
LR_GOAL = f"{LR_TRIG_ROOT}/GoalZone"
LR_HIT_COOLDOWN = 0.3   # 같은 장애물을 이 시간(초) 안에 다시 건드리면 같은 충돌로 봄


class LapRecorder:
    def __init__(self):
        self.ctx = omni.usd.get_context()
        self.stage = self.ctx.get_stage()
        self.csv_path = os.path.join(os.path.dirname(self.ctx.get_stage_url()) or os.getcwd(), "runs.csv")
        self._setup_stage()
        self._reset()
        self.best = self._load_best()
        self._build_ui()
        sim = omni.physx.get_physx_simulation_interface()
        self._sim = sim
        self._trig_sub = sim.subscribe_physics_trigger_report_events(self._on_trigger)
        self._contact_sub = sim.subscribe_contact_report_events(self._on_contact)
        self._step_sub = omni.physx.get_physx_interface().subscribe_physics_step_events(self._on_step)
        self._stop_sub = omni.timeline.get_timeline_interface().get_timeline_event_stream().create_subscription_to_pop_by_type(
            int(omni.timeline.TimelineEventType.STOP), self._on_stop)
        self._ui_sub = omni.kit.app.get_app().get_update_event_stream().create_subscription_to_pop(self._refresh_ui)
        if omni.timeline.get_timeline_interface().is_playing():
            carb.log_warn("[LapRecorder] Installed while playing: press Stop, then Play again to apply triggers/contact reports.")
            self.status = "Press Stop, then Play"

    # ---------- stage 준비 ----------
    def _box_trigger(self, path, center, size):
        cube = UsdGeom.Cube.Define(self.stage, path)
        cube.CreateSizeAttr(1.0)
        x = UsdGeom.Xformable(cube)
        x.ClearXformOpOrder()
        x.AddTranslateOp().Set(Gf.Vec3d(*center))
        x.AddScaleOp().Set(Gf.Vec3f(*size))
        UsdPhysics.CollisionAPI.Apply(cube.GetPrim())
        PhysxSchema.PhysxTriggerAPI.Apply(cube.GetPrim())
        cube.MakeInvisible()

    def _setup_stage(self):
        st = self.stage
        if not st.GetPrimAtPath(LR_TRIG_ROOT).IsValid():
            UsdGeom.Xform.Define(st, LR_TRIG_ROOT)
        # 트리거는 z 0.35~1.55 m: 라이다 스캔 평면(z≈0.24)보다 위라 라이다/ROS /scan 에 잡히지 않고, 로봇 차체(~0.66 m)는 닿음
        # 출발 게이트: 흰 출발선(y=-1.6) 위 세운 벽. 오른쪽 벽 첫 틈으로 들어와도 지나가도록 넓게.
        self._box_trigger(LR_START, (6.3, -1.6, 0.95), (6.6, 0.4, 1.2))
        # 골 존: 초록 패드 위 공간
        pad = st.GetPrimAtPath("/World/Course/GoalPad")
        cx, cy = (pad.GetAttribute("xformOp:translate").Get()[:2] if pad.IsValid()
                  else st.GetPrimAtPath("/World/Cube").GetAttribute("xformOp:translate").Get()[:2])
        self._box_trigger(LR_GOAL, (cx, cy, 0.95), (2.5, 2.5, 1.2))
        # 장애물 충돌 보고 켜기
        self.obstacles = set()
        for w in LR_WALLS:
            for p in st.GetPrimAtPath(w).GetChildren():
                api = PhysxSchema.PhysxContactReportAPI.Apply(p)
                api.CreateThresholdAttr().Set(0.0)
                self.obstacles.add(str(p.GetPath()))

    # ---------- 상태 ----------
    def _reset(self):
        self.state = "READY"          # READY -> RUNNING -> FINISHED
        self.status = "Ready - cross the start line"
        self.t = 0.0
        self.sim_t = 0.0
        self.hits = []
        self.active = {}               # obstacle -> 접촉 중인 로봇 링크 집합
        self.last_hit = {}

    def _load_best(self):
        best = None
        if os.path.exists(self.csv_path):
            with open(self.csv_path, newline="") as f:
                for r in csv.DictReader(f):
                    if r.get("result") == "FINISH":
                        k = (int(r["collisions"]), float(r["time_s"]))
                        best = k if best is None or k < best else best
        return best

    def _write(self, result):
        new = not os.path.exists(self.csv_path)
        with open(self.csv_path, "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["datetime", "result", "time_s", "collisions", "hit_obstacles"])
            w.writerow([datetime.datetime.now().isoformat(timespec="seconds"), result, f"{self.t:.2f}",
                        len(self.hits), ";".join(self.hits)])
        print(f"[LapRecorder] {result}: {self.t:.2f}s, collisions {len(self.hits)} -> {self.csv_path}")

    # ---------- 콜백 ----------
    @staticmethod
    def _is_robot(path):
        return path == LR_ROBOT or path.startswith(LR_ROBOT + "/")

    def _on_step(self, dt):
        self.sim_t += dt
        if self.state == "RUNNING":
            self.t += dt

    def _on_trigger(self, e):
        if e.event_type != omni.physx.bindings._physx.TriggerEventType.TRIGGER_ON_ENTER:
            return
        trig = str(PhysicsSchemaTools.intToSdfPath(e.trigger_collider_prim_id))
        other = str(PhysicsSchemaTools.intToSdfPath(e.other_collider_prim_id))
        if not self._is_robot(other):
            return
        if trig == LR_START and self.state == "READY":
            self.state, self.t, self.hits = "RUNNING", 0.0, []
            self.status = "Running"
        elif trig == LR_GOAL and self.state == "RUNNING":
            self.state = "FINISHED"
            self.status = "FINISHED!"
            self._write("FINISH")
            k = (len(self.hits), self.t)
            if self.best is None or k < self.best:
                self.best = k
                self.status = "FINISHED! New best"

    def _on_contact(self, headers, data):
        CT = omni.physx.bindings._physx.ContactEventType
        for h in headers:
            a0 = str(PhysicsSchemaTools.intToSdfPath(h.actor0))
            a1 = str(PhysicsSchemaTools.intToSdfPath(h.actor1))
            if a0 in self.obstacles and self._is_robot(a1):
                obs, rob = a0, a1
            elif a1 in self.obstacles and self._is_robot(a0):
                obs, rob = a1, a0
            else:
                continue
            links = self.active.setdefault(obs, set())
            if h.type == CT.CONTACT_FOUND:
                fresh = not links and self.sim_t - self.last_hit.get(obs, -1e9) > LR_HIT_COOLDOWN
                links.add(rob)
                if fresh and self.state == "RUNNING":
                    self.hits.append(obs.rsplit("/", 1)[-1])
                self.last_hit[obs] = self.sim_t
            elif h.type == CT.CONTACT_LOST:
                links.discard(rob)
                self.last_hit[obs] = self.sim_t

    def _on_stop(self, _e):
        if self.state == "RUNNING":
            self._write("DNF")
        self._reset()

    # ---------- UI ----------
    def _build_ui(self):
        self.win = ui.Window("Lap Recorder", width=320, height=190)
        with self.win.frame:
            with ui.VStack(spacing=4, height=0):
                self.l_status = ui.Label("", style={"font_size": 18})
                self.l_time = ui.Label("", style={"font_size": 30})
                self.l_hits = ui.Label("", style={"font_size": 20})
                self.l_last = ui.Label("", word_wrap=True)
                self.l_best = ui.Label("")
                ui.Button("Reset (ready for next run)", clicked_fn=self._reset, height=24)

    def _refresh_ui(self, _e):
        self.l_status.text = f"Status: {self.status}"
        self.l_time.text = f"{self.t:6.2f} s"
        self.l_hits.text = f"Collisions: {len(self.hits)}"
        self.l_last.text = "Hit: " + (", ".join(self.hits[-6:]) if self.hits else "-")
        self.l_best.text = ("Best: %d hits / %.2f s" % self.best) if self.best else "Best: -"

    def shutdown(self):
        if self._trig_sub is not None:
            self._sim.unsubscribe_physics_trigger_report_events(self._trig_sub)
        self._trig_sub = self._contact_sub = self._step_sub = self._stop_sub = self._ui_sub = None
        if self.win:
            self.win.destroy()
            self.win = None


if getattr(builtins, "_lap_recorder", None):
    builtins._lap_recorder.shutdown()
builtins._lap_recorder = LapRecorder()
print("[LapRecorder] ready. CSV:", builtins._lap_recorder.csv_path)
