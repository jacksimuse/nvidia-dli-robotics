# 🐳 Docker · NITROS · rosbag 영상 분할 — 용어·기술 정리

[← 용어집 목차](README.md) · [ROS 2 · 로봇 용어](ros2-robotics.md) · [Day 06 노트](../02-sil-hil/day06-isaac-ros-segmentation/README.md) · **[🧪 실험실 열기](https://jacksimuse.github.io/nvidia-dli-robotics/glossary/lab/docker-nitros.html)**

> **한 문장 요약** — 이 실습은 **"녹화 데이터로 개발·검증한 GPU 인식 파이프라인을, 입력만 실제 카메라로 바꿔 로봇에 올리는"** 현업 흐름을 작게 줄여서 경험하는 것이다.
> Docker는 환경을, rosbag은 입력을, NITROS는 속도를, U-Net 분할은 "무엇을 보는가"를 맡는다.

```mermaid
flowchart LR
    subgraph DOCKER["🐳 Docker 컨테이너 (Isaac ROS 개발 환경)"]
        BAG["🎞️ rosbag 재생<br/>/image_rect"] --> ENC["전처리<br/>크기조정·정규화"]
        ENC ==>|"NITROS<br/>GPU 그대로"| UNET["U-Net 추론<br/>TensorRT"]
        UNET ==>|"NITROS"| DEC["후처리<br/>디코더"]
        DEC -->|"일반 ROS 메시지로 변환<br/>(경계에서만)"| MC["mask_counter.py<br/>사람 비율·지연·Hz"]
    end
```

---

## 1. 용어 표

### 1-1. Docker

| 용어 | 뜻 | 비유 · 예 |
|---|---|---|
| **Docker** | 프로그램과 실행 환경(OS 라이브러리·의존성)을 통째로 묶어 어디서나 똑같이 실행하는 도구 | 이삿짐 컨테이너 |
| **이미지** (Image) | 읽기 전용 템플릿. OS · 라이브러리 · 코드 포함 | 붕어빵 틀 · `ubuntu:22.04` |
| **컨테이너** (Container) | 이미지를 실행한 것. 하나의 이미지로 여러 개 만들 수 있음 | 붕어빵 |
| **Dockerfile** | 이미지를 만드는 순서를 적은 파일 | 레시피 |
| 레지스트리 (Registry) | 이미지를 올리고 받는 저장소 | Docker Hub · NVIDIA NGC(`nvcr.io`) |
| 태그 (Tag) | 이미지 버전 이름 | `ubuntu:22.04` 의 `22.04` |
| 볼륨 · 바인드 마운트 (Volume · Bind mount) | 컨테이너 밖에 남는 저장소 · 호스트 폴더 연결 | `-v ~/nvidia_dli/isaac_ros-dev:/workspaces/isaac_ros-dev` |
| 레이어 (Layer) | Dockerfile 한 줄마다 쌓이는 이미지 층. 바뀐 층만 다시 빌드 | 빌드 캐시 |
| 호스트 (Host) | 컨테이너를 실행하는 실제 PC | 내 우분투 PC |
| **NVIDIA Container Toolkit** | 컨테이너 안에서 GPU를 쓰게 해 주는 런타임 (`nvidia` 런타임) | `--gpus all` |
| VM (Virtual Machine, 가상머신) | OS를 통째로 하나 더 띄움 → 무겁다. Docker는 **호스트 커널을 함께 써서** 가볍다 | GB 단위 · 분 단위 vs MB~GB · 초 단위 |

### 1-2. Isaac ROS · 인식

| 용어 | 뜻 | 이 실습에서 |
|---|---|---|
| **Isaac ROS** | NVIDIA GPU로 가속한 ROS 2 패키지 모음 | `isaac_ros_unet` |
| **NITROS** (NVIDIA Isaac Transport for ROS) | Isaac ROS 노드끼리 **GPU 메모리를 복사 없이** 넘기는 전송 방식 | 전처리 → U-Net → 디코더 |
| 타입 적응 (Type Adaptation) | ROS 메시지 대신 GPU 친화 형식을 직접 주고받는 ROS 2 기능 (REP-2007) | NITROS의 기반 |
| 타입 협상 (Type Negotiation) | 연결된 노드끼리 "둘 다 GPU 형식 가능?"을 맞춰 가장 빠른 형식을 고름 (REP-2009) | 일반 노드가 붙으면 그 경계만 변환 |
| 제로 카피 (Zero-copy) | 데이터를 복사하지 않고 메모리 위치(포인터)만 넘김 | 같은 프로세스의 컴포넌트끼리 |
| 컴포넌트 컨테이너 (Component Container) | 여러 노드를 **한 프로세스**에 올리는 ROS 2 실행 단위 | `component_container_mt` |
| 직렬화 (Serialization) | 메시지를 바이트 줄로 펴서 보내기 좋게 만드는 과정 | 일반 ROS 2 통신에서 매번 발생 |
| **TensorRT** | NVIDIA 추론 가속기. ONNX → **이 GPU 전용** 엔진 `model.plan` | 다른 PC 엔진 복사 금지 |
| 시맨틱 분할 (Semantic Segmentation) | 픽셀마다 클래스 번호를 매김 | 사람 = 1, 배경 = 0 |
| **U-Net** | 인코더(줄이기) + 디코더(키우기) + 스킵 연결 구조의 분할 신경망 | PeopleSemSegNet |
| 마스크 (Mask) | 분할 결과 이미지. 각 픽셀 값이 클래스 번호 | `/unet/raw_segmentation_mask` |
| **rosbag** | ROS 토픽을 시간 정보와 함께 녹화·재생하는 기능 | `quickstart.bag` (`/image_rect`, `/camera_info_rect`) |
| sim time (`use_sim_time`) | 벽시계 대신 `/clock` 토픽의 시간을 쓰라는 파라미터 | `ros2 bag play --clock` 과 짝 |
| 지연 (Latency, delay) | 카메라가 찍은 시각부터 결과를 받은 시각까지 | 강사 PC 67 ms |
| 처리율 (Throughput, rate) | 1초에 처리한 프레임 수 (Hz) | 강사 PC 17~20 Hz |

---

## 2. Docker — 왜, 어떻게

### 2-1. 의미부터

1. 로봇 소프트웨어는 **버전 조합**에 민감하다. Isaac ROS는 ROS 2 · CUDA · TensorRT · VPI(Vision Programming Interface) 버전이 정확히 맞아야 돈다.
2. 사람마다 직접 설치하면 "제 PC에서는 되는데요?" 문제가 생긴다.
3. 그래서 **검증된 환경 자체를 이미지로 배포**하고, 각자 그 이미지로 컨테이너를 띄운다.
4. 같은 이미지를 Jetson(로봇 보드)에서도 거의 그대로 쓴다 → 개발 PC와 로봇의 환경 차이가 줄어든다.

### 2-2. 핵심 명령어

```bash
# 이미지
docker pull ubuntu:22.04            # 받기 (이름:태그)
docker images                       # 목록
docker rmi ubuntu:22.04             # 삭제

# 컨테이너
docker run -it --rm ubuntu:22.04 bash          # 들어가서 bash, 나오면 자동 삭제
docker run -d --name web -p 8080:80 nginx      # 백그라운드 + 포트 연결
docker ps / docker ps -a                       # 실행 중 / 전부
docker exec -it web bash                       # 실행 중인 컨테이너에 터미널 하나 더
docker logs -f web                             # 로그
docker stop web && docker rm web               # 정지 · 삭제
docker system prune                            # 안 쓰는 것 정리

# GPU 확인 (NVIDIA Container Toolkit 필요)
docker run --rm --gpus all nvidia/cuda:12.4.1-base-ubuntu22.04 nvidia-smi
```

| 옵션 | 의미 |
|---|---|
| `-it` | 대화형 터미널 연결 |
| `--rm` | 종료하면 컨테이너 삭제 → **안에서 설치한 것도 사라짐** |
| `-d` | 백그라운드 |
| `-p 호스트:컨테이너` | 포트 연결 |
| `-v 호스트경로:컨테이너경로` | 폴더 연결 (작업물 보존) |
| `-e KEY=VALUE` | 환경 변수 |
| `--gpus all` | GPU 사용 |

### 2-3. 헷갈리는 곳 — 콜론 앞뒤 순서

`-p` 와 `-v` 는 둘 다 **`바깥(호스트):안(컨테이너)`** 순서다.

- 왜? 명령을 치는 사람은 호스트에 있으니 "내 쪽 → 저쪽"으로 읽도록 통일했다.
- `-p 8080:80` → 브라우저(호스트)에서 `localhost:8080` 으로 접속하면 컨테이너의 80번으로 들어간다.
- 반대로 `-p 80:8080` 이라고 쓰면 컨테이너 안에 8080에서 기다리는 프로그램이 없어서 연결이 안 된다.
- `-v ~/nvidia_dli/isaac_ros-dev:/workspaces/isaac_ros-dev` → 호스트 폴더가 컨테이너 안에서는 `/workspaces/isaac_ros-dev` 로 보인다. 그래서 `mask_counter.py` 를 호스트에서 고쳐도 컨테이너에서 바로 실행된다.

### 2-4. 헷갈리는 곳 — 이미지 vs 컨테이너, 그리고 `--rm`

1. `docker run` 은 **이미지 → 새 컨테이너**를 만든다. 이미지는 바뀌지 않는다.
2. 컨테이너 안에서 `apt install` 하면 **그 컨테이너**에만 생긴다.
3. Isaac ROS 개발 컨테이너는 `--rm` 으로 뜬다 → 첫 터미널을 닫으면 삭제 → 다음에 들어오면 apt 설치를 다시 해야 한다 (Day 06 함정).
4. 해결책은 둘 중 하나다. ① 설치를 스크립트로 만들어 들어올 때마다 실행하기 ② Dockerfile에 넣어 **이미지 자체**를 새로 만들기 (현업 방식).

---

## 3. 영상 분할(Segmentation) — 왜 하나

### 3-1. 의미

| 방식 | 출력 | 로봇이 아는 것 | 한계 |
|---|---|---|---|
| 분류 (Classification) | 사진 1장 → 라벨 1개 | "사람이 있다" | 어디에 있는지 모름 |
| 검출 (Detection) | 물체마다 상자 | "대략 여기" | 상자 안에 배경이 섞임 |
| **분할 (Segmentation)** | **픽셀마다** 라벨 | "정확히 이 픽셀들" | 계산량 큼 → GPU 필요 |

### 3-2. 계산량을 숫자로 확인하기

이 실습의 마스크는 $960 \times 544$ 이다.

1. 분류는 이미지 1장에 답이 **1개**다.
2. 분할은 픽셀마다 답이 하나씩 필요하다.

$$
960 \times 544 = 522{,}240 \text{ 개}
$$

3. 즉 분할은 한 장에 **약 52만 번 판단**을 내려야 하고, 이걸 1초에 20장 반복한다.

$$
522{,}240 \times 20 = 10{,}444{,}800 \text{ 픽셀/초}
$$

4. 그래서 GPU(TensorRT)와, GPU 안에서 데이터를 옮기지 않는 NITROS가 필요해진다.

### 3-3. `mask_counter.py` 의 사람 비율

$$
\text{person} = \frac{\text{값이 1인 픽셀 수}}{\text{전체 픽셀 수}}
$$

예: 사람 픽셀이 $24{,}023$ 개라면

$$
\frac{24{,}023}{522{,}240} = 0.04600 \;\Rightarrow\; 4.6\%
$$

→ Day 06 확장 실습 로그의 `person=4.6%` 가 이 계산이다.

> [!WARNING]
> **비율 ≠ 사람 수** — 시맨틱 분할은 같은 클래스를 모두 1로 칠한다. 겹친 두 사람은 한 덩어리로 보인다. 가까움(위험도)은 비율로, 혼잡도(몇 명)는 연결 성분으로 센다 (→ Day 06 확장 실습).

### 3-4. 로봇에서 어디에 쓰나

- **Nav2 (ROS 2 내비게이션):** 사람 픽셀을 코스트맵(costmap)에 넣어 사람을 피해 경로를 계획한다.
- **안전 감속:** 사람 비율이 크면 `/cmd_vel` 속도를 줄인다 (Day 06 `safety_speed_node.py`).
- **MoveIt 2 (로봇팔):** 물체 윤곽을 분할해 잡을 위치를 정하고, 작업 공간에 사람이 들어오면 팔을 멈춘다.
- **주행 가능 영역:** 바닥과 장애물을 픽셀 단위로 구분한다.

---

## 4. rosbag — 왜 녹화 영상으로 하나

1. **재현성** — 매번 같은 입력이 들어온다. 설정을 바꿨을 때 "좋아졌다"를 공정하게 비교할 수 있다.
2. **장비 불필요** — 카메라·로봇 없이 개발한다. 수강생 모두 같은 데이터를 쓴다.
3. **디버깅** — 문제 장면을 `ros2 bag play -l` 로 반복 재생한다.
4. **SIL(Software-in-the-Loop) 순서** — rosbag으로 소프트웨어만 먼저 검증 → Isaac Sim 카메라 → 실제 카메라. **노드는 그대로 두고 입력만 바꿔 끼운다.**

```bash
ros2 bag info quickstart.bag          # 토픽 · 메시지 수 · 길이
ros2 bag play -l --clock quickstart.bag   # 반복 재생 + /clock 발행
```

---

## 5. NITROS — 왜 필요한가 (핵심)

### 5-1. 문제 정의

일반 ROS 2에서 노드 A(GPU) → 노드 B(GPU)로 영상을 넘기면 한 번 건널 때마다 이런 일이 생긴다.

```
A의 GPU ─(①GPU→CPU 복사)→ CPU ─(②직렬화)→ DDS ─(③역직렬화)→ CPU ─(④CPU→GPU 복사)→ B의 GPU
```

NITROS로 연결하면 같은 프로세스 안에서는 **GPU 메모리 위치만 넘긴다** → ①~④가 사라진다.

### 5-2. 한 프레임의 크기 (단계별)

입력 영상: 가로 $W = 960$, 세로 $H = 544$, 채널 $C = 3$ (RGB), 채널당 1바이트.

$$
B = W \times H \times C = 960 \times 544 \times 3
$$

$$
960 \times 544 = 522{,}240
$$

$$
522{,}240 \times 3 = 1{,}566{,}720 \text{ 바이트} \approx 1.57 \text{ MB}
$$

### 5-3. 방법 ① — 프레임당 시간으로 계산

**가정** (실제 측정값이 아니라 대략적인 모형이다. 실험실에서 바꿔 볼 수 있다):

- GPU↔CPU 전송(PCIe) 실효 대역폭 $P = 12$ GB/s
- CPU 메모리 복사 실효 대역폭 $M = 5$ GB/s, 건널 때마다 CPU 복사 $k = 2$ 번 (직렬화 + 역직렬화)
- 건너는 횟수 $h = 3$ (예: 재생기 → 전처리 → U-Net → 디코더 사이의 3번)

**(a) GPU→CPU 한 번**

$$
t_{D2H} = \frac{B}{P} = \frac{1{,}566{,}720}{12 \times 10^9} \text{ s} = 1.3056 \times 10^{-4} \text{ s} = 0.1306 \text{ ms}
$$

**(b) CPU→GPU 한 번** — 크기가 같으니 $t_{H2D} = 0.1306$ ms

**(c) CPU 복사 $k=2$ 번**

$$
t_{CPU} = \frac{k \cdot B}{M} = \frac{2 \times 1{,}566{,}720}{5 \times 10^9} = \frac{3{,}133{,}440}{5 \times 10^9} = 6.267 \times 10^{-4} \text{ s} = 0.6267 \text{ ms}
$$

**(d) 한 번 건널 때**

$$
t_{hop} = t_{D2H} + t_{H2D} + t_{CPU} = 0.1306 + 0.1306 + 0.6267 = 0.8878 \text{ ms}
$$

**(e) 한 프레임 전체** ($h = 3$)

$$
t_{frame} = h \times t_{hop} = 3 \times 0.8878 = 2.663 \text{ ms}
$$

**(f) NITROS** — 같은 프로세스 안에서는 포인터만 넘기므로 $t_{frame} \approx 0$ ms.

### 5-4. 방법 ② — 초당 데이터량으로 계산 (같은 결과 확인)

1. 한 번 건널 때 움직이는 바이트: PCIe 2번 + CPU 2번

$$
\text{PCIe 바이트/초} = 2B \times h \times f = 2 \times 1{,}566{,}720 \times 3 \times 20 = 188{,}006{,}400 \text{ B/s}
$$

$$
\text{CPU 바이트/초} = kB \times h \times f = 2 \times 1{,}566{,}720 \times 3 \times 20 = 188{,}006{,}400 \text{ B/s}
$$

2. 각 대역폭으로 나누면 "1초 중 복사에 쓰인 시간"이 나온다.

$$
\frac{188{,}006{,}400}{12 \times 10^9} + \frac{188{,}006{,}400}{5 \times 10^9} = 0.015667 + 0.037601 = 0.053268 \text{ s/s}
$$

3. 1초에 $f = 20$ 프레임이므로 프레임당 시간은

$$
\frac{0.053268 \text{ s}}{20} = 0.0026634 \text{ s} = 2.663 \text{ ms}
$$

→ **방법 ①과 같은 2.663 ms**. 그리고 0.053 s/s = **5.3%** 의 시간을 복사만 하는 데 쓴다는 뜻이다.

### 5-5. 해상도를 올리면 — 4K 30 Hz

$W=3840,\ H=2160,\ C=3,\ f=30$:

$$
B = 3840 \times 2160 \times 3 = 8{,}294{,}400 \times 3 = 24{,}883{,}200 \text{ B} \approx 24.9 \text{ MB}
$$

$$
t_{hop} = 2 \times \frac{24{,}883{,}200}{12 \times 10^9} + \frac{2 \times 24{,}883{,}200}{5 \times 10^9} = 2 \times 2.0736 + 9.9533 = 14.1005 \text{ ms}
$$

$$
t_{frame} = 3 \times 14.1005 = 42.30 \text{ ms}
$$

30 Hz라면 한 프레임에 주어진 시간은 $1000 / 30 = 33.33$ ms다.

$$
42.30 \text{ ms} > 33.33 \text{ ms}
$$

→ **추론을 하기도 전에 복사만으로 시간 예산을 넘는다** (바쁜 비율 $42.30 \times 30 / 1000 = 126.9\%$). 고해상도·다중 카메라 로봇에서 NITROS가 필수인 이유다.

> [!NOTE]
> 960 × 544 에서는 2.7 ms로 작아 보인다. 하지만 **카메라 수 × 해상도 × 주기 × 노드 수**에 비례해 커지고, 그동안 CPU도 붙잡힌다. 위 대역폭 값은 가정이라 실제 PC마다 다르다. 측정은 Isaac ROS Benchmark나 `ros2 topic delay` 로 한다.

### 5-6. 헷갈리는 곳 — "일반 노드를 붙이면 NITROS가 깨지나?"

- 아니다. **타입 협상** 덕분에 NITROS 노드끼리는 GPU 형식으로 주고받는다. 일반 노드(`mask_counter.py`)가 구독한 **그 경계에서만** 일반 `sensor_msgs/Image` 로 변환한다.
- 다만 제로 카피는 **같은 프로세스(컴포넌트 컨테이너)** 안일 때 가장 효과가 크다. 그래서 Isaac ROS launch는 노드들을 `component_container_mt` 하나에 올린다.
- 강제 종료 뒤 남은 `component_container_mt` 때문에 노드 이름이 겹치는 함정도 여기서 나온다 (Day 06).

---

## 6. 지연·처리율 재기 — `mask_counter.py`

### 6-1. 지연 (delay)

$$
\text{delay} = t_{now} - t_{stamp}
$$

- $t_{stamp}$: 메시지 헤더의 시각 = **카메라가 찍은 때** (rosbag 이면 녹화 당시 시각)
- $t_{now}$: 노드가 마스크를 받은 때 (`self.get_clock().now()`)

숫자 예: $t_{stamp} = 100.000$ s, $t_{now} = 100.067$ s

$$
100.067 - 100.000 = 0.067 \text{ s} = 67 \text{ ms}
$$

코드에서는 나노초 정수로 계산한다.

$$
t_{stamp} = \text{sec} \times 10^9 + \text{nanosec} = 100 \times 10^9 + 0 = 100{,}000{,}000{,}000 \text{ ns}
$$

$$
\text{delay\_ms} = \frac{100{,}067{,}000{,}000 - 100{,}000{,}000{,}000}{10^6} = \frac{67{,}000{,}000}{10^6} = 67 \text{ ms}
$$

### 6-2. 헷갈리는 곳 — 지연이 몇 년으로 나오거나 음수일 때

- **순서**: 반드시 `지금 − 찍은 때` 다. 뒤집으면 음수가 나온다.
- **시계 기준**: rosbag의 stamp는 **녹화 당시 시각**(예: 몇 달 전)이다. 노드가 벽시계를 쓰면

$$
\text{delay} = (\text{오늘 시각}) - (\text{녹화 시각}) \approx \text{몇 달}
$$

  → 엉뚱한 값이 나온다.
- 해결: `ros2 bag play --clock` 으로 `/clock` 을 재생하고 노드에 `-p use_sim_time:=true` 를 준다. 그러면 $t_{now}$ 도 녹화 시간 축 위에서 흐른다.

### 6-3. 처리율 (rate)

$$
\text{rate} = \frac{\text{받은 마스크 수}}{\text{경과 시간}}
$$

예: 10초 동안 180장 → $180 / 10 = 18$ Hz (강사 PC 17~20 Hz 범위).

### 6-4. 다른 방법으로 확인 — ROS 2 명령

```bash
ros2 topic hz /unet/raw_segmentation_mask      # 처리율
ros2 topic delay /unet/raw_segmentation_mask   # 헤더 stamp 기준 지연
```

두 값이 `mask_counter.py` 와 비슷하면 측정 코드가 맞다는 뜻이다.

### 6-5. 지연 vs 처리율 — 다른 개념

- 처리율이 20 Hz면 **새 결과가** 50 ms마다 나온다.
- 지연이 67 ms면 **각 결과가** 67 ms 전의 세상이다.
- 파이프라인은 여러 프레임을 동시에 처리하므로(앞 프레임 추론 중에 다음 프레임 전처리) **지연 > 주기** 가 가능하다.
- 로봇이 0.5 m/s로 가면 67 ms 동안 $0.5 \times 0.067 = 0.0335$ m ≈ **3.4 cm** 를 "못 본 채" 움직인다 → 안전 거리 설계에 들어간다.

---

## 7. 정리

| 요소 | 역할 | 실제 로봇에서는 |
|---|---|---|
| Docker | 복잡한 GPU·ROS 환경을 통째로 배포 | 같은 이미지를 Jetson에 |
| rosbag | 재현 가능한 입력 | 실제 카메라 드라이버로 교체 |
| U-Net 분할 | 픽셀 단위로 사람 인식 | 회피 · 감속 · 피킹 |
| NITROS | GPU 복사 제거 → 실시간 | 그대로 사용 |
| `mask_counter.py` | 지연·처리율로 실시간성 검증 | 안전 거리 · 모니터링 (`/diagnostics`) |

---

## 8. 이해도 확인

**Q1.** `docker run -v /data:/workspace img` 에서 컨테이너 안의 경로는?

<details><summary>정답</summary>

`/workspace`. 순서는 `호스트:컨테이너` 이고, 호스트의 `/data` 가 컨테이너 안에서 `/workspace` 로 보인다.
</details>

**Q2.** Isaac ROS 컨테이너에서 `apt install` 한 패키지가 다음 날 사라졌다. 이유와 해결책 두 가지는?

<details><summary>정답</summary>

`--rm` 으로 떠서 종료하면 컨테이너가 삭제되기 때문이다. 이미지는 그대로다. 해결책은 ① 설치 스크립트를 만들어 들어올 때마다 실행하기 ② Dockerfile에 넣어 이미지를 새로 빌드하기.
</details>

**Q3.** 1280 × 720 RGB 영상, 30 Hz, 건너는 횟수 2번일 때 일반 ROS 2의 복사 시간은? (P = 12 GB/s, M = 5 GB/s, k = 2)

<details><summary>정답</summary>

$B = 1280 \times 720 \times 3 = 921{,}600 \times 3 = 2{,}764{,}800$ B

$t_{hop} = 2 \times \frac{2{,}764{,}800}{12 \times 10^9} + \frac{2 \times 2{,}764{,}800}{5 \times 10^9} = 2 \times 0.2304 + 1.1059 = 1.5667$ ms

$t_{frame} = 2 \times 1.5667 = 3.133$ ms (예산 33.33 ms의 약 9.4%)

실험실에서 슬라이더를 1280 · 720 · 30 · 2 로 맞추면 같은 값이 나온다.
</details>

**Q4.** rosbag을 재생하며 `mask_counter.py` 를 벽시계로 돌렸더니 delay가 수십억 ms로 나왔다. 왜인가?

<details><summary>정답</summary>

stamp는 녹화 당시 시각이고 now는 오늘 시각이라 그 차이(몇 달)가 찍힌 것이다. `ros2 bag play --clock` + `use_sim_time:=true` 로 같은 시간 축을 쓰게 한다.
</details>

**Q5.** 사람 비율이 4.6%인데 실제로는 두 명이 겹쳐 서 있다. 비율만으로 "1명"이라고 판단하면 왜 안 되나?

<details><summary>정답</summary>

시맨틱 분할은 같은 클래스를 모두 1로 칠해 사람끼리 구분하지 않는다. 겹치면 한 덩어리가 된다. 사람 수가 필요하면 연결 성분을 세거나, 개체마다 구분하는 인스턴스 분할(Instance Segmentation)을 쓴다.
</details>

---

## 9. 다음 주제

- **Dockerfile로 Isaac ROS 개발 이미지 확장하기** — apt 설치를 이미지에 넣어 `--rm` 문제 없애기
- **Isaac ROS Benchmark** — NITROS 있음/없음의 지연·처리율을 실제로 측정
- **인스턴스 분할 vs 시맨틱 분할** — 사람 수를 정확히 세기
- **HIL(Hardware-in-the-Loop)** — 같은 파이프라인을 두 PC·Jetson으로 나누기 (Day 07)
