# Day 09 · ROS 2 센서 · 조종 — Nova Carter 라이다 · RViz · 텔레옵

[← Day 08](../../02-sil-hil/day08-kit-app-streaming/README.md) · [DLI 3 모듈](../README.md) · [Day 10 →](../day10-nav2-sil-testing/README.md) · [전체 로드맵](../../README.md)

> 🔄 수업 노트는 아직 정리 전입니다. 지금은 실습 중 겪은 문제와 자습만 있습니다.

## 실습에서 한 것 (요약)

- Nova Carter 의 RTX 라이다(`PandarXT_32_10hz`)를 Action Graph 로 ROS 2 `/point_cloud` 에 발행하고 RViz 로 확인
- `/cmd_vel` → `Differential Controller` 그래프를 키보드 텔레옵으로 조종

## 막힌 것

- RViz 에 점 구름이 안 나옴 — 도메인 불일치(Isaac Sim 27 · 터미널 4) + 라이다 그래프 연결 누락 → [TS-002](../../troubleshooting/TS-002_rviz-lidar-domain-graph.md)
- 코드(`og.Controller`)로 만든 `/cmd_vel` 그래프의 바퀴 이름이 USD 에 저장 안 됨 — `og.Controller.attribute().set()` 은 Fabric 에만 씀 → [TS-003](../../troubleshooting/TS-003_omnigraph-set-not-saved-to-usd.md)

## 자습

- [🏋️ 9-1 데드맨 키보드 텔레옵 · 9-2 받는 쪽 워치독 · 9-3 TwistStamped](practice/)
