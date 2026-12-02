# 📕 DLI 시험 · 퀴즈 대비

[← 용어집 목차](README.md) · [ROS 2 · 로봇 용어 ←](ros2-robotics.md)

> 과정 평가(데일리 퀴즈 · 통합 미션)와 **NVIDIA OpenUSD 자격시험** 대비 노트입니다.
> 공식 퀴즈 문항은 구글 클래스룸에만 있으므로, 여기에는 **강의에서 "퀴즈 범위"로 표시된 내용과 확인 질문**을 문답 카드로 정리했습니다.

## 1. 평가 구조

```mermaid
flowchart LR
    Q["📝 데일리 퀴즈<br/>(공식 과정 퀴즈 포함)<br/>구글 클래스룸"] --> M["🎯 통합 미션<br/>4 · 8 · 12 · 16 · 19 · 23일차"]
    M --> C1["🎓 DLI 수료증<br/>NVIDIA Isaac for<br/>Accelerated Robotics"]
    M --> C2["🏅 NVIDIA 자격증<br/>OpenUSD Development<br/>(12월 말 ~ 1월 초)"]
```

| 평가 | 내용 | 언제 |
|---|---|---|
| 데일리 퀴즈 | 강의마다 `[QUIZ] DAY-05-1` 같은 이름, 공식 과정 퀴즈 범위 포함 | 매일 |
| 통합 미션 | 모듈마다 1회 | 4 · 8 · 12 · 16 · 19 · 23일차 |
| DLI 수료증 | IL 워크숍: NVIDIA Isaac for Accelerated Robotics | 과정 수료 |
| 자격시험 | **NVIDIA-Certified Professional: OpenUSD Development (NCP-OUSD)** | 12월 말 ~ 1월 초 |

### 공식 과정 코드 ↔ 일차

| 코드 | 공식 과정 | 일차 |
|---|---|:---:|
| S-OV-35 | A Beginner's Guide to Autonomous Robots | 01 |
| S-OV-34 | An Introduction to AI-Based Robot Development With Isaac ROS (0.5시간, 이론 + 퀴즈 30분) | 01 |
| — | Simulating Your First Robot in Isaac Sim | 02 |
| — | Ingesting Robot Assets | 03 |
| S-OV-31 | Developing Robots With SIL in Isaac Sim (L1~L8) | 05 · 06 |
| S-OV-32 | Leveraging ROS 2 and HIL in Isaac Sim (L1~L4) | 05 · 07 |
| S-OV-30 | Synthetic Data Generation for Perception Model Training in Isaac Sim (L1~L5) | 07 |

> 공식 본문은 Isaac Sim 4.5 · Ubuntu 22.04 · Humble 기준입니다. 퀴즈는 공식 본문 기준이라 **이름이 바뀐 메뉴 · import 경로**를 양쪽 다 알아 두세요 (아래 4절).

---

## 2. 일차별 퀴즈 대비 카드

각 질문을 먼저 떠올려 보고 펼쳐서 확인하세요.

### Day 01 · 자율로봇 · Isaac ROS (S-OV-35 · S-OV-34)

<details><summary>자율로봇이 매 순간 반복하는 다섯 단계는?</summary>

센싱 → 인지 → 위치추정 · 지도 → 경로계획 → 제어
</details>

<details><summary>바퀴 회전만으로 구한 위치(오도메트리)가 시간이 갈수록 틀리는 이유와 해결은?</summary>

미끄럼 · 바퀴 마모 오차가 **누적**됨 (실습: 72초 뒤 약 1 m). 라이다 · 카메라로 지도와 맞춰 보정 (위치추정 · SLAM).
</details>

<details><summary>PID 의 P · I · D 는 각각 무엇을 하나?</summary>

P = 빠르게 따라감 (크면 오버슈트) · I = 끝까지 남는 오차 제거 · D = 오차가 줄어드는 속도를 보고 넘침 억제
</details>

<details><summary>A* 가 Dijkstra 보다 적게 탐색하는 이유는? 경로 길이는 다른가?</summary>

"목표까지 남은 직선 거리(휴리스틱)"를 더해 목표 쪽부터 펼침. 둘 다 같은 최단 경로 (실습: 29.2 m, 탐색 칸 20만 vs 7만).
</details>

<details><summary>Isaac ROS 는 새로운 ROS 인가?</summary>

아니다. **ROS 2 위에 얹는 CUDA 가속 패키지 + AI 모델 모음**. 기존 ROS 2 앱과 완전 호환. 참조 워크플로: Isaac Manipulator(로봇팔) · Isaac Perceptor(이동로봇).
</details>

<details><summary>NITROS 가 없애는 것은? 두 기능은?</summary>

GPU → CPU → GPU 메모리 복사. **Type adaptation**(가속기에 맞는 형식으로 주고받기) + **Type negotiation**(노드끼리 지원 형식을 알리고 최적 선택). NITROS 를 모르는 노드(RViz 등)에는 자동으로 일반 메시지로 변환. ROS 2 Humble 부터.
</details>

<details><summary>ROS 는 운영체제인가?</summary>

아니다. 로봇 앱용 **미들웨어**(분산 시스템 프레임워크). NVIDIA 는 OSRA 창립 멤버.
</details>

<details><summary>NVIDIA 의 "Three Computer" 에서 실습 PC 는 어느 자리?</summary>

① 학습(클라우드/DGX) ② **시뮬레이션(Omniverse · Isaac Sim — 실습 PC)** ③ 로봇 안 컴퓨터(Jetson)
</details>

### Day 02 · 첫 로봇 · ROS 2 센서

<details><summary>RViz 에 라이다 점이 안 보일 때 가장 먼저 볼 것은? (공식 퀴즈)</summary>

RViz **Fixed Frame** 이 Isaac Sim 의 **Frame Id**(`sim_lidar`)와 같은지.
</details>

<details><summary>Isaac Sim 이 카메라 영상을 ROS 2 로 내보내는 노드 조합은? (공식 퀴즈 범위)</summary>

On Playback Tick → **Isaac Create Render Product**(Camera Prim 지정) → **ROS2 Camera Helper**(type = rgb, topic, frame id)
</details>

<details><summary>라이다 → LaserScan 그래프의 노드 네 개는?</summary>

On Playback Tick · Isaac Read Lidar Beams · ROS2 Publish Laser Scan · Isaac Read Simulation Time(→ Time Stamp)
</details>

<details><summary>ros2 topic list 에 토픽이 안 나오면?</summary>

Isaac Sim 이 Play 중인지, 터미널들의 `ROS_DOMAIN_ID` 가 같은지.
</details>

### Day 05 · SIL · HIL (S-OV-31 L1~L4 · S-OV-32 L1~L2)

<details><summary>SIL 과 HIL 의 차이는? 무엇을 먼저?</summary>

둘 다 환경은 시뮬레이션. SIL = 소프트웨어가 개발 PC 에서 → **알고리즘이 맞나**. HIL = 실제 로봇 컴퓨터(Jetson)에서 → **속도 · 메모리 · 전력 · 통신이 버티나**. SIL 먼저.
</details>

<details><summary>Isaac Sim 으로 SIL 하는 세 가지 방법은?</summary>

① OmniGraph(Action Graph) ② Python API(Script Editor · standalone) ③ ROS 패키지 직접 실행(Nav2 · MoveIt · Isaac ROS)
</details>

<details><summary>시뮬레이션으로 시험하는 이유 세 가지?</summary>

비용 · 시간(시제품 불필요) · 안전(가상 로봇만 부서짐) · 반복 개선. 그리고 AI 는 처음 보는 상황(외삽)에 약하므로 극단 상황을 만들어 시험.
</details>

<details><summary>차동구동 로봇에 주는 Twist 에서 쓰는 두 값과 부호?</summary>

`linear.x`(앞뒤, m/s) · `angular.z`(회전, rad/s, **+ = 왼쪽/반시계**). ROS 좌표: x 앞 · y 왼쪽 · z 위.
</details>

<details><summary>/cmd_vel → Nova Carter 그래프의 핵심 노드 흐름은?</summary>

ROS2 Subscribe Twist → (Scale To/From Stage Units) → Break Vector3 → **Differential Controller**(wheelRadius · wheelDistance) → **Articulation Controller**(관절 이름 배열은 Constant Token × 2 → Make Array)
</details>

<details><summary>Make Array 에 입력을 하나만 두면?</summary>

`shape mismatch` 경고, 로봇이 안 움직임 → Property 의 **+** 로 `input1` 추가.
</details>

<details><summary>USD API 와 Core API 의 차이?</summary>

USD API(`pxr`) = Prim · 속성을 하나씩 (상자 예제 약 20줄). Core API(`isaacsim.core.api`) = `World`, `DynamicCuboid` 같은 고수준 (4줄).
</details>

<details><summary>TOPS 는? Nova Carter 실제 제품의 Jetson 은?</summary>

1초에 몇 조 번 연산(AI 처리량 척도). Jetson **AGX Orin**. (Orin Nano ~ AGX Orin 275 TOPS ~ Thor)
</details>

### Day 06 · 영상 분할 SIL (S-OV-31 L5~L8)

<details><summary>왜 rosbag 으로 먼저 시험하나? (L6)</summary>

같은 입력으로 몇 번이고 재현 → 시뮬레이션 · 로봇 문제와 섞이지 않게 **소프트웨어만 먼저 검증**. 그다음 입력만 Isaac Sim 카메라로 바꿈(L7).
</details>

<details><summary>분류 · 검출 · 분할의 차이? PeopleSemSegNet 의 출력은?</summary>

이미지 1라벨 / 물체마다 상자 / **픽셀마다** 라벨. 사람 = 1, 배경 = 0 마스크.
</details>

<details><summary>TensorRT 엔진(model.plan)을 다른 PC 로 복사하면 안 되는 이유?</summary>

엔진은 **그 GPU 전용**으로 최적화됨 → 각 PC 에서 ONNX 로부터 다시 만든다.
</details>

<details><summary>Isaac ROS 를 Docker 컨테이너에서 쓰는 이유와 주의점?</summary>

CUDA 13 · TensorRT 10 등이 Isaac Lab(PyTorch) 등과 섞이지 않게 (공식 권장). `--rm` 이라 **첫 터미널을 닫으면 컨테이너 삭제** → apt 설치는 매번, 모델은 마운트 폴더에 남음. `--network host` 라 호스트 토픽이 보임.
</details>

<details><summary>분할 파이프라인 토픽 순서는?</summary>

`/image_rect` → `/unet_encoder/...`(크기 조정 · 정규화 · 텐서) → 추론 → `/unet/raw_segmentation_mask` · `/unet/colored_segmentation_mask`
</details>

<details><summary>SIL 의 핵심을 Day 06 실습으로 설명하면?</summary>

분할 노드 · 엔진은 그대로, **입력 토픽만** rosbag → Isaac Sim 카메라로 바뀜. 실제 로봇도 같은 토픽 이름이면 그대로 동작.
</details>

### Day 07 · HIL · 합성 데이터 (S-OV-32 L3~L4 · S-OV-30 L1~L5)

<details><summary>HIL 에서 처음 드러나는 문제 세 가지는?</summary>

메모리 부족 · 처리 속도가 카메라를 못 따라감 · 네트워크 전송 지연.
</details>

<details><summary>HIL 실습에서 두 PC 를 무엇으로, 어떻게 연결하나?</summary>

**유선 LAN** (큰 데이터 · 실시간성 · 안정성), 같은 공유기, 고정 IP, 같은 `ROS_DOMAIN_ID`. Isaac ROS 컨테이너는 `--network host` 라 바로 통신.
</details>

<details><summary>Jetson 의 자원 상태를 ROS 2 로 보는 방법은? (공식)</summary>

jetson-stats(jtop) · Isaac ROS Jetson Stats → `/diagnostics` → rqt Diagnostics Viewer. 처리 속도는 `ros2 topic hz`.
</details>

<details><summary>CPU 를 0.5코어로 줄여도 UNet 이 거의 그대로인 이유는?</summary>

NITROS 로 영상을 GPU 메모리에 둔 채 TensorRT 로 GPU 에서 계산 → CPU 를 거의 안 씀. 병목은 GPU.
</details>

<details><summary>합성 데이터(SDG)의 장점은?</summary>

시뮬레이터가 물체 위치를 알아 **레이블이 자동 · 정확**, 원하는 양과 상황(드물고 위험한 장면), 비용 · 시간 절약.
</details>

<details><summary>도메인 랜덤화로 바꾸는 네 가지는? (공식)</summary>

물체(자세 · 크기 · 질감 · 색) · 조명(세기 · 시간대 · 채도) · 배경(그림 · 질감) · 질감과 색.
</details>

<details><summary>도메인 갭의 두 종류와 줄이는 방법은?</summary>

외관 차이 → 더 사실적인 렌더링, 내용 차이 → 더 다양한 장면(방해물). 도메인 랜덤화는 둘 다 줄임. 실제 사진을 조금 섞는 것도 방법.
</details>

<details><summary>Replicator 로 데이터를 만드는 세 단계는?</summary>

① 장면 · 물체 (`semantics` 로 레이블 지정) ② `rep.trigger.on_frame` 안에서 프레임마다 랜덤화 ③ Writer(KittiWriter 등) + render product 로 기록.
</details>

<details><summary>mAP50 이란?</summary>

예측 상자와 정답 상자가 50% 이상 겹치면 맞은 것으로 칠 때의 평균 정밀도 — 물체 탐지의 대표 점수. (공식 예시 모델 mAP 78%)
</details>

<details><summary>합성 데이터만으로 학습한 모델을 실제 사진에서 확인할 때 주의할 점은?</summary>

정답 상자가 없으면 mAP 를 못 냄 → 눈으로 확인. **상자를 많이 찾았다 = 좋다가 아님** (오탐). 두 모델 비교는 **같은 검증셋**으로.
</details>

---

## 3. OpenUSD 자격시험 (NCP-OUSD)

### 시험 형식

| 항목 | 값 |
|---|---|
| 이름 | NVIDIA-Certified Professional: OpenUSD Development |
| 시간 · 문항 | 120분 · 60~70문항 |
| 응시 | Certiverse 계정 필요, 응시료 $200 |

### 출제 영역과 비중 (Study Guide v1.1.0 기준)

| 영역 | 비중 | 핵심 | 내 실습 연결 |
|---|:---:|---|---|
| **Composition** | **23%** | 컴포지션 아크 · LIVRPS 강도 순서 · 레이어 스택 | Day 04 그리퍼 variant/payload |
| Data Exchange | 15% | 다른 형식 ↔ USD 변환 (URDF · CAD · FBX), 단위 · 축 | Day 03 URDF → USD |
| Pipeline Development | 14% | 에셋 구조 · 버전 관리 · 파이프라인 설계 | Day 04 `build_scene.py` |
| Data Modeling | 13% | Prim · 속성 · 스키마 · 계층 구조 | Day 02 SimpleRobot |
| Debugging & Troubleshooting | 11% | Stage 를 조사해 예상과 다른 컴포지션 결과 원인 찾기 | Day 04 강체 안 강체 에러 |
| Content Aggregation | 10% | 레퍼런스 · 인스턴싱으로 큰 장면 조립 | Day 04 창고 + 작업대 + 머그 |
| Visualization | 8% | Hydra · purpose · 재질 · 조명 | Day 02 시각 전용 부품 |
| Customizing USD | 6% | 커스텀 스키마 · 플러그인 | — |

> ⚠️ 비중은 Study Guide PDF 와 2차 자료 기준입니다. 시험 전에 [NVIDIA 공식 페이지](https://www.nvidia.com/en-us/learn/certification/openusd-development-professional/)의 최신 표와 대조하세요.

### 핵심 용어

| 용어 | 뜻 |
|---|---|
| **Stage** | 합성(컴포지션)이 끝난 장면 전체 — 우리가 보는 결과 |
| **Layer** | USD 파일 하나 (`.usda` 텍스트 · `.usdc` 바이너리 · `.usdz` 묶음) |
| **Prim** | 장면 트리의 항목 하나 (`/World/robot`) |
| Property = **Attribute** + **Relationship** | 값을 가진 속성(`radius`) + 다른 Prim 을 가리키는 연결(`material:binding`) |
| Prim Path / `Sdf.Path` | Prim 주소. 속성은 `.` 로 (`/World/Cube.size`) |
| Spec · **Opinion** | 레이어 안의 기록 하나 · 같은 속성에 대한 각 레이어의 "의견" — 강한 쪽이 이김 |
| **Schema** — Typed(IsA) / **API** | Prim 의 종류(`UsdGeom.Mesh`) / 덧붙이는 기능(`UsdPhysics.RigidBodyAPI`) |
| **Default Prim** | 이 레이어를 참조할 때 기본으로 가져올 Prim (Day 04: 없으면 레퍼런스가 비어 보임) |
| `metersPerUnit` · `upAxis` | 단위(1.0 = m, 0.01 = cm) · 위쪽 축(Z/Y). **단위 미지정 시 cm 로 읽힘** |
| Xformable · xformOp | 이동 · 회전 · 크기 연산 순서. 부모 scale 이 자식 좌표에 곱해짐 (Day 02 함정) |
| TimeCode · timeSamples | 시간별 값 (애니메이션) / Default 는 시간 없는 값 |
| **Kind** · Model hierarchy | `assembly` > `group` > `component` > `subcomponent` |
| Purpose | `default` · `render` · `proxy` · `guide` — 어떤 용도에서 보일지 |
| Instancing | 같은 에셋을 메모리 공유로 여러 번 (`instanceable = true`) |
| Edit Target | 지금 편집이 기록될 레이어 |
| Flatten | 컴포지션 결과를 레이어 하나로 굳힘 |
| Asset Resolver (Ar) | 에셋 경로 → 실제 파일 위치 |
| Hydra | USD 렌더링 프레임워크 |
| 도구 | `usdview` (보기) · `usdcat` (변환/출력) · `usdchecker` (규칙 검사) · `usdedit` |

### 컴포지션 아크 — LIVRPS (강한 순서)

```mermaid
flowchart LR
    L["L<br/>Local<br/>(레이어 스택 ·<br/>sublayer)"] --> I["I<br/>Inherits<br/>(클래스 상속)"] --> V["V<br/>VariantSets<br/>(선택지)"] --> R["R<br/>References<br/>(가져오기)"] --> P["P<br/>Payloads<br/>(지연 로딩)"] --> S["S<br/>Specializes<br/>(기본값)"]
    style L fill:#76b900,color:#fff
    style S fill:#999,color:#fff
```

| 아크 | 언제 쓰나 | 기억 포인트 |
|---|---|---|
| **Sublayer** | 부서별 작업을 층으로 쌓기 | 같은 레이어 스택 = Local. 위 레이어가 강함 |
| **Inherits** | 여러 Prim 에 공통 수정을 한 번에 | 클래스(`class`) Prim 을 고치면 전부 반영 |
| **VariantSet** | 한 에셋의 여러 버전 (색 · LOD · 그리퍼 종류) | 선택된 variant 하나만 합성 |
| **Reference** | 다른 파일의 에셋을 가져오기 | 대상의 Default Prim (또는 지정 경로) |
| **Payload** | 무거운 에셋을 나중에 로드 | 로드/언로드 가능 — Reference 와 차이 |
| **Specializes** | 가장 약한 "기본값" | 어떤 의견에도 지는 기본 |

> 외우는 법: **"LIVRPS"** — 로컬이 가장 세고, Specializes 가 가장 약하다. 최신 USD 에는 Relocates 가 더해져 **LIVERPS** 로도 씁니다.
> 문제 유형: "같은 속성을 sublayer 와 reference 에서 다르게 주면 무엇이 보이나?" → **Local(sublayer) 이 이김**.

### 내 실습에서 만난 USD 함정 (시험의 Debugging 영역과 연결)

| 증상 | 원인 | 일차 |
|---|---|:---:|
| URDF 로 옮긴 바퀴 위치가 절반 | 부모 scale 이 적용된 로컬 좌표 | 02 |
| 그래프 값이 저장 후 사라짐 | 실행 중 그래프에만 쓰고 USD 속성(레이어)에 안 씀 | 02 |
| 로봇이 1000 kg | MassAPI 없음 → 밀도 기본값 | 02 |
| 창고를 넣을 World 가 없음 | Default Prim 미지정 | 04 |
| 팔레트잭이 100배 크게 나옴 | cm 단위 에셋 (`metersPerUnit` 0.01) → `scale=0.01` | 07 |
| `missing xformstack reset when child of another enabled rigid body` | 강체 Prim 아래 강체 Prim (계층 설계 오류) | 04 |

### 공부 자료

- [Learn OpenUSD (NVIDIA 공식 학습 과정)](https://docs.nvidia.com/learn-openusd/latest/) — 자격시험 안내: [Why OpenUSD Developer Certification](https://docs.nvidia.com/learn-openusd/latest/why-openusd-developer-certification.html)
- [NCP-OUSD 자격 페이지](https://www.nvidia.com/en-us/learn/certification/openusd-development-professional/) — Study Guide PDF 다운로드
- 한 단계 아래: [NVIDIA-Certified Associate: OpenUSD Foundations & Workflows](https://www.nvidia.com/en-us/learn/certification/openusd-foundations-workflows-associate/)

---

## 4. 공식 과정(4.5 · Humble) ↔ 이 과정(5.1 · Jazzy) 차이 — 퀴즈 함정

| 공식 본문 | 이 과정 |
|---|---|
| `Window > Visual Scripting > Action Graph` | `Window > Graph Editors > Action Graph` (또는 Stage 우클릭 > Create > Visual Scripting) |
| `from omni.isaac.core ...` | `from isaacsim.core.api ...` (옛 이름은 경고, 6.0 에서 제거) |
| Ubuntu 22.04 · ROS 2 Humble | Ubuntu 24.04 · ROS 2 Jazzy (명령의 `humble` → `jazzy`) |
| 에셋 경로를 찾아 방 · 로봇 넣기 | `Create > Environments > Simple Room`, `Create > Robots > Nova Carter with Sensors` |
| `sudo apt install ros-humble-teleop-twist-keyboard` | Jazzy desktop 에 포함 (없으면 `ros-jazzy-teleop-twist-keyboard`) |
