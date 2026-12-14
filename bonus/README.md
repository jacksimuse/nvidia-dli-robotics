# 번외편 · Unitree G1 · Pinky Pro (rl_shortcut)

[← 전체 로드맵](../README.md)

> STEP 1 ~ 6 과 따로 있는 번외편이다. 지금의 Isaac Lab 설치는 그대로 두고 `rl_shortcut` 패키지 하나만 더해, 휴머노이드 모션 모방과 카메라 + YOLO 로 달리는 주행 로봇을 강화학습으로 다룬다. (2026-12-14 실행)

```mermaid
flowchart LR
    P["번외 01<br/>rl_shortcut 설치<br/>pip install -e · --no-deps"] --> G["bonus01 · G1<br/>모션 모방 걷기<br/>→ 이소룡 쿵푸"]
    P --> K["bonus02 · Pinky Pro<br/>YOLO 도로 분할<br/>→ 순환 도로 주행"]
```

| 노트 | 공식 과정 | 핵심 | 내 실행 결과 | 상태 |
|:---:|---|---|---|:---:|
| [bonus01](bonus01-g1-motion-imitation/) | 번외 01 · 02 · 03 | reference 동작 추적 보상 · RSI · 정책은 연습한 reference 만 따라감 | 걷기 2000회: 100회에 12 s 버팀 · 쿵푸 3000회: 300회에 11 s | ✅ |
| [bonus02](bonus02-pinky-road-rl/) | 번외 01 · 04 · 05 | 합성 데이터로 YOLO 도로 분할 · 8×16 도로 시야 · 학습은 지도로, 평가는 카메라로 | YOLO mask mAP50 0.981 (61 s) · in_lane 0.956 · 가중치 0 · flip 0 비교 | ✅ |

## 준비 — 지금 PC 에 rl_shortcut 더하기 (번외 01)

- 저장소를 받아 `pip install -e . --no-deps -c constraints.txt` 로 등록 → **다른 패키지는 건드리지 않는다.** `-e` 라 코드를 고치면 바로 반영된다.
- 터미널을 열 때마다 두 줄(Isaac Lab 경로 · `python` = `isaaclab.sh -p`)을 친다. 그 터미널에서만 통한다.
- Pinky 쪽은 Isaac Lab 의 파이썬에 `ultralytics` 를 같은 방식(`--no-deps`)으로 더한다. STEP 6 의 `~/yolo_venv` 와는 별개.

## 이 번외편에서 꼭 가져갈 것

- **보상으로 적기 어려운 동작은 reference 로 준다**: 사람 걷기 클립을 G1 에 맞춘 동작을 따라가면 점수 — 모터 명령은 강화학습이 찾는다 (모방학습과 달리 reference 에 행동이 없다).
- **정책은 연습한 것만 잘한다**: 관측의 reference 30개는 명령처럼 보이지만, 걷기 정책에 쿵푸 reference 를 주면 1초도 안 돼 넘어진다.
- **학습과 평가의 관측을 같은 모양으로**: Pinky 는 학습 때 지도에서 도로 시야를 계산하고(빠름), 평가 때 카메라 + YOLO 로 만든다. 400장 평균 차이 0.010 이라 정책에게는 같은 입력이다 — Day 14 의 센서 모형과 같은 생각.
