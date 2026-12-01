# DLI 1 · Robotics Foundations (1~4일차)

[← 전체 로드맵](../README.md)

> 자율로봇이 무엇으로 이루어지는지 알고, 로봇을 Isaac Sim 에 **직접 만들고 · 가져오고 · 장면으로 조립**한다.

```mermaid
flowchart LR
    D1["Day 01<br/>자율로봇 전체 그림<br/>(Python 으로 계산)"] --> D2["Day 02<br/>첫 로봇 조립<br/>(도형 · 관절 · 물리)"]
    D2 --> D3["Day 03<br/>로봇 에셋 가져오기<br/>(URDF → USD)"]
    D3 --> D4["Day 04 🎯<br/>통합 미션<br/>(로봇 + 물체 + 장면)"]
```

| 일차 | 공식 과정 | 핵심 | 내 확장 실습 |
|:---:|---|---|---|
| [01](day01-autonomous-robots/) | A Beginner's Guide to Autonomous Robots (S-OV-35) · Intro to Isaac ROS (S-OV-34) | 센싱 → 인지 → 위치추정 → 계획 → 제어, 차동구동 · PID · A*, Isaac ROS · NITROS | — |
| [02](day02-first-robot/) | Simulating Your First Robot in Isaac Sim | 기본 도형 조립 · OmniGraph 키보드 조종 · 라이다/카메라 → ROS 2 → RViz2 | 주행 튜닝 · 달 탐사 로버 게임 |
| [03](day03-robot-assets/) | Ingesting Robot Assets | URDF → USD, ROS 2 그래프 · TF · RViz | S자 코스 자율주행 · 랩 타이머 |
| [04](day04-integration-mission/) | 통합 미션 | 로봇팔 + 그리퍼 조립 · 창고 장면 · IK | UR10e 머그컵 픽앤플레이스 |

## 🎯 통합 미션 (4일차)

로봇 + 물체 + 카메라 장면 조립 → **UR10e + Robotiq 2F-140 으로 머그컵 3개를 KLT 상자에 옮기기** (headless 2회 연속 3/3 ✅). 자세한 과정은 [Day 04](day04-integration-mission/).

## 이 모듈에서 꼭 가져갈 것

- 차동구동 `r` · `L` 이 Python 계산 → Differential Controller 노드 → ROS 2 `/cmd_vel` 로 계속 이어진다.
- USD 함정: 부모 scale 이 자식 좌표에 곱해짐 · 질량 미지정 시 밀도 1000 kg/m³ · Default Prim · 강체 안 강체.
- 그래프 값은 USD 속성에 써야 저장된다 (`og.Controller.set` 은 실행 중에만).
