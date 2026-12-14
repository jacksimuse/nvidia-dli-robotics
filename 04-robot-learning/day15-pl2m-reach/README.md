# Day 15 · PL-2M 팔 Reach — 내 로봇을 Manager-Based task 에 넣는다

[← Day 14](../day14-sim-to-real/README.md) · [DLI 4 모듈](../README.md) · [Day 16 →](../../05-digital-twin/day16-openusd-booth/README.md) · [전체 로드맵](../../README.md)

> 공식 과정: STEP 4 · 4-1 PL-2M 과 준비 · 4-2 TF 와 URDF · 4-3 PL-2M 을 Isaac Sim 으로 · 4-4 drive 값 강성 · 감쇠 · 중력 · 4-5 Reach task 읽기 (Manager-Based) · 4-6 방향 보상을 빼면 · 4-7 로봇을 PL-2M 으로 바꾸기 · 4-8 목표 범위 · 학습 · 평가 · 4-9 MoveIt 과 견주기
> **오늘의 질문** — 이미 있는 Reach task 에 다른 회사의 로봇(PL-2M, 관절 20개)을 넣으려면 무엇을 바꿔야 하고, 무엇은 그대로 둬도 될까? 그리고 "목표를 어디에 낼지"는 누가 정해야 할까?

## 한눈에

<div class="grid cards" markdown>

-   **방향 보상 0 → 방향 오차 14° → 64° ✅**

    OpenArm Reach 에서 방향 항 가중치만 0 으로 → 자리 오차는 14.9 → 3.9 mm 로 좋아지고 방향은 맞추려 하지 않음 (강의 1.07 cm · 14.5° → 64°)

-   **넓은 상자 → 자리 오차 24 → 85 mm ✅**

    PL-2M 의 목표 상자를 닿는 범위로 고친 학습과 어림으로 넓게 잡은 학습 — 닿지 않는 목표는 학습으로 못 고친다

-   **kp 500 · kv 35 · 0.5 s 에 32.7° ✅**

    원본(MuJoCo) 값으로 바꾼 팔은 Importer 기본값(76.1°)보다 빨리 따라감 · 남는 0.8° 는 팔의 무게 (중력을 끄면 0.3°)

</div>

![Reach 학습 4번 — 마지막 반복의 손 오차](assets/reach_errors.svg)

> [!WARNING]
> **오늘의 함정** — 로봇을 바꾸면 **이름**과 **범위**부터 다시 재야 한다. URDF 의 손 링크(`openarm_left_hand`)는 Isaac Lab 이 변환하며 `openarm_left_link7` 에 합쳐져 그 이름으로는 오류가 났다. 그리고 OpenArm 용 목표 상자를 PL-2M 에 그대로(또는 어림으로 넓혀) 쓰면 일부 목표가 **팔이 닿지 않는 곳**에 나온다 — 그 오차는 보상이나 반복 수를 바꿔도 줄지 않는다. 먼저 `reach_samples.py` 로 닿는 범위를 재고 상자를 그 안에 둔다.

## 한 장 요약

```mermaid
flowchart LR
    URDF["pl2m.urdf<br/>xacro · ros2_control:=false<br/>링크 47 · 관절 46 (움직이는 20)"] --> USD["Isaac Sim 가져오기<br/>강체 33 · 90.2 kg<br/>바퀴만 Velocity"]
    USD --> DRV["actuator<br/>팔 kp 500 · kv 35<br/>그리퍼 1800 · 15"]
    DRV --> CFG["Pl2mReachEnvCfg<br/>ReachEnvCfg 를 상속<br/>robot · HAND · 왼팔 7관절"]
    REACH["Isaac Lab Reach task<br/>Commands · Actions · Obs 28<br/>Rewards 5 · Curriculum"] --> CFG
    SAMP["reach_samples.py<br/>관절 무작위 4096 자세<br/>→ 닿는 상자 · 시작 자세"] --> CFG
    CFG --> TRAIN["rsl_rl PPO 1000회<br/>4096대"]
    TRAIN --> EVAL["play.py<br/>목표 바뀌기 직전 오차<br/>256대 × 3"]
```

## 핵심 개념과 원리

### 1. TF 와 URDF — 좌표계 tree 를 파일 하나에

- **TF** 는 부모와 자식 좌표계 한 쌍의 관계(자리 + 방향)다. ROS 2 에서는 `/tf` · `/tf_static` 토픽으로 흐른다.
- 좌표계마다 부모가 하나뿐이라 **tree** 가 되고, 아무도 직접 낸 적 없는 두 좌표계 사이도 길을 따라 곱해서 계산된다 (`world → child_frame → tool_frame`).
- 부모를 90° 돌리면 자식이 따라 돈다 = 로봇팔 관절 하나가 TF 하나.
- **URDF** 는 이 tree 를 `<link>` · `<joint>` 로 적은 파일이다. `robot_state_publisher` 가 URDF + `/joint_states` → 모든 TF 를 낸다.
- PL-2M: 좌표계 47개 · 관절 46개 = 고정 26 + 움직이는 20 (바퀴 2 + 팔 7×2 + 손가락 2×2).
- URDF 에는 질량 · 관성도 들어 있다 (예: `openarm_left_link4` 0.63 kg). RViz2 는 안 쓰지만 Isaac Sim 은 이 값으로 물리를 계산한다.

> 면접 질문 "FK 를 설명하라"의 답이 여기 있다 — 관절 각도가 바뀌면 TF 가 바뀌고, 베이스에서 손까지 동차 변환 행렬을 차례로 곱한 것이 순기구학(FK)이다. 4-2 에서는 `ros2 run tf2_ros tf2_echo` 로 손목 끝의 자리를 슬라이더 전 · 후로 찍어 이것을 본다.

### 2. actuator — 강성과 감쇠

Position drive 의 토크는 PD 식이다.

$$\tau = k_p\,(q_{\text{target}} - q) - k_d\,\dot q \quad (\text{한계 } \tau_{\max})$$

| 대상 | Importer 기본 | 원본 (MuJoCo) 값 | 비고 |
|---|---|---|---|
| 팔 14관절 | `compute_natural_stiffness` 로 계산 | **kp 500 · kv 35** | USD 는 도(°) 기준 → `500 · π/180` 로 넣음 · Isaac Lab 설정에는 500 · 35 그대로 |
| 그리퍼 | — | kp 1800 · kv 15 | 0.25 s 안에 목표 |
| 바퀴 | 3 s 동안 0.00 m | 속도 게인 **100** (원본 10) | 10 은 회전이 5 % 느렸음 · 마찰 · 관성도 함께 정해야 감 |

- URDF 에는 drive 세기가 없다 → Importer 가 임시로 정한 값이다. `natural_frequency` 줄을 빠뜨리면 모든 관절이 625 로 들어온다.
- 값을 옮길 때는 **하나씩 재 본다** (Day 14 의 스텝 응답과 같은 태도).

![PL-2M 팔 계단 응답](assets/arm_step_error.svg)

### 3. 중력 — 강성만으로는 처짐이 0 이 안 된다

- PD 만 쓰면 정상 상태에서 $k_p \cdot e = \tau_{\text{gravity}}$ 이므로 오차 $e$ 가 남는다 (원본 값 0.8°, 중력 끔 0.3°).
- 게인을 4배로 올리면 줄지만 없어지지는 않는다.
- **중력 보상**: 자세마다 필요한 토크를 물리 스텝마다 읽어 더한다 (`needed[:, shift + dofs]`). PL-2M 은 바닥에 고정되지 않아 앞에 **root 6칸**이 붙으므로 6칸을 건너뛰어야 한다.
- 중력을 **끄는 것**은 보상이 아니다 — 팔의 무게 자체가 사라진다.

### 4. Manager-Based Reach task — 항을 나열만 한다

| Cfg | 내용 |
|---|---|
| Commands | 목표 자세를 로봇 기준 **상자**에서 뽑음 (자리 + roll · pitch · yaw) · 에피소드 하나에 목표 세 번 |
| Actions | 관절 목표 각도 = 시작 자세 + 행동 × 배율 (토크가 아님 → actuator 가 토크를 만듦) |
| Observations | **28개** — 관절 자리 · 속도 (시작 자세 기준) · 목표 · 직전 행동 · 손의 자리는 없음 |
| Rewards | ① 자리 거리 · ② 가까이 (tanh) · ③ 방향 · ④ 행동 변화 · ⑤ 관절 속도 벌점 |
| Curriculum | ④ ⑤ 벌점 가중치가 학습 도중 커짐 — 먼저 가는 법, 나중에 부드럽게 |
| Terminations · Events | 시간 끝 · 리셋 때 관절 흔들기 (domain randomization 도 여기에 항으로) |

- Direct 방식(진자)은 `_get_rewards()` 안에 식을 적었다. Manager-Based 는 **항마다 이름**이 있어 상속한 뒤 골라서 바꿀 수 있다.
- 명령줄에서도 바꿀 수 있다 (hydra): `env.rewards.end_effector_orientation_tracking.weight=0.0`.
- 로봇을 바꾼다 = 로봇 설정의 세 부분(`spawn` · `init_state` · `actuators`) + task 의 MISSING 칸(손 이름) 을 바꾼다.

### 5. 목표 상자와 시작 자세는 재서 정한다

- `reach_samples.py`: 정책 없이 왼팔 7관절을 한계 안에서 무작위로 놓고 (4096 자세) 끝 링크의 자리를 모은다.
- 어림 상자(`WIDE_BOX`)는 앞 · 안쪽 · 아래가 닿는 곳 밖 → 가장 먼 모서리에서 표본까지 **10.9 cm**, 고친 상자(`TARGET_BOX`)는 **2.2 cm** (강의 값).
- 운반 자세는 6번 관절(±45°)이 이미 한계에 닿아 있다 → 행동이 "시작 자세 + Δ" 이므로 한쪽으로 못 움직인다. 그래서 한계에서 먼 `START = [0.60, -2.20, -0.03, 2.02, 0.59, -0.48, 0.84]` 를 골랐다.
- 방향 범위도 OpenArm 의 ±30° · ±20° 대신 roll ±15° · yaw ±10° 로 좁혔다.

### 6. 학습한 정책 vs MoveIt

| | MoveIt (계획) | RL 정책 (학습) |
|---|---|---|
| 하는 일 | 목표만 주면 충돌 없는 길을 찾고 시간을 입힘 | 스텝마다 다음 행동 하나 — "길"이 없음 |
| 장애물 | 누군가 알려 줘야 함 (모르면 부딪혀도 "성공") | 관측에 없으니 피하지 못함 |
| 정확도 | 중력 보상이 있어 1.6 mm (강의) | actuator · 중력까지 든 팔로 학습 · mm 단위 |

- 도구를 고르기 전에 **task 에 무엇이 있는지**(장애물 · 접촉 · 반복성)부터 본다.

## 수업 흐름 · 실습 체크리스트

| 단원 | 목표 | 핵심 확인 결과 | 상태 |
|---|---|---|:---:|
| **4-1** | 묶음 풀기 · `prepare_pl2m.sh` 로 URDF 만들기 | `work/pl2m/pl2m.urdf` | ✅ |
| **4-2 TF · URDF** | `static_transform_publisher` · RViz2 · `view_frames` · PL-2M 슬라이더 | TF 46 = 고정 26 + 움직이는 20 (강의 값 · 내 실행 기록은 남기지 않음) | ✅ |
| **4-3 가져오기** | 창 · 코드로 URDF → USD · 팔꿈치 90° | 강체 33 · 90.2 kg · `pl2m_scene.usd` | ✅ |
| **4-4 drive** | 팔 계단 응답 · 부스 시연 · 중력 보상 | 0.5 s 에 32.7° (기본 76.1°) · 남는 0.8° | ✅ |
| **4-5 Reach 읽기** | Cfg 여덟 개 · `mdp/rewards.py` · 로봇 설정 | 개념 4 정리 | ✅ |
| **4-6 OpenArm 학습** | 그대로 · 방향 가중치 0 | 14.9 mm · 14.4° → 3.9 mm · 64.4° | ✅ |
| **4-7 로봇 바꾸기** | `pl2m_reach_env.py` 읽기 · 손 이름 | `HAND = openarm_left_link7` | ✅ |
| **4-8 범위 · 학습** | `reach_samples.py` · 학습 · `play.py` · `--wide` | 24.1 mm · 7.0° vs 넓은 상자 85.4 mm | ✅ |
| **4-9 MoveIt** | 계획 vs 학습 견주기 (실습 없음) | 개념 6 정리 | ✅ |

## 실습별 실행 결과

### 4-4 팔 계단 응답 (✅ 2026-12-11 직접 실행)

```bash
~/nvidia_dli/isaacsim/python.sh 39_pl2m_drive/pl2m_drive.py --test arms --out work/pl2m/arms_step.json
```

| 설정 | 0.25 s | 0.5 s | 1 s 뒤 남는 오차 |
|---|---:|---:|---:|
| Importer 기본값 | 115.1° | 76.1° | 0.28° |
| 원본 값 kp 500 · kv 35 | 110.2° | **32.7°** | **0.76°** (팔 무게로 처짐) |
| 원본 값 + 팔 중력 끔 | 110.6° | 34.8° | 0.28° (6번 관절 한계 −45° 때문) |

강의 화면의 숫자(32.7° · 76.1° · 0.8°)와 같다.

### 4-6 · 4-8 Reach 학습 네 번 (✅ rsl_rl 1000회 · 4096대)

```bash
./isaaclab.sh -p scripts/reinforcement_learning/rsl_rl/train.py --task Isaac-Reach-OpenArm-v0 --headless \
    env.rewards.end_effector_orientation_tracking.weight=0.0
```

| 학습 (폴더) | 로봇 · 바꾼 것 | 자리 오차 처음 → 마지막 | 방향 오차 처음 → 마지막 | 마지막 Mean reward | 처리량 |
|---|---|---:|---:|---:|---:|
| `15-52-34` | OpenArm 그대로 | 193.5 → **14.9 mm** | 37.2° → **14.4°** | 0.53 | 약 365k 스텝/s |
| `15-58-20` | OpenArm · 방향 가중치 0 | → **3.9 mm** | → **64.4°** | 1.00 | 약 347k |
| `16-07-21` | PL-2M · 고친 상자 | 118.1 → **24.1 mm** | 39.2° → **7.0°** | 0.67 | 약 292k |
| `16-24-04_wide` | PL-2M · 어림 상자 (`--wide`) | 221.1 → **85.4 mm** | 35.1° → 13.9° | −0.12 (최고 0.49) | 약 292k |

- 오차는 **모든 스텝의 평균**이라 목표가 막 바뀐 순간의 큰 오차도 들어 있다. 닿은 뒤의 정확도는 `play.py` 가 목표가 바뀌기 2 스텝 전에 따로 잰다 (강의: 768개 모두 2 cm 안 · 다시 돌리면 12.2 mm · 85 %).
- 방향 보상을 빼자 자리는 더 정확해지고 방향은 버려졌다 — **보상에서 뺀 것은 정책이 맞추려 하지 않는다.** 강의의 64° 와 내 64.4° 가 같다.
- 넓은 상자는 자리 오차가 3.5배 · 보상이 음수로 끝났다. 닿지 않는 목표가 섞이면 학습이 그것을 고치지 못한다.
- PL-2M 은 관절 20개 · 강체 33개를 다 시뮬레이션하므로 팔 하나짜리 OpenArm 보다 처리량이 20 % 쯤 낮다 (강의 4분 31초 vs 6분 30초).

## 막힌 것 · 기억할 것

- **손 이름**: URDF 의 `openarm_left_hand` 는 변환 때 고정 관절이 합쳐져(`merge_fixed_joints`) 사라진다 → `openarm_left_link7`.
- **6번 관절 ±45°**: 운반 자세가 한계에 붙어 있으면 "시작 자세 + Δ" 행동이 한쪽으로 막힌다. 손의 자리만 봐서는 원인을 모르고 **관절 각도를 찍어 보고** 알았다 (강의).
- 같은 설정도 실행마다 4.6 ~ 10.1 mm 로 흔들린다 → 몇 mm 차이로 순서를 말하지 않는다. 한 번에 하나만 바꾼다.

## 해 볼 것

- [x] 4-2 ~ 4-8 실행 · OpenArm 2번 · PL-2M 2번 학습 (✅)
- [ ] `play.py --headless --num_envs 256 --seconds 12` 로 네 정책의 "목표 바뀌기 직전 오차"와 2 cm 안 비율 표 만들기
- [ ] `--carry_start` · `--full_twist` 비교 학습 마저 돌려 강의의 다섯 번 학습 표 채우기
- [ ] seed 를 3개로 바꿔 `16-07-21` 설정을 되풀이 → 실행마다 흔들리는 폭 직접 재기
