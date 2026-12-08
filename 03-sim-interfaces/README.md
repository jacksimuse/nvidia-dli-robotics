# DLI 3 · ROS 2 센서 · Nav2 · Simulation Interfaces (9일차~)

[← 전체 로드맵](../README.md)

> 시뮬레이터 안의 다중 로봇과 센서를 ROS 2 로 연결하고, Simulation Interfaces 표준 서비스로 사람 없이 반복 가능한 SIL 자동 시험을 돌린다.

```mermaid
flowchart LR
    D9["Day 09<br/>RTX 라이다 · RViz<br/>/cmd_vel 텔레옵"] --> D10["Day 10<br/>Occupancy Map · Nav2 × 2<br/>Simulation Interfaces · SIL 시험"]
    D10 --> D11["Day 11<br/>Isaac for Manipulation<br/>Grasp Editor · RT-DETR · cuMotion"]
```

| 일차 | 핵심 | 내 확장 실습 · 자습 | 상태 |
|:---:|---|---|:---:|
| [09](day09-ros2-sensors-teleop/) | Nova Carter RTX 라이다(`/point_cloud`) · RViz · `/cmd_vel` 텔레옵 | 데드맨 키보드 텔레옵 · `TwistStamped` 오래된 명령 필터 (단위 테스트 포함) | 🔄 |
| [10](day10-nav2-sil-testing/) | 창고 Occupancy Map · 로봇 두 대 Nav2 · Simulation Interfaces · 자동 SIL 시험 | 14-5 챌린지 7/7 단계 · 42번 시험 전부 PASS (`sil_step_test.py` · `sil_limo_push_test.py`) | ✅ |
| [11](day11-isaac-manipulation/) | Isaac for Manipulation · Grasp Editor(M1) · RT-DETR(CPU vs GPU) · cuMotion Pick and Place(M2) | RT-DETR `11.73 Hz` · CPU `102.8 ms` vs GPU `9.07 ms`(11배) · cuMotion Pick & Place (`Mac & Cheese 0.415 m` · `수프 캔 0.722 m`) | ✅ |

## 이 모듈에서 꼭 가져갈 것

- **ROS 2 통신 위생**: `ROS_DOMAIN_ID` 통일, `og.Controller.attribute().set()` 은 Fabric 에만 쓰여 USD 에 저장되지 않음 → [TS-002](../troubleshooting/TS-002_rviz-lidar-domain-graph.md) · [TS-003](../troubleshooting/TS-003_omnigraph-set-not-saved-to-usd.md).
- **SIL 자동 시험 초기화**: `/reset_simulation` 은 시계를 0 으로 되돌려 Nav2 TF 버퍼를 흔든다 → 로봇 순간이동(`/set_entity_state`) + `initialpose` + 코스트맵 초기화 조합을 쓴다.
- **시뮬레이터 상태 변경 주의**: 라이다 시각 어긋남([TS-004](../troubleshooting/TS-004_lidar-clock-amcl-goal-rejected.md)), RenderProduct 누적([TS-005](../troubleshooting/TS-005_lidar-renderproduct-buildup.md)), 재생 중 관절 로봇 삭제([TS-006](../troubleshooting/TS-006_delete-articulation-invalidates-physx-view.md))는 겉으로 "Nav2 실패"처럼 보인다.
