---
type: troubleshooting
id: TS-005
title: Isaac Sim 화면이 뚝뚝 끊김 — 라이다 RenderProduct 51개 누적
date: 2026-12-07
project: general
tags: [isaac-sim, lidar, usd, performance]
status: solved
related: [TS-004, TS-006]
---

# TS-005 · Isaac Sim 화면이 뚝뚝 끊김 — 라이다 RenderProduct 51개 누적

Day 10 챌린지에서 시험을 돌리는 동안 Isaac Sim 뷰포트가 뚝뚝 끊겼다. 컴퓨터 전체는 여유가 있었다: 메모리 41 GB 여유, 스왑 0, GPU 사용률 31 %, 열 제한 없음. 그런데 `kit` 프로세스가 CPU 약 800 % 를 썼고, 렌더 스레드는 100 %, 메인 스레드는 90 % 였다.

## 증상
```text
fps 47.0  worst frame 36 ms      ← 대기 중 측정, 시험 중에는 더 떨어짐
```
장면의 렌더 대상(RenderProduct)을 세어 보니, 라이다는 2 개(carter1 · carter2)뿐인데 렌더 대상은 **51 개**였다.
```text
RP /Render/OmniverseKit/HydraTextures/omni_kit_widget_viewport_ViewportTexture_0 cam ['/OmniverseKit_Persp'] res (1280, 720)
RP /Render/OmniverseKit/HydraTextures/Replicator    cam ['/World/nova_carter_ROS_2/chassis_link/sensors/XT_32/PandarXT_32_10hz'] ...
RP /Render/OmniverseKit/HydraTextures/Replicator_01 cam ['/World/nova_carter_ROS_1/chassis_link/sensors/XT_32/PandarXT_32_10hz'] ...
...
RP /Render/OmniverseKit/HydraTextures/Replicator_50 cam ['/World/rova_carter_ROS2_namespace_01/chassis_link/sensors/XT_32/PandarXT_32_10hz'] ...
```
- 지금 로봇(`rova_carter…`)용이 8 개, **이미 없는 로봇**(`nova_carter_ROS_1/2`)용이 43 개
- 저장된 장면 파일(`warehouse_test_scene_sil.usd`)에도 **53 개**가 들어 있었다 → Isaac Sim 을 다시 켜도 그대로 불러옴

**실행 중에 지우자 더 나빠짐**
```text
ValueError: Invalid object in Py_Graph in getWrappedGraphFromNode
  (omni/syntheticdata/scripts/SyntheticData.py, line 1502, in _post_process_graph_tick)
PLAYING now: 58.2 fps, worst 2011 ms          ← 5 초 동안 위 오류 291 번
/carter1/scan · /carter2/scan                  ← 아무것도 안 나옴
```

## 환경
| 항목 | 값 |
|---|---|
| OS | Ubuntu 24.04.5 LTS · RTX 5070 Ti Laptop GPU (12 GB) |
| 관련 소프트웨어 · 버전 | Isaac Sim 5.1.0-rc.19 · `isaacsim.ros2.bridge.ROS2RtxLidarHelper` · `omni.syntheticdata-0.6.13` |

## 원인
- `ROS2RtxLidarHelper` 는 **Play 할 때마다 라이다용 RenderProduct 를 새로 만들고, 이전 것은 지우지 않는다.** 이날 Stop/Play 를 여러 번 했고(TS-004 복구 포함), 로봇 이름을 바꿔 가며 장면을 여러 번 열고 저장해서 계속 쌓였다. 저장하면 파일에도 들어간다.
- 실행 중에 지우면 `omni.syntheticdata` 가 지운 RenderProduct 의 후처리 그래프를 계속 붙들고 있다. 그래서 매 프레임 오류가 나고, 새로 만든 라이다도 데이터를 내보내지 못한다.

## 해결
1. **Stop** → `/Render/OmniverseKit/HydraTextures/Replicator*` 를 모두 지움 (뷰포트용 `ViewportTexture_*` 는 남김) → **저장**
2. **Isaac Sim 을 완전히 껐다 켜고** 장면을 다시 연다 (메모리에 남은 찌꺼기 정리) → Play → Nav2 다시 세우기 (TS-004 의 명령)

```python
# 1번 (Stop 상태에서)
paths = [p.GetPath() for p in stage.GetPrimAtPath("/Render/OmniverseKit/HydraTextures").GetChildren()
         if p.GetName().startswith("Replicator")]
with Sdf.ChangeBlock():
    for path in paths:
        for layer in stage.GetLayerStack():
            spec = layer.GetPrimAtPath(path)
            if spec:
                del spec.nameParent.nameChildren[spec.name]
await omni.usd.get_context().save_stage_async()
```

## 확인 방법
| 항목 | 정리 전 | 재시작 후 |
|---|---|---|
| RenderProduct (라이다) | 51 | **2** (로봇당 1) ✅ |
| 평균 fps | 48.5 | **59.4** ✅ |
| 가장 느린 프레임 | 36 ms | **34 ms** ✅ |
| `/carterN/scan` | 정상 | 9.1 · 9.2 Hz ✅ |
| 같은 시험(③, 큐브 2개) carter1 주행 시간 | 25.8 · 14.8 · 41.5 s | 22.2 · 12.7 · 35.6 s ✅ |

## 시도했지만 안 된 것
- **실행 중에 지우고 Play** — 위 `ValueError` 가 매 프레임 나고, 2 초씩 멈추고, 라이다가 멈췄다. 재시작해야 했다.

## 재발 방지
- 화면이 끊기면 먼저 RenderProduct 개수를 센다. 정상은 라이다 수 + 뷰포트 수다.
- 지울 때는 **Stop → 지우기 → 저장 → 재시작** 순서로 한다. 실행 중에는 지우지 않는다.
- 장면을 저장하기 전에 쌓인 `Replicator*` 가 없는지 확인한다.

## 검색 키워드
`Invalid object in Py_Graph in getWrappedGraphFromNode`, `_post_process_graph_tick`, `HydraTextures/Replicator`, `RenderProduct`, `ROS2RtxLidarHelper`, `Isaac Sim 느림`, `fps`
