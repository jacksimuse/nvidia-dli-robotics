# Day 16 · OpenUSD 로 부스 장면 짜기 — 파일을 나누고 레이어로 쌓는다

[← Day 15](../../04-robot-learning/day15-pl2m-reach/README.md) · [DLI 5 · 6 모듈](../README.md) · [Day 17 →](../day17-pl2m-mission/README.md) · [전체 로드맵](../../README.md)

> 공식 과정: STEP 5 · 5-1 OpenUSD 의 뼈대 · 5-2 부스 장면 만들기 · 5-3 reference 와 payload · 5-4 Variant 와 레이어 · 5-5 장면을 읽는 스크립트 · 인스턴싱 · 5-6 Kit · 앱 · 익스텐션 · 5-7 익스텐션 만들기 · 5-8 부스의 디지털트윈 · 5-9 정리
> **오늘의 질문** — 부스 · 로봇 · 컵 · 배치 · 검토 안을 여러 사람이 동시에 고친다면, 장면을 파일 하나로 둘 수 있을까? 원본을 한 글자도 고치지 않고 "이렇게 바꾸면?"을 시험하려면 어떻게 해야 할까?

## 한눈에

<div class="grid cards" markdown>

-   **여는 파일 156 B · 파일 6개 ✅**

    `scene.usda` 에는 Prim 이 하나도 없음 — 서브레이어 둘(검토 안 + 배치)을 쌓을 뿐 · 배치가 부스(62 KB) · 로봇(112 MB) · 컵을 불러옴

-   **잇는 방법 4 · 강력함 LIVERPS**

    reference(컵) · payload(부스 · 로봇) · Variant(컵 색) · 서브레이어(검토 안) — 직접 적은 값(Local)이 가장 강함

-   **도형 393 → 392 · 컵 0.795 m ✅**

    MuJoCo 부스를 USD 로 옮김 (전시장 바닥 1개 뺌) · 200 g 컵 셋을 음료대(0.75 m) 위에 강체로

</div>

![부스 장면을 이루는 파일의 크기](assets/layer_file_sizes.svg)

> [!WARNING]
> **오늘의 함정** — "안 보인다"와 "없다"는 다르다. 검토 안 레이어를 **끄면(mute)** 원래 배치가 다시 보이는데, 이는 원래 값이 지워진 적이 없기 때문이다 — 위 레이어의 opinion 이 덮고 있었을 뿐이다. 반대로 Variant 선택이나 mute 를 **열어 둔 Stage 에만** 하고 저장하지 않으면 파일은 그대로다. 그리고 물리로 돌릴 강체(5-8 의 상자 더미)를 세션 레이어에 두면 파일에 남지 않는다 → 서브레이어로 얹는다.

## 한 장 요약

```mermaid
flowchart TB
    SCENE["scene.usda (156 B)<br/>subLayers 만"] --> RE["rearrange.usda<br/>over 만 · 컵 자리 · 색 · staff_5 끔"]
    SCENE --> LAY["layout.usda<br/>def World"]
    LAY -->|"payload"| BOOTH["booth.usd<br/>/World/Site 아래 통째로"]
    LAY -->|"payload + 경로<br/></World/pl2m> 만"| ROBOT["pl2m_scene.usd<br/>STEP 4-3 의 로봇"]
    LAY -->|"reference × 3"| CUP["cup.usda<br/>강체 0.2 kg<br/>variantSet color"]
    RE -.->|"위 레이어가 이김"| LAY
    EXT["익스텐션 pinklab.cup_tools<br/>Shuffle · 색 · Home · Ctrl+Z"] -.->|"omni.kit.commands"| SCENE
```

## 핵심 개념과 원리

### 1. Stage · Prim · Property · 레이어

| 낱말 | 뜻 | 부스에서 |
|---|---|---|
| Stage | 지금 열어 둔 장면 전체 (합쳐진 결과) | Isaac Sim 의 Stage 창 |
| Prim | 장면의 한 요소 · 경로로 부름 | `/World/Cups/cup_blue` |
| Property | Prim 에 붙은 값 — Attribute 와 Relationship | `float physics:mass = 0.2` |
| Metadata | 값이 아닌 표시 | `kind = "component"` · `upAxis = "Z"` |
| Layer | USD 파일 하나 | `cup.usda` · `layout.usda` … |
| opinion | 어느 레이어가 어떤 속성에 적은 값 하나 | 컵 자리를 layout 과 rearrange 가 각각 적음 |

- 파일 머리말에 `metersPerUnit = 1` · `upAxis = "Z"` 를 **일부러** 적는다. 안 적으면 cm · Y-up 이 된다.
- `kind` 는 조상에도 있어야(group → component) 모델 단위 탐색에서 잡힌다. 물리 · 렌더에는 영향 없다.

### 2. composition — 잇는 방법 넷과 강력함의 순서

| 방법 | 쓰는 곳 | 핵심 |
|---|---|---|
| **reference** | 컵 파일 하나를 세 번 | `AddReference("cup.usda")` · `SetDefaultPrim` 덕에 파일 이름만 적으면 `/Cup` 이 옴 |
| **payload** | 부스 · 로봇 (큰 것) | reference 와 같지만 **열 때 안 불러올 수 있음** (`Usd.Stage.LoadNone`) · 둘째 인자로 파일 안의 한 Prim 만 |
| **Variant** | 컵 색 pink · blue · yellow | 한 Prim 안에 여러 모습 · 하나만 보임 · 고르지 않으면 pink |
| **서브레이어** | 검토 안 `rearrange.usda` | 앞에 적은 레이어가 위 = 이김 · `over` 로 값만 덮음 |

**LIVERPS** — Local · Inherits · VariantSets · Relocates · References · Payloads · Specializes. 가져온 쪽(layout)에서 직접 적은 값이 가져온 파일 안의 값보다 강하므로, **로봇 · 컵의 자리와 색은 가져오는 쪽에서 정한다.**

- payload 는 `/World/Site` 처럼 **따로 떼어 둔 Prim** 에 건다 — 그래야 꺼도 컵은 남는다 (강의: 불러오면 Prim 770개 · 안 불러오면 19개).
- 인스턴싱(`instanceable = true`)은 "메모리에 한 벌만" — reference 가 "파일을 한 번만 적는" 것과 다르다. 바꿀 여지는 Variant 와 인스턴스 자신의 자리 · 회전.

### 3. 어느 파일이 이겼는지 코드로 — `GetPropertyStack`

```python
place = prim.GetAttribute("xformOp:translate")
place.Get()                    # 합쳐진 결과의 값 — 어디서 왔는지는 모름
place.GetPropertyStack()       # 이 값을 적은 파일들, 강력한 순서 (맨 앞이 이김)
stage.MuteLayer(identifier)    # Layer 창의 눈 모양과 같은 일 · 파일은 그대로
```

- 열어 둔 Stage 맨 위에는 **세션 레이어**가 하나 더 있다. 사진용 카메라처럼 잠깐 쓰는 것은 여기에 두어 파일에 남지 않게 한다.

### 4. MuJoCo 장면 → USD 로 옮기는 규칙

- 둘 다 Z-up · 미터라 좌표 숫자는 그대로. 부스는 X 0 ~ 9 m · Y −6 ~ 0 m.
- MuJoCo 상자 `size` 는 **절반 크기** → 한 변 1 인 Cube 에 Scale 로 **두 배**를 준다.
- `group="0"` (라이다 · 카메라에 보이는 것) 기준으로 collider 를 붙인다. MuJoCo 조명 7개와 전시장 바닥은 옮기지 않고 부스 조명을 따로 넣는다.

### 5. Kit · 익스텐션 — 장면을 다루는 도구

- Isaac Sim 자체가 **Kit 앱** = 엔진 + 익스텐션 묶음 + `.kit` 파일. Stage 창 · URDF Importer · ROS 2 브리지가 모두 익스텐션이다.
- 익스텐션 하나 = 폴더 하나: `config/extension.toml` (이름 · 버전 · `[dependencies]` · `[[python.module]]`) + `omni.ext.IExt` 를 상속한 클래스.
- `on_startup` 에서 창 · 메뉴를 만들고 `on_shutdown` 에서 **만든 것을 빠짐없이 치운다** (Isaac Sim 이 떠 있는 동안 여러 번 켜고 꺼짐).
- 버튼의 일은 값을 바로 `Set` 하지 않고 **명령**(`omni.kit.commands.execute("ChangeProperty", …, prev=before)`)으로 → Ctrl+Z 로 되돌릴 수 있다. Variant 를 고르는 `SelectVariantPrim` 은 `omni.kit.property.usd` 에 있어 의존성에 적는다.
- 버튼의 일을 함수로 떼어 두면 창 없이 시험할 수 있다 (Shuffle → blue → Home → 되돌리기 세 번).

### 6. 디지털트윈 — 옮겨 보기 전에 묻는다

- 먼저 **무엇을 결정하려는지** 정한다. 5-8 의 질문: "상자 더미를 어디에 두면 로봇의 길을 막지 않고, 무너지지 않는가?"
- collider 마다 바닥 투영 사각형을 구해 **로봇이 실제로 다닌 길의 점들**과의 거리를 잰다. 로봇 키(1.3 m)보다 위의 간판은 뺀다.
- 사람 눈에 넓고 빈 자리가 로봇의 길이었다 (A 자리: 길에서 0.00 m → 막힘). 판정 기준은 숫자로 정해 둔다 (`--clear`).
- `--jitter 0.10 / 0.20 --drop 3` = 대충 쌓은 상자를 3초 물리로 떨어뜨려 본다. 상자 짧은 변(30 cm)의 절반에 어긋남이 가까워지면 위험.
- 검토 안은 `--save goods` → `goods.usda` (상자 다섯 개를 `def` 로) → `scene.usda` 의 subLayers 에 더하면 상자가 놓인 부스.

## 수업 흐름 · 실습 체크리스트

| 단원 | 목표 | 핵심 확인 결과 | 상태 |
|---|---|---|:---:|
| **5-1** | Stage · Prim · 레이어 · LIVERPS · kind | 개념 1 · 2 정리 | ✅ |
| **5-2 부스 만들기** | MuJoCo `booth.xml` → `booth.usd` · 사진 · PL-2M 과 컵 | `booth.usd` 62 KB · 사진 9장 (`work/booth/photos`) | ✅ |
| **5-3 reference · payload** | `work/booth_layers/` 에 `.usda` 넷 | `scene` 156 B · `layout` 1,319 B · `cup` 1,038 B | ✅ |
| **5-4 Variant · 레이어** | 컵 색 · `rearrange.usda` · mute | `rearrange.usda` 를 14:32 에 고침 (컵 셋 자리 · 색 · `staff_5` 끔) | ✅ |
| **5-5 읽는 스크립트** | `show_layers.py` · `GetPropertyStack` · 인스턴싱 | 출력이 파일로 남지 않음 | ⏳ |
| **5-6 · 5-7 익스텐션** | `pinklab.cup_tools` 켜기 · Shuffle · Ctrl+Z | 실행 기록 없음 (확인 필요) | ⏳ |
| **5-8 디지털트윈** | 길 막힘 · 무너짐 · `goods.usda` 저장 | `goods.usda` 없음 — 아직 `--save` 안 함 | ⏳ |

## 실습별 실행 결과

### 5-2 ~ 5-4 내가 만든 파일 (✅ 2026-12-14 직접 실행)

| 파일 | 크기 | 들어 있는 것 |
|---|---:|---|
| `booth_layers/scene.usda` | 156 B | `subLayers = [@./rearrange.usda@, @./layout.usda@]` — 앞의 것이 위 |
| `booth_layers/layout.usda` | 1,319 B | `Site` ← payload `booth.usd` · `pl2m` ← payload `pl2m_scene.usd</World/pl2m>` + 자리 (5.3, −3.2, 0.05) · 컵 셋 ← reference `cup.usda` |
| `booth_layers/cup.usda` | 1,038 B | 강체 0.2 kg · 원기둥 지름 5 cm · 높이 9 cm · `variantSet "color"` |
| `booth_layers/rearrange.usda` | 935 B | `over` 만: 컵 셋 자리 (7.70 ~ 7.90, −1.52 ~ −1.72) · blue 컵을 yellow 로 · `staff_5` `active = false` |
| `booth/booth.usd` | 62,213 B | 도형 392개 · 부스 조명 |
| `pl2m/pl2m_scene.usd` | 112,418,444 B | STEP 4-3 에서 가져온 로봇 (메시 포함) |

- 큰 것(부스 · 로봇)은 그대로 두고 **작은 글자 파일로 이어 붙였다.** 검토 안을 바꾸려면 935 B 파일 하나만 고치면 된다.
- 컵 가운데 높이 = 음료대 0.75 m + 컵 반 높이 0.045 m = **0.795 m** — 물리를 돌려도 이 높이면 컵이 서 있는 것.

## 막힌 것 · 기억할 것

- 스크립트로 띄운 Isaac Sim 에는 Layer 창이 기본으로 꺼져 있다 → `omni.kit.widget.layers` 를 켠다 (`show_layers.py --gui`).
- 창의 글자는 Ctrl+Z 로 새로 고쳐지지 않는다 — 마지막 버튼의 글이 남는다 (값은 되돌려짐).
- 빈 장면에서 익스텐션을 켜면 `no cups at /World/Cups` — 컵이 든 장면을 연 뒤에 쓴다.

## 해 볼 것

- [x] 5-2 ~ 5-4 부스 · 레이어 파일 만들기 · 검토 안 고치기 (✅)
- [ ] 5-5 `show_layers.py` 로 컵 자리의 `GetPropertyStack` 을 mute 전 · 후로 찍어 두기
- [ ] 5-7 익스텐션 켜고 Shuffle → Ctrl+Z 확인 · 버튼 하나(예: 컵 셋을 한 색으로) 직접 더하기
- [ ] 5-8 A ~ D 네 자리 판정 · `--jitter 0.10 / 0.20` 무너짐 · `--save goods` 로 `goods.usda` 남기기
