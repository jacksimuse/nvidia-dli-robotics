# Day 08 · Kit App Streaming — 디지털 트윈 앱을 브라우저로 보내기

[← Day 07](../day07-hil-sdg/README.md) · [DLI 2 모듈](../README.md) · [Day 09 →](../../03-sim-interfaces/day09-ros2-sensors-teleop/README.md) · [전체 로드맵](../../README.md)

> **공식 과정** Kit App Streaming (S-OV-43, 1.5시간) · DLI 2 리뷰 · 미션
> **오늘의 질문** RTX GPU 가 없는 노트북 · 태블릿에서도 디지털 트윈을 보고 조작하게 하려면? 웹 페이지의 버튼 · 센서 값이 3D 장면을 어떻게 움직이나?

> [!NOTE]
> **진행 중** — 8-1 · 8-2 완료, 8-3 은 스트리밍 앱 실행까지(브라우저 연결 전), 8-4 · 8-5 는 아직. 끝나는 대로 이어 씁니다.

## 한눈에

<div class="grid cards" markdown>

-   **81 s vs 449 s**

    USD Viewer 앱 첫 실행 `app ready` — 내 PC vs 강사 PC (RTX 셰이더 컴파일) ✅

-   **10 s**

    스트리밍 앱 첫 실행 — 셰이더 캐시를 같이 써서 바로 뜸 (강사 PC 124 s) ✅

-   **TCP 49100**

    WebRTC 신호 포트 — 브라우저는 이 포트로 붙고, 웹 ↔ 앱은 JSON 메시지로 이야기

-   **[실험실 열기](https://jacksimuse.github.io/nvidia-dli-robotics/02-sil-hil/day08-kit-app-streaming/lab/index.html)**

    센서 값 → 색 · 메시지 JSON 만들기 · "success 인데 색이 안 바뀜" 재질 함정

</div>

![USD Viewer 앱 첫 실행까지 걸린 시간](assets/first_launch_app_ready.svg)

> [!WARNING]
> **오늘의 함정** — 메시지 응답이 `success` 여도 화면 색이 바뀌었다는 보장은 없다. 텍스처 재질은 `diffuse_color_constant` 가 아니라 `diffuse_tint` 를 바꿔야 보인다 (강사 PC, 8-4).

## 한 장 요약

```mermaid
flowchart LR
    subgraph GPU["GPU 서버 (내 PC · 컨테이너 · Kubernetes)"]
        K["Kit 앱<br/>xyz.dt_viewer_streaming.kit<br/>USD 장면 렌더링"]
        M["messaging 확장<br/>stage_loading · color_control"]
        K --- M
    end
    subgraph WEB["브라우저 (GPU 없음)"]
        W["web-viewer-sample<br/>React · AppStreamer"]
        P["버튼 · 색 패널<br/>센서 시뮬레이터"]
        W --- P
    end
    K -->|"영상 (WebRTC)"| W
    W -->|"마우스 · 키보드"| K
    P -->|"JSON 메시지<br/>openStageRequest · setPrimColor"| M
    M -->|"stageSelectionChanged · setPrimColorResult"| P
```

| 조각 | 무엇 | 오늘 상태 |
|---|---|:---:|
| Kit 앱 (`.kit`) | 어떤 확장을 켤지 · 설정을 적은 목록. USD Viewer 템플릿 = 뷰포트만 있는 가장 가벼운 앱 | ✅ |
| 스트리밍 레이어 | 같은 앱에 `omni.kit.livestream.webrtc` 를 켠 `_streaming.kit` 를 하나 더 둔 것 | ✅ |
| messaging 확장 | 웹 ↔ 앱 메시지를 받는 쪽 (템플릿이 같이 만들어 줌) | ✅ 생성 · 8-4 수정 ⏳ |
| web-viewer-sample | NVIDIA 의 React 예제 클라이언트 (`npm run dev` → `localhost:5173`) | ⏳ |
| 컨테이너 · OKAS | 앱을 이미지 하나로 묶어 Kubernetes 에서 요청마다 띄움 | ⏳ |

**배포 방식** — 로컬 스트리밍(`./repo.sh launch -- --no-window`, 8-3) → 컨테이너(`./repo.sh package --container`, 8-5) → OKAS(Omniverse Kit App Streaming, Kubernetes, 구조만 읽기) → Omniverse Cloud · GDN(NVIDIA 관리형, 소개만).

---

## 8-1 · 왜 스트리밍인가

- Isaac Sim · 디지털 트윈 같은 Omniverse 앱은 RTX GPU 가 있어야 돈다. 보는 사람(현장 작업자 · 고객 · 관리자)의 노트북에는 그런 GPU 가 없다.
- **앱은 GPU 서버에서, 화면만 영상으로 브라우저에** 보낸다. 마우스 · 키보드는 거꾸로 서버로. 설치 없이 링크 하나.
- 웹 페이지와 앱은 **메시지(JSON)** 로 이야기한다 — "이 USD 를 열어", "이 물체를 빨갛게", "선택이 바뀌었어". 웹 쪽 버튼 · 차트 · 외부 데이터가 3D 장면을 움직일 수 있다.

| | 버전 (이 과정) |
|---|---|
| kit-app-template | `107.3` 브랜치 — Isaac Sim 5.1 과 같은 Kit 세대 (로그: Kit `107.3.0`) |
| web-viewer-sample | `1.5.2` 브랜치 — Kit 107.3.1 이상은 1.5.2 (`main` 은 호환 안 될 수 있음) |

```bash
cd ~/nvidia_dli
git clone -b 107.3 https://github.com/NVIDIA-Omniverse/kit-app-template.git
git clone -b 1.5.2 https://github.com/NVIDIA-Omniverse/web-viewer-sample.git
```

## 8-2 · USD Viewer 앱 만들기 · 빌드 · 실행 (✅ 2026-12-03)

```bash
cd ~/nvidia_dli/kit-app-template
./repo.sh template new      # Application → USD Viewer → 이름 xyz.dt_viewer → 확장 2개 기본값 → 레이어 Yes: Kit App Streaming
./repo.sh build
./repo.sh launch -- --/app/auto_load_usd='${omni.usd_viewer.samples}/samples_data/stage01.usd'
```

`template new` 가 만든 것 — `premake5.lua` 에 `define_app(...)` 두 줄, `repo.toml` 의 precache 목록에 앱 두 개가 추가됨:

| 파일 | 무엇 |
|---|---|
| `source/apps/xyz.dt_viewer.kit` | 앱 본체 (표시 이름 "XYZ Digital Twin Viewer") |
| `source/apps/xyz.dt_viewer_streaming.kit` | 본체 + `omni.kit.livestream.webrtc` (스트리밍) |
| `source/extensions/my_company.my_usd_viewer_messaging_extension` | 웹 메시지 처리 — `stage_loading.py` · `stage_management.py` |
| `source/extensions/my_company.my_usd_viewer_setup_extension` | 시작 설정 · 레이아웃 |

**내가 잰 값** (RTX 5070 Ti Laptop 12 GB · 드라이버 580.178, Kit 로그 `~/.nvidia-omniverse/logs/Kit/`)

| 실행 | 내 PC ✅ | 강사 PC |
|---|---:|---:|
| 데스크톱 앱 첫 실행 → `app ready` | **81.4 s** | 449 s (약 7분) |
| `stage01.usd` 열림 | 102.5 s 에 열림 | — |
| 스트리밍 앱 첫 실행 → `app ready` | **10.1 s** | 124 s |

- 첫 실행이 오래 걸리는 이유 = RTX 셰이더 컴파일 (README: 5~8분). 데스크톱 앱이 만든 셰이더 캐시를 스트리밍 앱이 같이 써서 내 PC 에서는 두 번째 앱이 10 초 만에 떴다.
- 그냥 `./repo.sh launch` 로 띄우면 **빈 뷰포트가 정상** — USD Viewer 는 웹 클라이언트가 "이 파일 열어"(`openStageRequest`)라고 보내 주길 기다리는 앱이다. 그래서 `--/app/auto_load_usd=` 로 샘플을 직접 열었다.
- 장면에서 Cone · Cube · Sphere · Table 을 고를 때마다 messaging 확장이 `Selection changed: ... ['/World/Cone']` 을 로그에 남김 = 웹으로 보낼 `stageSelectionChanged` 메시지의 재료.

## 8-3 · 웹 브라우저로 스트리밍 (🔄 앱 실행까지)

```bash
# 터미널 1 — 스트리밍 앱을 창 없이
cd ~/nvidia_dli/kit-app-template
./repo.sh launch -- --no-window            # 목록에서 xyz.dt_viewer_streaming.kit
ss -ltnp | grep 49100                       # kit 가 0.0.0.0:49100 LISTEN

# 터미널 2 — 웹 클라이언트
cd ~/nvidia_dli/web-viewer-sample
npm install && npm run dev                  # → http://localhost:5173 (Chrome · Edge)
```

- `stream.config.json` 기본값 `"source": "local"`, `server 127.0.0.1`, `signalingPort 49100` — 같은 PC 의 Kit 앱에 바로 붙는다. 다른 PC 의 앱을 보려면 `server` 를 그 PC 의 IP 로.
- 연결되면 클라이언트가 `openStageRequest` 로 `stage01.usd` 를 열고, `getChildrenRequest` 로 받은 prim 목록을 오른쪽에 보여 준다. 목록에서 고르면 뷰포트도, 뷰포트에서 고르면 목록도 따라간다 (`selectPrimsRequest` · `stageSelectionChanged`).
- 조작: 클릭 = 선택 · Alt + 왼쪽 끌기 = 돌기 · Alt + 오른쪽 끌기 = 확대 · 가운데 끌기 = 이동 · 오른쪽 버튼 + WASDQE = 날기.

> [!CAUTION]
> **내가 겪은 것** — 스트리밍 앱을 `--no-window` 없이 창으로 띄우고(브라우저 연결 전) 물체를 골랐더니 로그에 경고가 11번 났다:
> `sendCustomMessageToClient: send failure: 0x800b1000 ({"event_type": "stageSelectionChanged", ...})`
> 받을 브라우저가 없는데 앱이 선택 변경 메시지를 보내려 한 것. 스트리밍 앱은 **창 없이 띄우고 브라우저로만 조작**하는 게 맞다 (README 경고: 창과 클라이언트가 충돌).

남은 것: `npm install` → 브라우저 연결 → 화면 캡처 ⏳

## 8-4 · 웹 ↔ Kit 커스텀 메시지 — 색 바꾸기 · 센서 시뮬레이터 (⏳)

웹 버튼으로 3D 물체 색을 바꾸는 **새 메시지 하나**를 양쪽에 만든다. 공식 과정의 Power BI · Azure IoT 데이터 연결을, 브라우저 안 "온도 센서 시뮬레이터"(1초마다 값)로 대신한다.

```json
{"event_type": "setPrimColor", "payload": {"prim_path": "/World/Sphere", "color": [0.9, 0.1, 0.1]}}
```

| 방향 | event_type | 처리하는 곳 |
|---|---|---|
| 웹 → Kit | `setPrimColor` | Kit messaging 확장에 새로 넣는 `color_control.py` |
| Kit → 웹 | `setPrimColorResult` (`result: "success" \| "error"`, `error`) | 웹 `Window.tsx` 의 `_handleCustomEvent` |

Kit 쪽 핵심은 템플릿의 `stage_loading.py` 가 `openStageRequest` 를 받는 방식과 똑같다 — **받을 이름은 메시지 버스에서 구독, 보낼 이름은 등록 후 dispatch**:

```python
messaging.register_event_type_to_send("setPrimColorResult")          # 보낼 이름 등록
bus = omni.kit.app.get_app().get_message_bus_event_stream()
self._subs.append(bus.create_subscription_to_pop_by_type(
    carb.events.type_from_string("setPrimColor"), self._on_set_color))  # 받을 이름 구독
```

색은 물체에 묶인 재질(OmniPBR 등 MDL 셰이더)의 기본 색을 바꾼다. 재질이 없으면 메시의 `displayColor`.

| 물체 (stage01) | 재질 | `diffuse_color_constant` 만 바꾸면 | `diffuse_tint` 까지 바꾸면 |
|---|---|---|---|
| Sphere | 단색 | 바뀜 | 바뀜 |
| Cube | 콘크리트 텍스처 `Concrete_Rough.mdl` | **응답은 success, 화면은 그대로** (텍스처가 덮음) | 바뀜 |
| Cone | 스테인리스 `Steel_Stainless.mdl` | 그 입력이 없음 | 바뀜 |

(강사 PC 결과 — 내 PC 에서 다시 확인 예정 ⚠️)

웹 쪽 센서 시뮬레이터 — 20~40 °C 를 파랑(낮음) ~ 빨강(높음)으로:

```ts
const temp = 30 + 10 * Math.sin(t / 3) + (Math.random() - 0.5) * 2;
const k = Math.min(1, Math.max(0, (temp - 20) / 20));
const hex = "#" + [k, 0.2, 1 - k].map(v => Math.round(v * 255).toString(16).padStart(2, "0")).join("");
```

> [!TIP]
> **웹 없이 먼저 시험** — `--exec test_color.py` 로 Kit 안에서 같은 `setPrimColor` 를 메시지 버스에 dispatch 해 보면, 웹까지 엮기 전에 Kit 쪽만 따로 확인할 수 있다. 실제 서비스라면 `setInterval` 자리에 MQTT · REST · WebSocket 으로 받은 센서 값이 들어간다.

## 8-5 · 컨테이너로 패키징 · Kubernetes 구조 읽기 (⏳)

```bash
./repo.sh package --container --name xyz-dt-viewer   # 시작할 앱 = 반드시 _streaming.kit
./repo.sh launch --container                          # docker run --gpus all --network=host ...
```

| 항목 | 강사 PC |
|---|---|
| 바탕 이미지 | `nvcr.io/nvidia/omniverse/ov-base-ubuntu-22:2025.2.0` |
| 결과 | `xyz-dt-viewer:latest` 5.67 GB (압축 1.86 GB), 1분 45초 |
| 컨테이너 안 `app ready` | 42 s, 호스트 49100 열림 |
| 브라우저 연결 | 16 초 만에 끊김 `NVST_CCE_DISCONNECTED` — **강사 PC 에서도 미해결** |

**OKAS 흐름** (`stream.config.json` 을 `"source": "stream"` 으로) — ① App Server · Stream Server 주소 → ② 앱 → 버전 → 프로필(GPU · 설정 묶음) → ③ 세션 요청 → ④ 준비될 때까지 폴링 → ⑤ AppStreamer 연결 → ⑥ End Stream → 컨테이너 정리. 운영자는 이미지를 레지스트리(NGC private registry 등)에 올리고 OKAS 에 "앱 · 버전 · 프로필"로 등록한다.

---

## DLI 2 리뷰 (5~8일차)

| 일차 | 핵심 | 기억할 것 |
|:---:|---|---|
| [05](../day05-sil-hil-ros2/) | ROS 2 Bridge, Action Graph 로 센서 토픽 | Isaac Sim 터미널에는 ROS 를 source 하지 않음 |
| [06](../day06-isaac-ros-segmentation/) | Isaac ROS 4.0 컨테이너, NITROS · TensorRT, SIL | 시뮬레이터 = 센서, 같은 ROS 2 소프트웨어를 그대로 시험 |
| [07](../day07-hil-sdg/) | HIL, SDG · 도메인 랜덤화 · YOLO | 병목은 GPU, 합성 데이터는 "내용"이 중요 |
| 08 | Kit App Streaming, 커스텀 메시지, 컨테이너 | **앱은 GPU 서버, 화면은 브라우저, 데이터는 메시지** |

**🎯 DLI 2 미션 (하나 골라서)**

| 미션 | 할 일 | 내 선택 |
|---|---|:---:|
| A. 상태 대시보드 | 물체를 고르면 이름 · 위치 · 색을 Kit → 웹 메시지로 보내 표로 | |
| B. 센서 → 트윈 | Python 이 만든 "온도"를 파일 · REST 로 받아 세 물체를 각각 칠하기, 임계값을 넘으면 깜빡이게 | |
| C. 장면 바꾸기 | Isaac Sim 에서 만든 창고 USD 를 USD Viewer 의 `usdAssets` 목록에 넣어 스트리밍으로 열기 | |

## 어디에 쓰고 어떻게 응용하나

**스트리밍이 필요한 상황** — 현장 태블릿에서 디지털 트윈 보기 · 고객에게 설치 없이 링크로 시연 · GPU 서버 한 대를 여러 사람이 나눠 쓰기 · 웹 대시보드(차트 · 알람)와 3D 장면을 한 화면에.

| 응용 아이디어 | 연결 | 상태 |
|---|---|:---:|
| Day 06 사람 수 → 속도 노드의 값을 웹으로 받아, 로봇 주변 구역을 초록 · 노랑 · 빨강으로 칠하기 | [Day 06](../day06-isaac-ros-segmentation/README.md) + 8-4 | ⏳ |
| Day 04 창고 · 픽앤플레이스 장면을 USD Viewer 로 열어 스트리밍 (미션 C) | [Day 04](../../01-robotics-foundations/day04-integration-mission/README.md) | ⏳ |
| ROS 2 토픽(`/cmd_vel`, 배터리) → rosbridge · WebSocket → 웹 → `setPrimColor` 로 상태 표시 (미션 B 의 실제 버전) | Day 05 + 8-4 | ⏳ |

## 실습 코드

아직 내가 쓴 코드는 없음. 강의 배포 파일 `color_control.py` · `extension.py` · `test_color.py` · `Window_color_panel.diff` 는 PinkLAB 저작물이라 올리지 않음 (로컬 `~/nvidia_dli/work/day08/labs/`).

## 다음 (Day 09)

DLI 3 · 로봇 학습과 Isaac Lab.
