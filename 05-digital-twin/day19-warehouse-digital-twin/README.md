# Day 19 · Kit 앱으로 창고 디지털트윈 — 놓고, 재고, 떨어뜨려 본다

[← Day 18](../day18-mobilitygen-motion-data/README.md) · [DLI 5 · 6 모듈](../README.md) · [Day 20 →](../day20-warehouse-review-extension/README.md) · [전체 로드맵](../../README.md)

> 공식 과정: Day 21 · 21-1 디지털트윈 준비 (종류 · 데이터 · 계획) · 21-2 USD Explorer 앱 만들기 · 21-3 장면 ① 레이어와 페이로드 · 21-4 장면 ② 에셋 · Variant · 21-5 장면 ③ 복제 두 가지 · 21-6 검토 도구 (측정 · 마크업 · 웨이포인트 · 단면) · 21-7 물리 ① 앱에 물리 넣기 · 21-8 물리 ② 컨베이어 · 21-9 물리 ③ 충돌 모양 · 중력 · 마찰 · 21-10 미션 통로 검토 · 21-11 정리
> **오늘의 질문** — 창고에 팔레트 더미를 더 놓자는 의견이 나왔다. 실제로 쌓아 보기 전에 "지게차가 지나갈 수 있나", "쌓은 상자가 떨어지지 않나"를 컴퓨터에서 먼저 답할 수 있을까? 그리고 그 답을 앱이 없는 사람에게 어떻게 넘길까?

## 한눈에

<div class="grid cards" markdown>

-   **통로 2.96 m 통과 · 0.70 m 불가 ✅**

    지게차 기준 1.8 m (폭 1.2 m + 양옆 0.3 m) · 후보 자리 둘을 선반까지 재서 하나는 탈락 · 마크업으로 의견을 남김

-   **앱 첫 실행 8.7 s → PhysX 넣고 25.7 s ✅**

    `.kit` 파일 네 줄로 Variant 창 · 물리 엔진 · Fabric 끄기 · Play 버튼 추가 · 다시 켤 때는 약 4 s

-   **마찰 0.9 vs 0.05 — 15° 경사의 한계 0.268**

    마찰 값만 `physics.usda` 레이어로 바꿔 끼움 · $\mu < \tan 15^\circ$ 이면 미끄러진다 (계산값 · 가정)

</div>

![통로 폭 측정](assets/aisle_measurements.svg)

> [!WARNING]
> **오늘의 함정** — Measure 가 보여 주는 값은 **고른 두 꼭짓점 사이의 직선 거리**다. 통로 폭은 통로에 **수직인 성분**이다. 검토 장면의 1.21 m 는 x 방향 1.15 m 에 y 0.375 m · 높이 0.1 m 가 섞인 값이고, 후보 A 의 2.96 m 도 x 성분만 보면 2.49 m, 후보 B 는 0.70 m 그대로다. 이번에는 결론이 안 바뀌었지만, 기준에 가까운 자리라면 **어느 꼭짓점을 골랐는지까지** 남겨야 같은 판단을 다시 할 수 있다.

## 한 장 요약

```mermaid
flowchart LR
    PLAN["21-1 계획<br/>무엇을 결정하나<br/>설계 · 계획 트윈"] --> APP["21-2 앱<br/>USD Explorer 템플릿<br/>xyz.dt_explorer"]
    APP --> SCENE["21-3 ~ 5 장면<br/>창고 = subLayer<br/>에셋 = payload<br/>색 · 크기 = Variant"]
    SCENE --> REVIEW["21-6 검토<br/>Measure · Markup<br/>Waypoint · Section<br/>dt_review.usda"]
    SCENE --> PHYS["21-7 ~ 9 물리<br/>강체 · 충돌체<br/>컨베이어 · 중력 · 마찰<br/>physics.usda"]
    REVIEW --> MISSION["21-10 미션<br/>통로 ≥ 1.8 m ?<br/>쌓은 상자가 버티나 ?"]
    PHYS --> MISSION
```

## 핵심 개념과 원리

### 1. 디지털트윈은 "결정할 것"부터 정한다

- 실제 대상의 모양 · 물리 규칙 · 데이터를 가상에 옮기고, **현실과 데이터를 주고받는** 것이 디지털트윈이다. 연결 정도에 따라 모델 → 섀도 → 트윈.
- 트윈 하나로 모든 걸 하지 않는다. 오늘은 **설계 · 계획 트윈** — 배치안을 바꿀 때만 갱신하고, 대신 **치수가 정확해야** 한다. 운영 트윈(실시간 상태)은 개념만 봤다.
- 그래서 21-1 의 계획 워크시트는 "무엇을 결정하나"를 첫 칸에 쓰고, 나머지(필요한 정밀도 · 데이터 소스 · 도구)를 거기서 정한다. 이 표를 21-10 미션에서 그대로 실행했다.
- 데이터를 OpenUSD 로 모으는 원칙은 Day 16 과 같다: **원본은 고치지 않고 위에 쌓는다**.

### 2. 앱은 템플릿 + `.kit` 파일 한 장

- `./repo.sh template new` → **USD Explorer** 템플릿 → `xyz.dt_explorer` (표시 이름 XYZ DT Explorer). 보고 검토하는 앱이라 Review · Layout 두 모드가 처음부터 있다.
- 기능은 `.kit` 파일의 `[dependencies]` 와 설정으로 더하고 뺀다. 오늘 고친 네 곳 (✅ 파일에서 확인):

```toml
[dependencies]
"omni.physx.bundle" = {}                 # 21-7 물리 엔진 (USD Explorer 에는 PhysX 가 없음)
"omni.kit.variant.presenter" = {}        # 21-4 장면의 Variant 를 한 창에서

useFabricSceneDelegate = false           # 21-7 PhysX 와 위치를 다루는 방식이 달라 끔

[settings.exts."omni.kit.widget.toolbar".PlayButton]
enabled = true                           # 21-7 Play · Stop 버튼
```

- 고친 뒤에는 **다시 build** 해야 적용된다. 켜지는 데 걸린 시간 (Kit 로그의 `app ready`):

![앱이 켜지기까지](assets/app_ready_seconds.svg)

- PhysX 를 넣자 켜지는 시간이 약 6배가 됐다. 보기만 하는 사람에게는 물리 없는 앱을, 시험하는 사람에게는 물리 넣은 앱을 주는 이유다.

### 3. 장면 = 창고(subLayer) + 내 파일 + 에셋(payload) + 고른 상태(Variant)

- `dt_warehouse.usda` 는 공개 창고를 **subLayer** 로 깔고, 내가 바꾼 것만 적는다. 창고는 NVIDIA 서버의 파일이라 고칠 수도 없다.
- 사물함 · 팔레트 · 상자는 **payload** 로 연결된다 — 장면 파일에는 "어느 파일을 어디에"만, 모양(꼭짓점 `points`)은 에셋 파일에만 있다. 상자를 옮기면 장면 파일, 상자 모양을 바꾸면 에셋 파일을 고친다.
- 사물함 색(`paint = blue`) · 상자 크기(`size = large`)는 **Variant**. 에셋은 그대로이고 "무엇을 골랐는지"만 장면 파일에 남는다.
- 에셋 원점은 **바닥 가운데** → 쌓을 때 Z 는 아래 물건의 윗면 높이다: 팔레트 0.122 m + 큰 상자 0.404 m = 0.526 m.
- 복제는 앱(Ctrl+D)으로 해도, 파일에 `def` 블록을 붙여 넣어도 **같은 형식**으로 저장된다. 파일을 고치면 앱이 알림을 띄우고 **FETCH** 를 눌러야 다시 읽는다.

| 내 장면 파일 | 무엇이 들어 있나 (✅ [code/scene_review_summary.py](code/scene_review_summary.py) 로 뽑음) |
|---|---|
| `dt_review.usda` | 사물함(파랑) · 팔레트 · 상자 2단 · Measure 1개 · Markup 1개 · Waypoint 4개 |
| `dt_warehouse.usda` | subLayer 2개 (`physics.usda` · 창고) · 에셋 7개 (15° 기울인 팔레트 · 상자) · Measure 2개 · Markup 1개 · Waypoint 2개 |
| `physics.usda` | PhysicsScene (중력 9.81) · 재질 Cardboard (마찰 0.05) · 충돌 모양 convexHull 19개 |

### 4. 검토 도구 — 재고, 적고, 시점을 남기고, 자른다

- **Measure**: Snap To **Vertex** 로 꼭짓점을 골라야 누가 재도 같은 값이 나온다. 측정값도 장면 파일에 저장되므로, 물리 실험용 파일과 섞이지 않게 **검토용 파일(`dt_review.usda`)을 따로** 저장했다.
- **Markup**: 화면에 원 · 글을 남기고 PDF · CSV 로 내보낸다 → 앱이 없는 사람에게 넘기는 방법. 의견은 영어로 적었다 (`distance is too close`).
- **Waypoint**: 발표 때 보여 줄 시점을 저장. 검토 장면에 4개, 미션 장면에 2개.
- **Section**: 켜자마자 장면이 사라진다 — 자르는 평면이 1000 m 앞에 생겨서다. Script Editor 에서 평면을 팔레트 위 2.5 m 로 옮기고 Z 에 맞추면 지붕 없는 평면도가 된다.

![창고 평면 위의 배치와 측정](assets/19-6_plan_measurements.png)

- 위 그림은 Day 18 에 같은 창고로 만든 Occupancy Map 위에 오늘 장면 파일의 위치 · 측정 끝점을 그린 것이다. 측정 끝점이 지도의 선반 모서리와 맞는다 — **같은 창고의 두 데이터(USD · 2D 지도)가 같은 좌표계**라는 확인이기도 하다.

### 5. 물리 — 강체 · 충돌체 · 표면 속도

- 떨어져야 하는 상자는 **강체 + 충돌체**, 제자리에 있어야 할 팔레트 · 사물함은 **충돌체만**.
- Stop 을 누르면 Play 전으로 돌아간다 — 물리 결과는 장면 파일에 저장되지 않는다.
- 낙하 시간은 높이와 중력만으로 정해진다 (위 상자 1.8 m → 아래 상자 위 0.528 m, 낙하 1.272 m · 계산값 · 가정):

$$t = \sqrt{\frac{2h}{g}}:\quad \text{지구 } \sqrt{\frac{2 \times 1.272}{9.81}} = 0.51\ \text{s},\qquad \text{화성 } \sqrt{\frac{2 \times 1.272}{3.7}} = 0.83\ \text{s}\quad (\times 1.63 = \sqrt{9.81/3.7})$$

- **컨베이어**는 벨트를 돌리지 않는다. 벨트를 **Kinematic**(움직이지 않는 강체)으로 고정하고 **Surface Velocity** 로 닿은 물체에 속도만 준다 → 계산이 적다. 이 에셋은 **cm 단위**라 20 = 초속 20 cm, 부호가 방향이다 (-20 으로 넣으면 벽 쪽으로 감).
- **충돌 모양**은 실제 모양을 단순하게 바꾼 근사다. 수업 설명대로라면 납작한 벨트는 Convex Hull 을 Bounding Cube 로 바꿔도 상자가 똑같이 움직인다 — 단순한 쪽이 계산이 적다.

### 6. 마찰 — 기울기와 마찰 계수 하나로 정해진다

- 경사각 $\theta$ 위의 상자는 미끄러지려는 힘 $mg\sin\theta$ 와 버티는 힘 $\mu\, mg\cos\theta$ 를 견준다 → **$\mu < \tan\theta$ 이면 미끄러진다**.

$$\tan 15^\circ = 0.268\quad\Rightarrow\quad \mu = 0.9 \text{ 는 버팀},\quad \mu = 0.05 \text{ 는 미끄러짐}$$

![마찰 계수와 15° 의 한계](assets/friction_vs_slope.svg)

- 마찰 값은 장면 파일이 아니라 **`physics.usda` 레이어**에 적었다. 레이어를 다시 만들고 FETCH 만 하면 같은 장면에서 조건 하나만 바뀐다. 하나만 바꿔야 결과가 왜 달라졌는지 안다.
- 포장이 미끄러운 상자는 조금만 기울어도 떨어진다 → 실제 창고에서는 낮게 쌓거나 묶는다. **직접 쌓아 보지 않고** 이 위험을 먼저 확인한 것이 오늘의 요점이다.

## 수업 흐름 · 실습 체크리스트

| 단원 | 목표 | 내 결과 (✅ 직접 실행) | 상태 |
|---|---|---|:---:|
| **21-1 계획** | 트윈 종류 · 데이터 소스 · 워크시트 | 설계 · 계획 트윈으로 정함 | ✅ |
| **21-2 앱** | USD Explorer 템플릿 · build · launch | `xyz.dt_explorer` · 첫 실행 app ready 8.7 s | ✅ |
| **21-3 레이어 · 페이로드** | 창고 subLayer · 에셋 셋 만들기 | 상자 · 팔레트 · 컨베이어(예비) 에셋 · 모양은 에셋 파일에만 | ✅ |
| **21-4 에셋 · Variant** | 사물함 · 팔레트 · 상자 배치 · Variant Presenter | 사물함 (-1, -5) 파랑 · 팔레트 (1, -5.5) · 상자 Z 0.122 | ✅ |
| **21-5 복제** | 앱 Ctrl+D · 파일에서 `def` 복사 · FETCH | 상자 2단 Z 0.526 · 파일로 crate_02 추가 → FETCH | ✅ |
| **21-6 검토 도구** | Measure · Markup · Waypoint · Section | 1.21 m · Markup 1 · Waypoint 4 · `dt_review.usda` | ✅ |
| **21-7 물리 ①** | `.kit` 세 곳 · 강체 · 충돌체 · 낙하 | PhysX 넣은 앱 app ready 25.7 s | ✅ |
| **21-8 물리 ② 컨베이어** | Kinematic · Surface Velocity · 방향 고치기 | NVIDIA 컨베이어 에셋 불러옴 (14:40) · 상자 셋 | ✅ |
| **21-9 물리 ③** | 충돌 모양 · 중력 3.7 · 마찰 0.9 / 0.05 | `physics.usda` 마지막 값 마찰 0.05 · 중력 9.81 로 되돌림 | ✅ |
| **21-10 미션** | 통로 ≥ 1.8 m · 쌓은 상자가 버티나 | 후보 A 2.96 m 통과 · 후보 B 0.70 m 불가 + Markup · Waypoint 2 | 🔄 |

> 미션은 측정 두 곳과 마크업 하나가 장면 파일에 남았다. 세 번째 자리와 PDF · CSV 내보내기 파일, 화면 사진은 남지 않았다 (아래 막힌 것 1). 최종 `dt_warehouse.usda` 에는 컨베이어가 없다 — 실습 뒤 지운 것으로 보인다 ⚠️.

## 막힌 것 · 기억할 것

1. **화면 사진이 저장되지 않았다.** Kit 로그 `Saving image failed. [1912x944] File: /home/choi/Documents/Kit/shared/screenshots/Screenshot 2026-12-18 15.52.55.png`. 폴더 권한이 `d---------` (000) 이었다. → `chmod 755 ~/Documents/Kit/shared/screenshots` 로 고치고 다시 찍는다. 저장이 됐는지 **파일이 생겼는지까지** 확인해야 한다.
2. **Waypoint 를 만들 즈음 오류가 쏟아졌다.** 15:52:29 ~ 15:52:58 사이 같은 오류가 1648번: `TypeError: unsupported operand type(s) for +: 'NoneType' and 'int'` (`omni.kit.playlist.core` 의 `_play_next`). 시점 저장 자체는 됐다 (15:53:02 · 15:53:05). 시점 재생 목록에서 다음 순서를 못 찾은 것으로 보이지만 원인은 확인하지 못했다 ⚠️.
3. **파일 이름 오타로 장면이 안 열렸다.** `Invalid stage URL: /home/choi/nvidia_dli/work/day21/labs/dt_warehose.usda` — 경로 칸에는 `~` 도 못 쓰므로 `/home/...` 부터 정확히 넣는다.
4. **저장 순서.** 외부에서 `physics.usda` 를 다시 만들면 앱에서 **FETCH 를 먼저** 누른다. Ctrl+S 를 먼저 누르면 앱의 옛 내용으로 덮여 마찰이 안 바뀐다.
5. **단위.** 창고 · 내 에셋은 m, NVIDIA 컨베이어 에셋은 cm. 속도 20 은 초속 20 cm 다.

### 면접 질문으로 이어 보기

- **"디지털트윈으로 배치 변경을 어떻게 검토하나?"** → 원본은 subLayer 로 두고 검토안만 별도 레이어에 쌓는다. 치수는 Snap To Vertex 로 재되 **어느 점을 골랐는지와 수직 성분**까지 남기고, 결론은 Markup 을 PDF · CSV 로 넘긴다. 물리 조건은 `physics.usda` 처럼 따로 빼서 **한 번에 하나만** 바꾼다.
- **"시뮬레이터 마찰 값을 믿을 수 있나?"** → 0.9 와 0.05 는 결과 차이가 잘 보이게 고른 값이다. 실제 포장재 마찰 계수를 재서 넣기 전까지는 "이 정도면 위험하다"는 **경계 확인**용이고, 한계는 $\tan\theta$ 로 먼저 계산해 둔다.

## 해 볼 것

- [ ] 스크린샷 폴더 권한을 고치고 미션 화면 사진 · Markup PDF · CSV 다시 내보내기
- [ ] 세 번째 후보 자리 측정 · 후보마다 통로에 수직인 거리로 다시 재기
- [ ] 마찰을 0.2 · 0.27 · 0.3 으로 바꿔 $\tan 15^\circ = 0.268$ 근처에서 정말 경계가 갈리는지 확인
- [ ] 화성 중력 3.7 에서 낙하 시간을 재서 계산값 0.83 s 와 견주기
