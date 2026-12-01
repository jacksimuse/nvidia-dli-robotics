# Auto Drive — S-course autonomous driving for carter (pure pursuit)
#
# 사용법: Isaac Sim 에서 carter.usd 를 연 상태로 Window > Script Editor 에서 이 파일을 열고 Run
#   -> "Auto Drive" 창이 뜸. [Start] 누르면:
#      1) Play (멈춰 있으면 자동으로 재생)
#      2) 현재 로봇 위치 -> Cube 앞까지 통로 가운데로 가는 경로 계산
#      3) 경로를 따라 주행, Cube 앞(1.35 m)에서 정지
#   [Stop] 누르면 즉시 정지. 주행 중에는 키보드 조종 그래프를 끄고, 끝나면 다시 켭니다.
# lap_recorder.py 를 같이 켜 두면 시간/충돌이 그대로 기록됩니다.

import asyncio, builtins, heapq, math
import numpy as np
import omni.graph.core as og, omni.kit.app, omni.timeline, omni.ui as ui, omni.usd
from pxr import UsdGeom

AD_ROBOT_ROOT = "/World/carter/chassis_link"     # articulation root
AD_WALLS = ["/World/Course/LeftWall", "/World/Course/RightWall"]
AD_GOAL = "/World/Cube"
AD_KEYBOARD_GRAPH = "/Graphs/differential_controller"
AD_WHEEL_R, AD_WHEEL_BASE = 0.24, 0.62              # same as the keyboard DifferentialController
AD_ROBOT_HALF_WIDTH = 0.6                        # planning clearance (m)
AD_STOP_DIST = 1.35                              # stop when chassis is this close to the cube centre
AD_LOOKAHEAD = 1.0                             # minimum; grows with speed
AD_DEFAULT_SPEED = 1.6
AD_SPEED_LIMIT = 1.6        # carter spins out in the S-corners above ~1.6 m/s (tested 2.0/2.5/3.0)
AD_MAX_YAW_RATE = 2.0                          # rad/s
AD_MAX_ACC = 2.0                               # m/s^2
AD_MAX_YAW_ACC = 4.0                           # rad/s^2
AD_MAX_LAT_ACC = 1.2                           # m/s^2, v*omega limit in corners


def plan_path(start, obstacles, goal, res=0.1):
    """Grid Dijkstra; walls = consecutive obstacles joined into polylines, cost prefers the corridor centre."""
    walls = [np.array(w) for w in obstacles]
    allp = np.vstack(walls + [np.array([start, goal])])
    x0, y0 = allp.min(0) - 4
    x1, y1 = allp.max(0) + 4
    xs, ys = np.arange(x0, x1, res), np.arange(y0, y1, res)
    X, Y = np.meshgrid(xs, ys)
    D = np.full(X.shape, 1e9)
    for W in walls:
        for a, b in zip(W[:-1], W[1:]):
            ab = b - a
            t = np.clip(((X - a[0]) * ab[0] + (Y - a[1]) * ab[1]) / (ab @ ab), 0, 1)
            D = np.minimum(D, np.hypot(X - a[0] - t * ab[0], Y - a[1] - t * ab[1]) - 0.5)
    D = np.minimum(D, np.maximum(np.abs(X - goal[0]), np.abs(Y - goal[1])) - 0.5)
    free = D > AD_ROBOT_HALF_WIDTH
    idx = lambda p: (int(round((p[1] - ys[0]) / res)), int(round((p[0] - xs[0]) / res)))
    s = idx(start)
    # goal cell: nearest free cell around the cube at about AD_STOP_DIST
    best = None
    for k in range(36):
        a = 2 * math.pi * k / 36
        c = idx((goal[0] + (AD_STOP_DIST - 0.1) * math.cos(a), goal[1] + (AD_STOP_DIST - 0.1) * math.sin(a)))
        if free[c] and (best is None or math.dist(c, s) < math.dist(best, s)):
            best = c
    g = best
    free[s] = True
    dist, prev, pq = {s: 0.0}, {}, [(0.0, s)]
    nb = [(dr, dc, math.hypot(dr, dc)) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if dr or dc]
    while pq:
        d, u = heapq.heappop(pq)
        if u == g:
            break
        if d > dist[u]:
            continue
        for dr, dc, w in nb:
            v = (u[0] + dr, u[1] + dc)
            if 0 <= v[0] < free.shape[0] and 0 <= v[1] < free.shape[1] and free[v]:
                nd = d + w * (1 + 3.0 / max(D[v], 0.3))
                if nd < dist.get(v, 1e18):
                    dist[v], prev[v] = nd, u
                    heapq.heappush(pq, (nd, v))
    if g is None or g not in prev:
        return None
    cells = [g]
    while cells[-1] != s:
        cells.append(prev[cells[-1]])
    path = [(xs[c], ys[r]) for r, c in cells[::-1]]
    pts = [path[0]]
    for p in path[1:]:
        if math.dist(p, pts[-1]) >= 0.4:
            pts.append(p)
    pts.append(path[-1])
    a = np.array(pts)
    for _ in range(3):
        a[1:-1] = (a[:-2] + 2 * a[1:-1] + a[2:]) / 4
    return a


class AutoDrive:
    def __init__(self):
        self.task = None
        self.status = "Idle"
        self.info = ""
        self._build_ui()
        self._ui_sub = omni.kit.app.get_app().get_update_event_stream().create_subscription_to_pop(self._refresh)

    # ---------- UI ----------
    def _build_ui(self):
        self.win = ui.Window("Auto Drive", width=300, height=170)
        with self.win.frame:
            with ui.VStack(spacing=5, height=0):
                self.l_status = ui.Label("", style={"font_size": 18})
                self.l_info = ui.Label("", word_wrap=True)
                with ui.HStack(height=24):
                    ui.Label("Max speed (m/s)", width=120)
                    self.speed = ui.FloatField()
                    self.speed.model.set_value(AD_DEFAULT_SPEED)
                with ui.HStack(height=28, spacing=6):
                    ui.Button("Start", clicked_fn=self.start)
                    ui.Button("Stop", clicked_fn=self.stop)

    def _refresh(self, _e):
        self.l_status.text = f"Status: {self.status}"
        self.l_info.text = self.info

    # ---------- control ----------
    def start(self):
        if self.task and not self.task.done():
            return
        self.task = asyncio.ensure_future(self._run())

    def stop(self):
        if self.task and not self.task.done():
            self.task.cancel()

    async def _run(self):
        app = omni.kit.app.get_app()
        tl = omni.timeline.get_timeline_interface()
        st = omni.usd.get_context().get_stage()
        graph = og.get_graph_by_path(AD_KEYBOARD_GRAPH) if st.GetPrimAtPath(AD_KEYBOARD_GRAPH).IsValid() else None
        art = None
        try:
            from isaacsim.core.prims import SingleArticulation
            from isaacsim.core.utils.types import ArticulationAction
            if not tl.is_playing():
                tl.play()
                for _ in range(15):
                    await app.next_update_async()
            art = SingleArticulation(AD_ROBOT_ROOT, name="auto_drive_carter")
            art.initialize()
            names = art.dof_names
            iL, iR = names.index("left_wheel"), names.index("right_wheel")

            def pose():
                p, q = art.get_world_pose()
                w, x, y, z = q
                return np.array(p[:2]), math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))

            def cmd(v, om):
                vel = np.zeros(len(names))
                vel[iL] = (v - om * AD_WHEEL_BASE / 2) / AD_WHEEL_R
                vel[iR] = (v + om * AD_WHEEL_BASE / 2) / AD_WHEEL_R
                art.apply_action(ArticulationAction(joint_velocities=vel))

            cache = UsdGeom.XformCache()
            def xy(prim):
                t = cache.GetLocalToWorldTransform(prim).ExtractTranslation()
                return (t[0], t[1])
            obstacles = [[xy(p) for p in st.GetPrimAtPath(w).GetChildren()] for w in AD_WALLS]
            goal = np.array(xy(st.GetPrimAtPath(AD_GOAL)))
            obs_all = np.array([p for w in obstacles for p in w])

            self.status = "Planning..."
            await app.next_update_async()
            p, h = pose()
            wp = plan_path(tuple(p), obstacles, tuple(goal))
            if wp is None:
                self.status = "No path found"
                return
            length = float(np.sum(np.hypot(*np.diff(wp, axis=0).T)))
            if graph:
                graph.set_disabled(True)
            self.status = "Driving"
            vmax = max(0.1, min(AD_SPEED_LIMIT, self.speed.model.get_value_as_float()))
            ld = max(AD_LOOKAHEAD, 0.4 + 0.6 * vmax)
            k, t, min_clear = 0, 0.0, 9.0
            v_cmd, om_cmd = 0.0, 0.0
            while tl.is_playing():
                p, h = pose()
                min_clear = min(min_clear, float(np.min(np.hypot(*(obs_all - p).T)) - 0.5))
                d_goal = float(np.linalg.norm(goal - p))
                self.info = f"path {length:.1f} m | waypoint {k}/{len(wp)-1} | to goal {d_goal:.2f} m | min clearance {min_clear:.2f} m"
                if d_goal < AD_STOP_DIST:
                    break
                while k < len(wp) - 1 and np.linalg.norm(wp[k] - p) < ld:
                    k += 1
                tgt = wp[k]
                a = math.atan2(tgt[1] - p[1], tgt[0] - p[0]) - h
                a = (a + math.pi) % (2 * math.pi) - math.pi
                if abs(a) > 1.0:                                    # big heading error: turn in place, gently
                    v_t, om_t = 0.0, max(-1.0, min(1.0, 1.5 * a))
                else:                                               # pure pursuit
                    v_t = vmax * max(0.15, math.cos(a)) ** 2
                    v_t = min(v_t, 0.4 + 0.8 * (d_goal - AD_STOP_DIST))   # brake before the goal
                    om_t = max(-AD_MAX_YAW_RATE, min(AD_MAX_YAW_RATE, 2.0 * math.sin(a) * max(v_t, 0.3) / ld))
                    if abs(v_t * om_t) > AD_MAX_LAT_ACC:              # corner speed limit (avoid spin-out)
                        v_t = max(0.3, AD_MAX_LAT_ACC / abs(om_t))
                dt = 1 / 60                                         # slew-rate limits (no sudden jumps)
                v_cmd += max(-AD_MAX_ACC * dt, min(AD_MAX_ACC * dt, v_t - v_cmd))
                om_cmd += max(-AD_MAX_YAW_ACC * dt, min(AD_MAX_YAW_ACC * dt, om_t - om_cmd))
                cmd(v_cmd, om_cmd)
                if getattr(self, "debug", None) is not None:
                    self.debug.append((round(t, 3), round(p[0], 3), round(p[1], 3), round(math.degrees(h), 1), round(math.degrees(a), 1), round(v_cmd, 2), round(om_cmd, 2), k))
                await app.next_update_async()
                t += 1 / 60
            for _ in range(30):
                if not tl.is_playing():
                    break
                cmd(0, 0)
                await app.next_update_async()
            self.status = "Arrived" if tl.is_playing() else "Stopped (timeline)"
        except asyncio.CancelledError:
            if art is not None and tl.is_playing():
                vel = np.zeros(art.num_dof)
                from isaacsim.core.utils.types import ArticulationAction
                art.apply_action(ArticulationAction(joint_velocities=vel))
            self.status = "Stopped"
        except Exception as e:
            self.status = f"Error: {e}"
            raise
        finally:
            if graph:
                graph.set_disabled(False)

    def shutdown(self):
        self.stop()
        self._ui_sub = None
        if self.win:
            self.win.destroy()
            self.win = None


if getattr(builtins, "_auto_drive", None):
    builtins._auto_drive.shutdown()
builtins._auto_drive = AutoDrive()
print("[AutoDrive] ready - press Start in the 'Auto Drive' window")
