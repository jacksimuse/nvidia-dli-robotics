# 주행 튜닝 값을 그래프 노드의 USD 속성에 직접 기록 (og.Controller.set 은 실행 중 그래프에만 반영되고 저장 시 사라질 수 있음)
import omni.usd, omni.kit.app, omni.graph.core as og
stage = omni.usd.get_context().get_stage()
G = "/Graphs/differential_controller"
VALUES = {
    "ScaleAngular.inputs:value": 2.0,
    "ScaleLinear.inputs:value": 1.5,
    "DifferentialController.inputs:maxAcceleration": 1.4,
    "DifferentialController.inputs:maxDeceleration": 1.4,
    "DifferentialController.inputs:maxAngularAcceleration": 3.0,
}
for k, v in VALUES.items():
    node, attr = k.split(".", 1)
    stage.GetPrimAtPath(f"{G}/{node}").GetAttribute(attr).Set(v)
for _ in range(5):
    await omni.kit.app.get_app().next_update_async()
for k in VALUES:
    node, attr = k.split(".", 1)
    usd = stage.GetPrimAtPath(f"{G}/{node}").GetAttribute(attr).Get()
    print(f"{k:50s} USD={usd}  OG={og.Controller.attribute(f'{G}/{k}').get()}")
