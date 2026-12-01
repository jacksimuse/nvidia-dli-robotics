# 키보드 입력을 주입해 주행 응답을 측정 (재생 -> W 가속 -> W+D 선회 -> 키 해제 감속 -> 정지)
import carb.input, omni.appwindow, omni.kit.app, omni.timeline, omni.usd, math
from pxr import Usd, UsdGeom
from isaacsim.core.prims import RigidPrim

app = omni.kit.app.get_app()
inp = carb.input.acquire_input_provider()
kb = omni.appwindow.get_default_app_window().get_keyboard()
K = carb.input.KeyboardInput
stage = omni.usd.get_context().get_stage()
body = stage.GetPrimAtPath("/World/SimpleRobot/Cube")
tl = omni.timeline.get_timeline_interface()

def key(k, down):
    inp.buffer_keyboard_key_event(kb, carb.input.KeyboardEventType.KEY_PRESS if down else carb.input.KeyboardEventType.KEY_RELEASE, k, 0)

def state():
    m = UsdGeom.Xformable(body).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
    t = m.ExtractTranslation(); fx = m.TransformDir((1, 0, 0))
    return (t[0], t[1]), math.atan2(fx[1], fx[0])

async def frames(n):
    for _ in range(n): await app.next_update_async()

async def phase(name, secs, log_every=0.25):
    dt = 1 / 60
    p0, y0 = state(); t = 0.0
    print(f"--- {name}")
    while t < secs - 1e-6:
        await frames(int(log_every / dt))
        p1, y1 = state(); t += log_every
        v = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / log_every
        dy = (y1 - y0 + math.pi) % (2 * math.pi) - math.pi
        print(f"t={t:4.2f}s  speed={v:5.2f} m/s  yaw_rate={math.degrees(dy / log_every):7.1f} deg/s")
        p0, y0 = p1, y1

tl.play(); await frames(30)
rp = RigidPrim("/World/SimpleRobot/(Cube|.*_wheel)")
print("masses:", dict(zip([p.split('/')[-1] for p in rp.prim_paths], [round(float(m), 1) for m in rp.get_masses()])))
key(K.W, True);  await phase("W (accelerate)", 2.5)
key(K.D, True);  await phase("W+D (turn while moving)", 2.0)
key(K.D, False); key(K.W, False); await phase("release (brake)", 1.5)
tl.stop(); await frames(5)
