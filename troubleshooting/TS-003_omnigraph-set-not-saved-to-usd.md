---
type: troubleshooting
id: TS-003
title: 코드로 만든 Nova Carter 차동 구동 그래프의 바퀴 이름 빠짐 — og.Controller 값이 USD에 저장 안 됨
date: 2026-12-04
project: general
tags: [isaac-sim, omnigraph, ros2, usd, amr]
status: solved
related: [TS-002]
---

# TS-003 · 코드로 만든 Nova Carter 차동 구동 그래프의 바퀴 이름 빠짐 — og.Controller 값이 USD에 저장 안 됨

Day 09 실습에서 GUI로 만든 ROS 2 그래프(라이다 · `/cmd_vel` 차동 구동 · 네임스페이스)를 `build_carter_ros_graphs.py`(`og.Controller.edit`)로 다시 만들어 `nova_carter_ROS_py.usd`에 저장했다. 그런데 코드로 만든 파일은 그래프가 제대로 동작하지 않았다. 반면 스크립트 실행 로그에는 값이 정상으로 찍혀 원인이 바로 보이지 않았다.

## 증상

**① 스크립트 실행 로그는 정상처럼 보임**
```text
[build] jointNames = ['joint_wheel_left', 'joint_wheel_right']
[build] saved /home/choi/nvidia_dli/sim_interfaces_assets/Starting_Point/nova_carter_ROS_py.usd
```

**② 저장된 파일을 텍스트로 풀어 보면 값이 없음** (`Sdf.Layer.ExportToString()` 결과)
```usda
def OmniGraphNode "ArrayNames"
{
    custom int inputs:arraySize = 2
    custom token inputs:arrayType = "token[]" ( ... )
    custom token inputs:input0 (
        customData = {
            dictionary omni = {
                dictionary graph = {
                    token attrValue = "joint_wheel_left"
                    string resolvedType = "token"
                }
            }
        }
    )
    custom token inputs:input1
    token node:type = "omni.graph.nodes.ConstructArray"
    ...
}
```
GUI로 만든 `nova_carter_ROS.usd`의 같은 노드:
```usda
    custom token inputs:input0 = "joint_wheel_left" ( customData = { ... } )
    custom token inputs:input1 = "joint_wheel_right"
```

| `ArrayNames` 속성 | GUI 버전 (정상) | 코드 버전 (문제) |
|---|---|---|
| `inputs:input0` | `= "joint_wheel_left"` | 값 없음 (customData 메타데이터에만 흔적이 남음) |
| `inputs:input1` | `= "joint_wheel_right"` | 값 없음 |

→ 파일을 다시 열면 `ArticulationController.inputs:jointNames`(← `ArrayNames.outputs:array`)에 바퀴 이름이 없다. 그러면 Differential Controller가 계산한 바퀴 속도를 어느 관절에 줄지 모른다.

> 고치기 전 파일을 Isaac Sim에서 열어 실행 중 `jointNames` 값을 직접 확인하지는 않았다(그때 브리지가 꺼져 있었음). 원인은 저장된 파일 내용 비교로 판단했고, 고친 뒤 동작은 아래 "확인 방법"에서 실측했다.

## 환경
| 항목 | 값 |
|---|---|
| OS · 위치 | Ubuntu 24.04 호스트 (Linux) |
| 관련 소프트웨어 · 버전 | Isaac Sim 5.1 (Full, `~/nvidia_dli/isaacsim`), ROS 2 Jazzy (`/opt/ros/jazzy`), `RMW_IMPLEMENTATION=rmw_fastrtps_cpp`, 도메인 27 |
| 스크립트 | `~/nvidia_dli/work/day09/labs/build_carter_ros_graphs.py` (headless `SimulationApp`) |
| 입력 → 출력 | `sim_interfaces_assets/Starting_Point/nova_carter.usd` → `nova_carter_ROS_py.usd` |
| 비교 대상 | GUI로 만든 `nova_carter_ROS.usd` |

## 원인
- `og.Controller.attribute(path).set(value)`는 OmniGraph가 실행 중에 쓰는 메모리(**Fabric**)에만 값을 쓴다. **USD 레이어에는 반영되지 않는다.**
  - `ConstructArray`의 `input0/1`은 타입이 나중에 정해지는 **확장 속성(extended attribute)**이다. 그래서 `input0`은 customData에 `attrValue` 흔적만 남았고, 나중에 만든 `input1`은 그마저 없었다.
- `omni.usd.get_context().save_as_stage()`는 **USD 레이어만** 저장한다 → 바퀴 이름이 빠진 채 저장됐다.
- 확인 출력(`og.Controller.attribute(...).get()`)도 같은 Fabric에서 읽어 정상으로 보였다 → 문제가 가려졌다.

## 해결

**① 스크립트 수정** (`build_carter_ros_graphs.py`)
```diff
- og.Controller.attribute(ROBOT + "/differential_controller/ArrayNames.inputs:input0").set("joint_wheel_left")
- og.Controller.attribute(ROBOT + "/differential_controller/ArrayNames.inputs:input1").set("joint_wheel_right")
+ # og.Controller.attribute().set() 은 Fabric(실행 중 메모리)에만 써서 save_as_stage() 에 남지 않는다
+ # → USD 속성에도 직접 써 준다.
+ for i, name in enumerate(["joint_wheel_left", "joint_wheel_right"]):
+     path = f"{ROBOT}/differential_controller/ArrayNames.inputs:input{i}"
+     stage.GetAttributeAtPath(path).Set(name)   # USD (파일에 저장됨)
+     og.Controller.attribute(path).set(name)    # 실행 중 값
```
```diff
- print("[build] jointNames =", [og.Controller.attribute(f"{arr}.inputs:input{i}").get() for i in (0, 1)], flush=True)
+ print("[build] jointNames (USD) =", [stage.GetAttributeAtPath(f"{arr}.inputs:input{i}").Get() for i in (0, 1)], flush=True)
```

**② USD 다시 만들기** — ROS 환경 변수는 `scripts/isaac-sim-ros.sh`와 같게 맞춘다
```bash
cd ~/nvidia_dli/work/day09/labs
A=~/nvidia_dli/sim_interfaces_assets/Starting_Point
cp $A/nova_carter_ROS_py.usd /tmp/nova_carter_ROS_py.before.usd    # 백업
export ROS_DOMAIN_ID=27 ROS_DISTRO=jazzy RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export LD_LIBRARY_PATH="${LD_LIBRARY_PATH:+$LD_LIBRARY_PATH:}$HOME/nvidia_dli/isaacsim/exts/isaacsim.ros2.bridge/jazzy/lib"
~/nvidia_dli/isaacsim/python.sh build_carter_ros_graphs.py \
    --usd $A/nova_carter.usd --out $A/nova_carter_ROS_py.usd
```
```text
[build] jointNames (USD) = ['joint_wheel_left', 'joint_wheel_right']
[build] saved /home/choi/nvidia_dli/sim_interfaces_assets/Starting_Point/nova_carter_ROS_py.usd
```

**참고 — 바이너리 USD(usdc)를 Isaac Sim 없이 텍스트로 보기** (시스템 python에는 `pxr`이 없고, `python.sh -c`로도 import가 안 됨)
```bash
cd ~/nvidia_dli/isaacsim
L=$PWD/extscache/omni.usd.libs-1.0.1+69cbf6ad.lx64.r.cp311
PYTHONPATH=$L LD_LIBRARY_PATH=$L/bin ./kit/python/bin/python3 -c "
from pxr import Sdf; import sys
print(Sdf.Layer.FindOrOpen(sys.argv[1]).ExportToString())" <파일>.usd > out.usda
diff nova_carter_ROS.usda nova_carter_ROS_py.usda     # GUI 버전과 비교
```

## 확인 방법

**① 저장된 파일에 값이 있는지** (위 `pxr`로 `Sdf.Layer` 직접 읽기)
```text
0 joint_wheel_left
1 joint_wheel_right
```

**② Isaac Sim에서 열고 Play** — `scripts/isaac-sim-ros.sh --exec claude_bridge/bridge_server.py`로 실행
```text
open: True
USD   jointNames: ['joint_wheel_left', 'joint_wheel_right']
OG    jointNames: ['joint_wheel_left', 'joint_wheel_right']
```

**③ ROS 2로 `/cmd_vel` 보내 실제 이동 확인** (도메인 27)
```text
$ ros2 topic list
/cmd_vel  /joint_states  /odom  /xt_32/point_cloud
== 정지 상태
chassis xyz: [-0.003, 0.0, 0.0]
wheel cmd: [0. 0.]
== 직진 0.5 m/s 중      (ros2 topic pub -r 10 /cmd_vel ... "{linear: {x: 0.5}}")
chassis xyz: [1.073, 0.003, -0.0]
wheel cmd: [3.57142857 3.57142857]
== 제자리 회전 1 rad/s 중  ("{angular: {z: 1.0}}")
wheel cmd: [-1.475  1.475]
yaw deg: 54.5
== point_cloud
$ ros2 topic hz /xt_32/point_cloud
average rate: 60.061
```

| 확인 항목 | 측정값 | 기대값 | 판정 |
|---|---|---|---|
| 관절 이름 (파일 / 실행 중) | 둘 다 `['joint_wheel_left', 'joint_wheel_right']` | 같음 | ✅ |
| 직진 `linear.x = 0.5` | 바퀴 `[3.57, 3.57]`, x 방향 약 1 m 이동 | 0.5 / 0.14 = 3.57 | ✅ |
| 회전 `angular.z = 1.0` | 바퀴 `[-1.475, +1.475]`, 반시계 약 54° | 1.0 × 0.413 / 2 / 0.14 = 1.475 | ✅ |
| 라이다 | `/xt_32/point_cloud` 약 60 Hz | 발행됨 | ✅ |

- 회전 단계 직전에도 로봇이 x로 약 1 m 더 간 것은 버그가 아니다. `ROS2SubscribeTwist`가 **마지막으로 받은 명령을 계속 유지**하기 때문이다 → 멈추려면 0 명령(`ros2 topic pub -t 3 /cmd_vel geometry_msgs/msg/Twist "{}"`)을 따로 보낸다.

## 시도했지만 안 된 것
- **ROS 환경 변수 없이 `python.sh build_carter_ros_graphs.py` 실행** — ROS 2 브리지가 시작하지 못하고 그래프를 만들다 멈췄다(출력 파일은 바뀌지 않음):
  ```text
  [Error] [isaacsim.ros2.bridge.impl.extension] ROS2 Bridge startup failed
  Could not load the dynamic library from /home/choi/nvidia_dli/isaacsim/exts/isaacsim.ros2.bridge/jazzy/lib/librmw_implementation.so. Error: libament_index_cpp.so: cannot open shared object file: No such file or directory
  ...
    File "/home/choi/nvidia_dli/work/day09/labs/build_carter_ros_graphs.py", line 46, in <module>
      og.Controller.edit(
  ```
  → `LD_LIBRARY_PATH`에 `isaacsim.ros2.bridge/jazzy/lib`를 넣어 해결(해결 ② 참고).
- **`python.sh -c "from pxr import Usd"`로 USD 열어 보기** — `ModuleNotFoundError: No module named 'pxr'`. `extscache/omni.usd.libs-*`를 `PYTHONPATH`로 직접 잡아 해결.

## 재발 방지
- OmniGraph 값을 코드로 넣고 **파일로 저장할 것**이라면 `og.Controller.attribute().set()`만 쓰지 말고, `stage.GetAttributeAtPath(path).Set(value)`로 **USD에도** 쓴다. 특히 `ConstructArray` · `ToString` 등 확장 속성(타입이 정해지지 않은 입력)이 그렇다.
- 저장 확인 출력은 **저장되는 곳(USD)에서** 읽는다. 더 확실하게는 저장한 파일을 `Sdf.Layer`로 다시 열어 확인한다.
- GUI 버전과 코드 버전이 다르게 동작하면, 둘 다 `ExportToString()`으로 풀어서 `diff`부터 한다.
- 그래프를 만드는 headless 스크립트도 Isaac Sim과 같은 ROS 환경(`isaac-sim-ros.sh`의 export 4줄)으로 실행한다.
- 덧붙임: 코드로 만든 노드에는 `ui:nodegraph:node:pos`가 없어 Graph Editor에서 노드가 한곳에 겹쳐 보인다(동작에는 영향 없음).

## 검색 키워드
`og.Controller.attribute`, `.set(`, `save_as_stage`, `Fabric`, `USD에 저장 안 됨`, `ConstructArray`, `ArrayNames`, `inputs:input1`, `attrValue`, `resolvedType`, `extended attribute`, `jointNames`, `IsaacArticulationController`, `joint_wheel_left`, `DifferentialController`, `ROS2SubscribeTwist`, `build_carter_ros_graphs.py`, `nova_carter_ROS_py.usd`, `ROS2 Bridge startup failed`, `libament_index_cpp.so`, `No module named 'pxr'`, `ExportToString`
