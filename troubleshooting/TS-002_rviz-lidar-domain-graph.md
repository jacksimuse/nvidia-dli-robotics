---
type: troubleshooting
id: TS-002
title: RViz에 Nova Carter 라이다 점 구름 안 나옴 — 도메인 불일치 · 라이다 그래프 연결 누락
date: 2026-12-04
project: general
tags: [ros2, isaac-sim, rviz, lidar, omnigraph]
status: solved
related: [TS-001]
---

# TS-002 · RViz에 Nova Carter 라이다 점 구름 안 나옴 — 도메인 불일치 · 라이다 그래프 연결 누락

Day 09 실습에서 `nova_carter_sensors.rviz`(Grid + PointCloud2 `/point_cloud`, Fixed Frame `front_3d_lidar`)를 띄웠는데 화면이 비어 있었다. 원인이 세 겹으로 겹쳐 있어서 하나씩 풀었다.

## 증상

**① `rviz2` 명령이 없음**
```text
choi@choipc:~/nvidia_dli/work/day09/labs$ rviz2 -d nova_carter_sensors.rviz
Command 'rviz2' not found, but can be installed with:
sudo snap install rviz2
choi@choipc:~/nvidia_dli/work/day09/labs$ sudo snap install rviz2
error: This revision of snap "rviz2" was published using classic confinement and thus may perform
       arbitrary system changes outside of the security sandbox that snaps are usually confined to,
       which may put your system at risk.

       If you understand and want to proceed repeat the command including --classic.
```

**② RViz는 떴는데 아무것도 안 나옴** — 터미널(도메인 4)에서 본 `/point_cloud`
```text
$ ros2 topic info -v /point_cloud
Publisher count: 0
Subscription count: 1
Node name: rviz
  Reliability: BEST_EFFORT
```

**③ 도메인을 27로 맞춘 뒤에도 그대로** — `/odom`은 나오는데 `/point_cloud`만 발행자 0
```text
$ ROS_DOMAIN_ID=27 ros2 topic hz /odom
average rate: 59.973
$ ROS_DOMAIN_ID=27 ros2 topic info /point_cloud
Publisher count: 0
Subscription count: 1
```

## 환경
| 항목 | 값 |
|---|---|
| OS · 위치 | Ubuntu 24.04.5 호스트 (Linux) |
| 관련 소프트웨어 · 버전 | Isaac Sim 5.1 (Full), ROS 2 Jazzy (`/opt/ros/jazzy`, apt), `RMW_IMPLEMENTATION=rmw_fastrtps_cpp` |
| 과정 | NVIDIA DLI 로보틱스 Day 09 (수업 도메인 27, [TS-001](TS-001_container-fastdds-shm.md) 과 같음) |
| 씬 | `sim_interfaces_assets/Starting_Point/rova_carter_ROS2.usd` (Odometry · JointStates · differential_controller 그래프만 있음) |
| 라이다 | `/nova_carter/chassis_link/sensors/XT_32/PandarXT_32_10hz` (OmniLidar, RTX) |

## 원인
1. **ROS 환경을 안 불러옴** — ROS 2 Jazzy 가 apt 로 설치돼 `/opt/ros/jazzy/bin/rviz2` 가 있는데, `~/.bashrc` 에 `source /opt/ros/jazzy/setup.bash` 가 없어서 명령을 못 찾았다. snap 안내는 함정 — 별도 샌드박스판이라 시스템 ROS 와 섞인다.
2. **도메인 불일치** ✅ 확인 — 프로세스 환경을 직접 읽어 확인.
   | 프로세스 | `ROS_DOMAIN_ID` | 어디서 왔나 |
   |---|---|---|
   | Isaac Sim (`kit`) | 27 | 실행한 터미널에서 직접 `export` (bashrc · 스크립트 · 저장된 history 어디에도 없음) |
   | rviz2 · teleop | 4 | `~/.bashrc` 118행 |
   - 씬 USD 의 `ROS2Context` 노드는 `domain_id` · `useDomainIDEnvVar` 를 따로 저장하지 않음 → 기본값 `useDomainIDEnvVar=True`, 즉 **실행할 때의 환경변수**를 따른다.
   - 바탕화면 아이콘(`IsaacSim.desktop`)으로 켜면 bashrc 를 안 읽어 도메인 0 이 되는 함정도 있었다.
3. **라이다 그래프 없음 → 수동 추가 시 연결 누락** — `rova_carter_ROS2.usd` 에는 `ROS_LidarRTX` 그래프가 없다(`nova_carter_ROS.usd` 에는 있음). GUI 로 추가한 그래프를 브리지로 덤프해 보니:
   | 노드 · 입력 | 잘못된 값 | 올바른 값 |
   |---|---|---|
   | `isaac_create_render_product.inputs:cameraPrim` | `[]` (비어 있음) | `/nova_carter/chassis_link/sensors/XT_32/PandarXT_32_10hz` |
   | `ros2_rtx_lidar_helper.inputs:renderProductPath` | 연결 없음 | ← `isaac_create_render_product.outputs:renderProductPath` |
   | `ros2_rtx_lidar_helper.inputs:frameId` | `fornt_3d_lidar` (오타) | `front_3d_lidar` |
   | `ros2_rtx_lidar_helper.inputs:context` | 연결 없음 (Context 노드 없음) | ← `ROS2Context.outputs:context` (다른 그래프와 같은 구성) |
   - 핵심: `XT_32` 는 모양 · 위치용 **Xform** 이고, 실제 센서는 그 아래 **`PandarXT_32_10hz`(OmniLidar)**. Render Product 는 이 prim 을 가리켜야 한다.

## 해결

**① ROS 환경 불러오기**
```bash
source /opt/ros/jazzy/setup.bash
rviz2 -d nova_carter_sensors.rviz
```

**② 도메인을 27(수업 도메인)로 고정**
```bash
cp ~/.bashrc ~/.bashrc.bak-20261204
sed -i 's/^export ROS_DOMAIN_ID=4$/export ROS_DOMAIN_ID=27   # Isaac Sim · RViz · teleop 공통 (isaac-sim-ros.sh도 27)/' ~/.bashrc
```
Isaac Sim 실행 래퍼 `~/nvidia_dli/scripts/isaac-sim-ros.sh`:
```bash
#!/bin/bash
# Isaac Sim을 ROS 2 도메인 27로 고정해서 실행한다.
export ROS_DOMAIN_ID=27
export ROS_DISTRO=jazzy
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export LD_LIBRARY_PATH="${LD_LIBRARY_PATH:+$LD_LIBRARY_PATH:}$HOME/nvidia_dli/isaacsim/exts/isaacsim.ros2.bridge/jazzy/lib"
echo "[Isaac Sim] ROS_DOMAIN_ID=$ROS_DOMAIN_ID"
exec "$HOME/nvidia_dli/isaacsim/isaac-sim.sh" "$@"
```
바탕화면 아이콘도 래퍼로:
```bash
sed -i 's#^Exec=.*#Exec=/home/choi/nvidia_dli/scripts/isaac-sim-ros.sh#' ~/.local/share/applications/IsaacSim.desktop
```

**③ 라이다 그래프 고치기** (Stop 상태에서, Script Editor 또는 claude_bridge 로 실행)
```python
import omni.graph.core as og
from pxr import Sdf
G = "/nova_carter/chassis_link/sensors/XT_32/ActionGraph"
LIDAR = "/nova_carter/chassis_link/sensors/XT_32/PandarXT_32_10hz"
og.Controller.edit(G, {
    og.Controller.Keys.CREATE_NODES: [("Context", "isaacsim.ros2.bridge.ROS2Context")],
    og.Controller.Keys.CONNECT: [
        (G + "/isaac_create_render_product.outputs:renderProductPath",
         G + "/ros2_rtx_lidar_helper.inputs:renderProductPath"),
        (G + "/Context.outputs:context", G + "/ros2_rtx_lidar_helper.inputs:context")],
    og.Controller.Keys.SET_VALUES: [
        (G + "/isaac_create_render_product.inputs:cameraPrim", [Sdf.Path(LIDAR)]),
        (G + "/ros2_rtx_lidar_helper.inputs:frameId", "front_3d_lidar")],
})
```
→ Play 후 `Ctrl+S` 로 `rova_carter_ROS2.usd` 에 저장.

## 도메인 ID 가 잘못 들어갔을 때 — 일반 해결 절차

이번처럼 "토픽 이름은 보이는데 데이터가 안 온다", "RViz · teleop 이 반응 없다" 면 도메인부터 의심한다.

**1단계 — 증상으로 의심하기**
- `ros2 topic list` 에 Isaac Sim 토픽(`/odom`, `/tf` …)이 **아예 없다** → 도메인이 다를 가능성 큼.
- 토픽은 있는데 `ros2 topic info` 의 `Publisher count: 0` → 내가 띄운 구독자만 보이는 것. 도메인 또는 발행 그래프 문제.

**2단계 — 각 프로세스가 실제로 쓰는 값 확인** (터미널의 `echo $ROS_DOMAIN_ID` 는 *지금 터미널* 값일 뿐, 이미 실행 중인 프로그램 값이 아니다)
```bash
# 실행 중인 프로그램이 시작될 때 받은 환경변수
for name in "isaacsim/kit/kit" rviz2 teleop_twist_keyboard; do
  for p in $(pgrep -f "$name"); do
    echo "$name($p): $(tr '\0' '\n' < /proc/$p/environ | grep ROS_DOMAIN_ID)"
  done
done
```
- 값이 안 찍히면 → 변수 없이 실행됨 = **도메인 0**.

**3단계 — 도메인별로 토픽 훑어서 Isaac Sim 이 어디 있는지 찾기**
```bash
source /opt/ros/jazzy/setup.bash
for d in 0 4 27; do echo "== domain $d"; ROS_DOMAIN_ID=$d timeout 5 ros2 topic list --no-daemon; done
```

**4단계 — 값이 어디서 들어왔는지 찾기**
```bash
grep -n "ROS_DOMAIN_ID" ~/.bashrc ~/.profile ~/.bash_aliases 2>/dev/null   # 셸 설정
grep -n "ROS_DOMAIN_ID" ~/.bash_history | tail                              # 직접 export 한 기록
grep -i exec ~/.local/share/applications/IsaacSim.desktop                    # 아이콘 실행 방식
```
- USD 쪽 확인 (Isaac Sim Script Editor) — `useDomainIDEnvVar=True` 면 환경변수가 이긴다:
  ```python
  import omni.usd
  for p in omni.usd.get_context().get_stage().Traverse():
      if "ROS2Context" in str(p.GetAttribute("node:type").Get()):
          print(p.GetPath(), p.GetAttribute("inputs:domain_id").Get(),
                p.GetAttribute("inputs:useDomainIDEnvVar").Get())
  ```

**5단계 — 맞추기** (상황에 맞는 것 하나)
| 상황 | 방법 | Isaac Sim 재시작 |
|---|---|---|
| 당장 확인만 | RViz · teleop 터미널에서 `export ROS_DOMAIN_ID=<Isaac 값>` 후 다시 실행 | 불필요 |
| Isaac Sim 쪽이 틀림 | Isaac Sim 종료 → `~/nvidia_dli/scripts/isaac-sim-ros.sh` 로 다시 실행 | 필요 (실행 중엔 못 바꿈) |
| 영구 고정 | `~/.bashrc` 의 `export ROS_DOMAIN_ID=` 수정 + 래퍼 · `.desktop` 도 같은 값 → 열린 터미널은 `source ~/.bashrc` | 값이 바뀌면 필요 |
| 씬에 박아 두기 (비추천) | `ROS2Context` 에 `useDomainIDEnvVar=False`, `domain_id=<값>` → 저장 | Stop → Play |

**6단계 — 확인**
```bash
ros2 topic info /point_cloud        # Publisher count: 1 이상
ros2 topic hz /odom                 # 실제로 메시지가 오는지
```
- `ros2 topic list` 는 데몬 캐시라 믿지 말고, `hz` · `echo --once` 로 실제 수신을 본다 ([TS-001](TS-001_container-fastdds-shm.md) 교훈과 같음).
- 도메인을 바꾼 뒤에도 옛 결과가 보이면 `ros2 daemon stop` 후 다시.

## 확인 방법
```text
$ ROS_DOMAIN_ID=27 ros2 topic info /point_cloud
Publisher count: 1
Subscription count: 1
$ ros2 topic hz /point_cloud
average rate: 59.996
$ ros2 topic echo /point_cloud --once --field header.frame_id
front_3d_lidar
$ ros2 topic echo /point_cloud --once --field width
2495
```
- 새 bash 셸에서 `echo $ROS_DOMAIN_ID` → `27` ✅
- RViz PointCloud2 디스플레이에 점 구름 표시 ✅, 씬 저장 ✅
- `fullScan=False` 라 메시지 하나가 한 바퀴의 일부(약 60 Hz). 한 바퀴 전체가 필요하면 `fullScan=True` (약 10 Hz).

## 시도했지만 안 된 것
- `sudo snap install rviz2` — classic confinement 경고로 중단. `--classic` 으로 설치하면 시스템 ROS 와 별개의 RViz 가 생겨 안 쓰는 게 맞다.
- 도메인만 27 로 맞추고 Play — `/odom` 은 나왔지만 `/point_cloud` 발행자는 여전히 0 (그래프 문제였음).
- 그래프 수정 후 Play 를 다시 안 누름 — 라이다 Render Product · 발행자는 Play 시점에 만들어져서 Stop → Play 가 필요.
- `og.Controller.edit` 에서 노드 이름만으로 `CONNECT` — `OmniGraphError: At least one end of the connection must be an attribute` → 그래프 전체 경로(`G + "/노드.outputs:..."`)로 써야 함.
- `cameraPrim` 에 `XT_32`(Xform) 지정 — 센서 prim 이 아니라서 안 됨. 하위의 OmniLidar prim 을 찾아 지정.

## 재발 방지
- Isaac Sim 은 `~/nvidia_dli/scripts/isaac-sim-ros.sh` 로만 실행 (터미널 · 아이콘 모두 도메인 27).
- 연습용으로 다른 도메인을 쓸 때(`practice/ex1_regions` 의 88 등)는 그 터미널에서만 `export` 하고, 끝나면 터미널을 닫는다.
- 라이다 그래프를 GUI 로 만들 때 체크: `cameraPrim` = OmniLidar prim, `renderProductPath` 연결, `frameId` 철자, 그래프 수정 후 **Stop → Play**, 그리고 저장.

## 검색 키워드
`Command 'rviz2' not found`, `sudo snap install rviz2`, `classic confinement`, `ROS_DOMAIN_ID`, `도메인 불일치`, `Publisher count: 0`, `/point_cloud`, `ROS2RtxLidarHelper`, `IsaacCreateRenderProduct`, `cameraPrim`, `renderProductPath`, `fornt_3d_lidar`, `PandarXT_32_10hz`, `At least one end of the connection must be an attribute`, `useDomainIDEnvVar`, `/proc/<pid>/environ`
