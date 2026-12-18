# DLI 5 · 6 · 디지털 트윈 · PL-2M mission (16일차~)

[← 전체 로드맵](../README.md)

> PL-2M 이 일할 로보월드 부스를 OpenUSD 파일 여러 개로 짜고(레이어 · reference · payload · Variant), 그 부스에서 카메라로 컵을 찾아 Nav2 · 도킹 · MoveIt 으로 집어 나르는 mission 까지 잇는다.

```mermaid
flowchart LR
    D16["Day 16<br/>OpenUSD 부스<br/>레이어 · 익스텐션 · 디지털트윈"] --> D17["Day 17<br/>PL-2M mission<br/>도킹 · YOLO · 그만두기"]
    D17 --> D18["Day 18<br/>MobilityGen<br/>기록 · 선별 · 학습"]
```

| 일차 | 핵심 | 내 확장 실습 · 자습 | 상태 |
|:---:|---|---|:---:|
| [16](day16-openusd-booth/) | Stage · 레이어 · reference/payload · Variant · LIVERPS · Kit 익스텐션 · 디지털트윈 | 부스 레이어 파일 넷 (`scene.usda` 156 B) · `rearrange.usda` 검토 안 · 5-5 ~ 5-8 남음 | 🔄 |
| [17](day17-pl2m-mission/) | 모드 기반 mission · Nav2 + ArUco 도킹 · 합성 데이터 YOLO · 상자+depth · 받아 쓰는 모델 | MoveIt 설정 빌드까지 · 6-3 ~ 6-8 실습 남음 | ⏳ |
| [18](day18-mobilitygen-motion-data/) | Occupancy Map · MobilityGen 기록 · 재생 렌더링 · 커버리지 선별 · 깊이를 정답으로 학습 | 데이터셋 v1 69개 · 커버리지 22.7 → 48.2 % · 거리 MAE 약 0.26 m · 기록 요약 스크립트 | ✅ |

## 이 모듈에서 꼭 가져갈 것

- **장면은 파일 하나가 아니다**: 큰 것(부스 · 로봇)은 그대로 두고 작은 글자 파일로 잇는다. 검토 안은 원본을 고치지 않고 `over` 만 적은 레이어를 위에 쌓는다 — 끄면 원래대로.
- **도구는 명령으로**: 익스텐션 버튼의 일은 `omni.kit.commands` 로 실행해 Ctrl+Z 가 되게, 만든 것은 `on_shutdown` 에서 빠짐없이 치운다.
- **데이터는 양보다 분포**: 순찰 49분은 커버리지 22.7 %, 무작위 경로 10분을 더하니 48.2 %. 고르는 기준(넘어짐 · 길이 · 커버리지)을 숫자로 두고, 검증은 기록 단위로 나눈다.
- **시뮬레이터의 숫자는 시뮬레이터의 것**: 1.9 mm 는 잡음 없는 depth 에서의 값. 믿을 수 없으면 집지 않고 그만두는 판단까지가 mission 이다.
