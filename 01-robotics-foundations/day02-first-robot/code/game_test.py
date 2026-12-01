# 게임 자동 테스트: W 로 직진하며 타이머/충돌/외계인 움직임 기록
import builtins, carb.input, omni.appwindow, omni.kit.app, omni.timeline, omni.usd
from pxr import Usd, UsdGeom
app = omni.kit.app.get_app(); stage = omni.usd.get_context().get_stage()
inp = carb.input.acquire_input_provider(); kb = omni.appwindow.get_default_app_window().get_keyboard()
K = carb.input.KeyboardInput; E = carb.input.KeyboardEventType
tl = omni.timeline.get_timeline_interface(); g = builtins._moon_game

def P(p):
    t = UsdGeom.Xformable(stage.GetPrimAtPath(p)).ComputeLocalToWorldTransform(Usd.TimeCode.Default()).ExtractTranslation()
    return f"({t[0]:.1f},{t[1]:.1f},{t[2]:.2f})"

async def f(n):
    for _ in range(n): await app.next_update_async()

tl.play(); await f(30)
inp.buffer_keyboard_key_event(kb, E.KEY_PRESS, K.W, 0)
for i in range(32):
    await f(60)
    if i % 3 == 2 or g.state == "FINISHED":
        print(f"t={i+1:2d}s {g.state:8s} timer={g.t:5.2f} hits={g.hits} spd={g.speed:.2f} "
              f"robot={P('/World/SimpleRobot/Cube')} slime00={P('/World/Aliens/Slime_00')} "
              f"grey02={P('/World/Aliens/Grey_02')} grey05={P('/World/Aliens/Grey_05')}")
    if g.state == "FINISHED":
        break
inp.buffer_keyboard_key_event(kb, E.KEY_RELEASE, K.W, 0); await f(60)
print("hit log:", g.hit_log, "best:", g.best)
tl.stop(); await f(5)
print("after stop:", g.state, g.t, g.hits, "best kept:", g.best)
