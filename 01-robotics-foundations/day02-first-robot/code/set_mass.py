# 현실적인 질량 지정 (기본: 밀도 1000kg/m^3 로 자동계산 -> 몸체 1000kg, 바퀴 110kg)
import omni.usd
from pxr import UsdPhysics
stage = omni.usd.get_context().get_stage()
R = "/World/SimpleRobot"
MASS = {"Cube": 40.0, "Front_left_wheel": 3.0, "Front_right_wheel": 3.0, "Rear_left_wheel": 3.0, "Rear_right_wheel": 3.0}
for name, kg in MASS.items():
    UsdPhysics.MassAPI.Apply(stage.GetPrimAtPath(f"{R}/{name}")).CreateMassAttr(kg)
print("mass set:", MASS)
