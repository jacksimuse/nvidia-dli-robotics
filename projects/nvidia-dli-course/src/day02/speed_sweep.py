# ScaleLinear(최고 명령 속도)를 단계적으로 올리며 W 가속 -> 키 해제 제동을 측정
import carb.input, omni.appwindow, omni.kit.app, omni.timeline, omni.usd, math
import omni.graph.core as og
from pxr import Usd, UsdGeom
from isaacsim.core.prims import RigidPrim

app = omni.kit.app.get_app()
inp = carb.input.acquire_input_provider()
kb = omni.appwindow.get_default_app_window().get_keyboard()
E = carb.input.KeyboardEventType
stage = omni.usd.get_context().get_stage()
body = stage.GetPrimAtPath("/World/SimpleRobot/Cube")
tl = omni.timeline.get_timeline_interface()
scale = og.Controller.attribute("/Graphs/differential_controller/ScaleLinear.inputs:value")
orig = scale.get()

def pose():
    m = UsdGeom.Xformable(body).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
    t = m.ExtractTranslation(); up = m.TransformDir((0, 0, 1)).GetNormalized()
    return t, math.degrees(math.acos(max(-1, min(1, up[2]))))  # 기울기(수직 대비)

async def frames(n):
    for _ in range(n): await app.next_update_async()

async def run(v_cmd):
    scale.set(v_cmd)
    tl.play(); await frames(30)
    if v_cmd == SPEEDS[0]:
        rp = RigidPrim("/World/SimpleRobot/(Cube|.*_wheel)")
        print("masses:", [round(float(m), 1) for m in rp.get_masses()])
    inp.buffer_keyboard_key_event(kb, E.KEY_PRESS, carb.input.KeyboardInput.W, 0)
    hold = v_cmd / 3.0 + 2.0                      # maxAcceleration 3 m/s^2 + 2초 유지
    n = int(hold * 60); step = 6
    p_prev, _ = pose(); speeds = []; max_tilt = 0; zmin, zmax = 9, -9
    for i in range(0, n, step):
        await frames(step)
        p, tilt = pose()
        speeds.append(math.hypot(p[0] - p_prev[0], p[1] - p_prev[1]) / (step / 60)); p_prev = p
        max_tilt = max(max_tilt, tilt); zmin = min(zmin, p[2]); zmax = max(zmax, p[2])
    t90 = next((i * step / 60 for i, s in enumerate(speeds) if s >= 0.9 * v_cmd), None)
    steady = sum(speeds[-10:]) / 10
    inp.buffer_keyboard_key_event(kb, E.KEY_RELEASE, carb.input.KeyboardInput.W, 0)
    p_brake, _ = pose(); bt = 0; brake_tilt = 0
    while bt < 8:
        await frames(6); bt += 0.1
        p, tilt = pose(); brake_tilt = max(brake_tilt, tilt)
        if math.hypot(p[0] - p_prev[0], p[1] - p_prev[1]) / 0.1 < 0.02: break
        p_prev = p
    dist = math.hypot(p[0] - p_brake[0], p[1] - p_brake[1])
    tl.stop(); await frames(5)
    print(f"cmd {v_cmd:5.1f} m/s | 도달 {steady:5.2f} m/s (peak {max(speeds):5.2f}) | 90%도달 {t90 if t90 is None else round(t90,2)}s"
          f" | 주행중 최대기울기 {max_tilt:4.1f}° 높이 {zmin:.3f}~{zmax:.3f} | 제동 {bt:.1f}s {dist:.2f}m 기울기 {brake_tilt:4.1f}°")

SPEEDS = [1.5, 3.0, 5.0, 8.0, 12.0, 20.0, 30.0]
for v in SPEEDS:
    await run(v)
scale.set(orig)
print("ScaleLinear restored to", orig)
