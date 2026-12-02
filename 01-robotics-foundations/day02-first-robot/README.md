# Day 02 · 첫 로봇 만들기 — 조립 · 키보드 조종 · ROS 2 센서

[← Day 01](../day01-autonomous-robots/README.md) · [전체 지도](../../README.md) · [Day 03 →](../day03-robot-assets/README.md)

> **공식 과정** Simulating Your First Robot in Isaac Sim (L1~L4)
> **오늘의 질문** Day 01 에 Python 으로 계산한 차동구동 로봇을, Isaac Sim 안에서 직접 만들어 움직이려면?

## 한눈에

<div class="grid cards" markdown>

-   **선회 5 → 60 °/s**

    달리면서 방향 바꾸기 — 튜닝 전후 ✅

-   **정지 0.5 초**

    키를 뗀 뒤 — 튜닝 전 1.5초 뒤에도 2.3 m/s ✅

-   **몸체 1000 → 40 kg**

    질량 미지정이면 밀도 1000 kg/m³ 로 계산됨

</div>

> [!WARNING]
> **오늘의 함정** — USD 관절 위치는 몸체 scale 이 적용된 로컬 좌표 — (0.25, 0.75, 0) 이 실제로는 0.5 m.


## 한 장 요약

```mermaid
flowchart LR
    A["🧱 조립<br/>섀시 + 바퀴 4개<br/>Revolute Joint"] --> B["⚛️ 물리<br/>Rigid Body · Collider<br/>Drive · 질량"]
    B --> C["🎮 OmniGraph<br/>키보드 → Differential<br/>Controller → 바퀴"]
    C --> D["📡 센서 → ROS 2<br/>라이다 /scan_lidar<br/>카메라 /rgb → RViz2"]
```

## 내가 만든 로봇 `SimpleRobot`

| 부품 | 값 | 메모 |
|---|---|---|
| 몸체 `Cube` | 2.0 × 1.0 × 0.5 m | 1 m 큐브에 scale (2, 1, 0.5) |
| 바퀴 × 4 | 반지름 0.375 m, 폭 0.25 m | 앞 (+0.5, ±0.75) · 뒤 (−0.5, ±0.75) |
| 센서 마운트 | `Front_Sensor` (FixedJoint) | 카메라 · 라이다 장착 |
| 조종 그래프 | `/Graphs/differential_controller` | WASD → Differential Controller → Articulation Controller |

> [!WARNING]
> **USD 좌표 함정** — 관절 위치 `localPos0 = (0.25, 0.75, 0)` 은 몸체 scale 이 적용된 **로컬 좌표**라 실제로는 0.5 m. URDF 로 옮길 때는 미터 값으로 환산해야 함 → [`simplerobot.urdf`](code/simplerobot.urdf)

## L4 · ROS 2 로 센서 데이터 보내기

```mermaid
flowchart LR
    T1["On Playback Tick"] --> R["Isaac Read<br/>Lidar Beams"] --> PL["ROS2 Publish<br/>Laser Scan<br/>topic: scan_lidar"]
    ST["Isaac Read<br/>Simulation Time"] -->|Time Stamp| PL
    T2["On Playback Tick"] --> RP["Isaac Create<br/>Render Product"] --> CH["ROS2 Camera Helper<br/>type: rgb · topic: rgb"]
```

| 확인 | 기대값 |
|---|---|
| `ros2 topic hz /scan_lidar` | 약 22~26 Hz, frame `sim_lidar`, 360° (0.4° 간격), 0.4 ~ 100 m |
| `/rgb` | 640 × 480 `rgb8` |
| RViz2 | **Fixed Frame = `sim_lidar` (직접 타이핑)** → LaserScan + Image 추가 |

**자주 막히는 곳**
- RViz 에 점이 안 보임 → Fixed Frame 이 Isaac Sim 의 Frame Id 와 같은지 (공식 퀴즈 문제)
- `ros2 topic list` 에 안 나옴 → Play 중인지, 두 터미널의 `ROS_DOMAIN_ID` 가 같은지
- 점이 로봇 바로 옆에 동그랗게 → 라이다가 바퀴를 보고 있음 → Lidar 를 위로
- 5.1 변경: `Window > Visual Scripting > Action Graph` → **`Window > Graph Editors > Action Graph`** (또는 Stage 에서 World 우클릭 > Create > Visual Scripting)

---

## 확장 실습 — 주행 튜닝 (✅ 측정으로 확인)

**문제**: 달리면서 방향을 바꾸거나 멈추는 게 잘 안 된다. → 원인을 측정해서 찾음.

| 원인 (중요한 순서) | 증상 | 조치 |
|---|---|---|
| ① 뒷바퀴만 구동 | 자유 회전하는 앞바퀴가 옆 미끄러짐을 버텨 선회를 막음 | 앞바퀴에도 Drive → **4륜 skid-steer** |
| ② 회전 배율 과다 `ScaleAngular=6.0` | 바퀴가 크게 헛돎 | **2.0** 으로 |
| ③ 가감속 제한 없음 (0) | 명령이 급변 → 미끄러짐 | 가속 · 감속 · 회전 가속 제한 |
| ④ 마찰 재질 없음 (기본 μ 0.5) | 감속이 1.9 m/s² 에서 막힘 | 고무 재질 static 1.0 / dynamic 0.9, combine = max |
| ⑤ 질량 미지정 (밀도 1000 kg/m³) | 몸체 **1000 kg**, 바퀴 각 **110 kg** | 몸체 40 kg · 바퀴 3 kg |

| 항목 | 튜닝 전 | 튜닝 후 |
|---|---|---|
| 달리면서 선회 (W+D) | **약 5°/s**, 속도는 4.6 m/s 까지 폭주 | **약 60°/s**, 속도 1.3~1.4 m/s 유지 |
| 키를 뗀 뒤 정지 | 1.5초 뒤에도 2.3 m/s 로 미끄러짐 | **약 0.5초 만에 정지** |

**배운 것**
- 🔑 Differential Controller 에 가속 제한을 넣으면 **`dt` 입력이 꼭 필요** — 비어 있으면(0) 매 스텝 계산을 건너뜀 → `OnPlaybackTick.deltaSeconds` 를 `dt` 에 연결.
- 🔑 `og.Controller.set()` 으로 바꾼 값은 **실행 중인 그래프에만** 있고 저장 시 사라짐 → USD 속성에 직접 써야 유지 ([`apply_graph_values.py`](code/apply_graph_values.py)).
- 4륜 차동은 바퀴가 옆으로 미끄러져야 돌기 때문에 명령(2 rad/s)보다 덜 돈다.
- 질량을 줄이니 명령 속도를 그대로 냄 (1.5 · 3 · 5 m/s 모두 도달) — 모터 힘 제한이 없어서이지 물리 한계가 아님.

## 확장 실습 — 달 탐사 로버 게임

| 기능 | 내용 | 코드 |
|---|---|---|
| 외형 | 탐사 로버 스타일 (헤드라이트 · 라이다 · 안테나 · 트레드 바퀴), **시각 전용** — 물리 영향 없음 | [`style_robot.py`](code/style_robot.py) |
| 로봇 카메라 | 전방 카메라 + 카메라 시점 뷰포트 창 | [`add_camera.py`](code/add_camera.py) |
| 달 장면 | 크레이터 지형(충돌 O) · 바위 · 별/지구 하늘 · 태양광 | [`moon_scene.py`](code/moon_scene.py) |
| 게임 | 달 중력 1.62 m/s² · 움직이는 외계인(점프 슬라임 · 추적 그레이) · 타임어택 · 충돌 1회당 +5초 | [`moon_game.py`](code/moon_game.py) |
| 자동 테스트 | 키보드 입력을 주입해 주행 응답 측정 | [`drive_test.py`](code/drive_test.py) · [`speed_sweep.py`](code/speed_sweep.py) · [`game_test.py`](code/game_test.py) |

최종 주행 값 (`moon_rover.usd` 에 저장): `ScaleLinear 1.5` · `ScaleAngular 2.0` · 가속/감속 1.4 m/s² · 회전 가속 3.0 rad/s²

> 💡 Claude Code 로 실행 중인 Isaac Sim 을 직접 제어: Script Editor 에서 작은 TCP 서버(127.0.0.1)를 띄우고 터미널에서 Python 코드를 보내 실행. 위 스크립트들은 이 방식으로 만들고 시험했다.
