# Day 12 · 피지컬 AI 와 Isaac Lab — 다리 로봇을 4096대로 학습시키기

[← Day 11](../../03-sim-interfaces/day11-isaac-manipulation/README.md) · [DLI 4 모듈](../README.md) · [Day 13 →](../day13-pendulum-reward/README.md) · [전체 로드맵](../../README.md)

> 공식 과정: STEP 1 · 1-1 피지컬 AI 는 왜 지금 되는가 · 1-2 Isaac Lab · 1-3 설치 · 1-4/1-5 환경·로봇·센서 둘러보기 · 1-6 다리 로봇 학습 · 1-7 과제를 짜는 두 방식 · 1-8 핑크랩 진자 · 1-9 정리
> **오늘의 질문** — 몇 년 전까지 시뮬레이터에서 배운 걸음은 실물에서 넘어졌다. 지금은 무엇이 달라졌길래 휴머노이드가 강화학습으로 걷는가? 그리고 그 학습은 실제로 어떤 숫자로 진행되는가?

## 한눈에

<div class="grid cards" markdown>

-   **Mean reward 20.74 · 에피소드 963 스텝 ✅**

    ANYmal-C 평지 보행 300회 학습 끝 — 20초(1000 스텝) 중 평균 19.3초를 넘어지지 않고 걸음 (강사 PC 21.24 · 982)

-   **초당 약 6만 스텝 · 학습 491 s ✅**

    4096대를 GPU 하나에서 동시에 — 반복 1회 = 4096 × 24 = 98,304 스텝 (강사 PC 173,860 스텝/s · 174 s)

-   **관측 48 · 행동 12 · 보상 항 11개 ✅**

    정책이 보는 것은 숫자 48개뿐, 내보내는 것은 관절 12개의 목표 각도

</div>

![ANYmal-C 학습 곡선 — 평균 에피소드 길이](assets/anymal_learning_curve.svg)

> [!WARNING]
> **오늘의 함정** — 보상 숫자를 과제끼리 비교하지 않는다. 보상 합의 크기는 "항 × 가중치 × dt" 를 어떻게 짰느냐에 따라 달라진다. Cartpole 을 Direct 방식과 Manager-Based 방식으로 각각 학습하면 보상 크기가 다르게 나오지만, 실제로 잘 버티는지는 **에피소드 길이 · 넘어진 비율**로 봐야 한다. 같은 과제 안에서도 마지막 한 점이 아니라 **곡선 전체의 흐름**으로 판단한다.

## 한 장 요약

```mermaid
flowchart LR
    subgraph WHY["1-1 · 왜 지금은 되는가"]
        QDD["QDD 모터<br/>큰 모터 + 1:6~1:15 감속<br/>→ Gap 자체를 줄임"]
        ACT["Actuator Model · System ID<br/>Domain Randomization<br/>GPU 병렬 시뮬레이션<br/>→ 남은 Gap 을 정책이 견디게"]
    end
    subgraph LAB["1-2 · Isaac Lab 다섯 단계"]
        A["① 에셋<br/>USD · URDF"] --> B["② 설정 Cfg<br/>ANYMAL_C_CFG"] --> C["③ 과제<br/>관측 · 행동 · 보상 · 끝"] --> D["④ 래퍼<br/>RslRlVecEnvWrapper"] --> E["⑤ 학습<br/>OnPolicyRunner (PPO)"]
    end
    E --> OUT["결과물<br/>model_*.pt · exported/policy.onnx<br/>+ 관측·행동 정의 (params/)"]
    WHY -.-> LAB
```

## 핵심 개념과 원리

### 1. 피지컬 AI 는 "범위"의 이름이다

- 피지컬 AI 는 특정 기술이 아니라 **물리 세계에서 인지 → 판단 → 행동**을 하는 AI 전체를 가리키는 말이다. 그 안에는 인지 · 상태 추정 · 계획 · 제어 · 시뮬레이션 · 하드웨어가 모두 들어 있다.
- 강화학습(RL, Reinforcement Learning)과 모방학습(IL, Imitation Learning)은 피지컬 AI 의 정의가 아니라 **정책(policy)을 얻는 두 가지 방법**이다.
- 지금 흔히 쓰는 나눔: **하체 = 강화학습**(보상을 수식으로 적을 수 있고 시뮬레이션 전이가 잘 됨, 불안정 → 안정), **상체 = 모방학습**(보상 정의가 어렵고 접촉이 복잡해 시뮬레이션이 잘 안 맞음, 시연 → 기술). 경계에서는 섞인다 (하체의 DeepMimic · AMP 처럼 RL 안에 모방이 들어감).
- 두 정책의 차이는 **정답을 어디서 가져오는가**뿐이다. 행동은 같고, 모방 정책은 관측에 "정답 안내(참조 동작)"가 붙고 보상이 "그 동작을 얼마나 따라가나"로 바뀐다.

### 2. Reality Gap — 왜 예전에는 안 됐나

| 원인 | 내용 | 지금의 대응 |
|---|---|---|
| 접촉 · 마찰 모델 | 시뮬레이션은 이상적 물리 | 정교해진 물리 엔진 · Domain Randomization |
| **구동기(모터) 동역학** | 명령한 토크와 실제 관절 토크가 다름 — 실제로는 이 영향이 더 컸음 | **QDD 모터** · Actuator Model(실측 System ID) |
| RL 이 물리 엔진의 허점을 찾아냄 | 보상만 높이는 "편법 걸음"이 생김 | 잡음 · 무작위화 · 보상 페널티 항 |

실물에서 직접 학습하면 50 Hz 기준 수 일~수 개월 연속 가동이 필요하고, **리셋(넘어진 로봇 세우기)을 사람이 해야** 하며, 무작위 토크 탐색으로 학습보다 하드웨어가 먼저 망가진다. 그래서 시뮬레이션에서 배우고 실물로 옮긴다.

### 3. QDD — 반사 관성이 감속비의 제곱으로 커진다

관절 쪽에서 본 모터 회전자의 관성(반사 관성)은 감속비 $N$ 의 제곱에 비례한다.

$$J_{\text{ref}} = N^2 \cdot J_m$$

- 숫자 예시 (가정 — 측정값 아님): 같은 회전자 관성 $J_m = 1.0\times10^{-4}\ \text{kg·m}^2$ 이면
  - QDD $1{:}10$ → $J_{\text{ref}} = 10^2 \times 10^{-4} = 0.01\ \text{kg·m}^2$
  - 전통 서보 $1{:}100$ → $J_{\text{ref}} = 100^2 \times 10^{-4} = 1.0\ \text{kg·m}^2$ — **100배** 무겁게 느껴짐
- 감속비가 작으면 관절이 덜 딱딱하고(백드라이브 가능), 마찰 · 백래시 왜곡이 작아서 $\tau \approx K_t \cdot I_q$ (FOC 전류 명령으로 토크 예측)가 잘 맞는다.
- **정확히 말하면**: QDD 모터가 시뮬레이션 모터처럼 동작한다는 뜻이 아니라, **모델링이 쉬워져 Sim-to-Real Gap 을 줄이기 유리하다**는 뜻이다.

> [!TIP]
> 면접 대비 연결 — "왜 협동로봇 · 휴머노이드는 고감속 서보 대신 QDD 를 쓰나?" 에 위 식 하나로 답할 수 있다. 반사 관성 · 마찰이 작으면 **임피던스 제어**(힘 · 위치를 스프링처럼 다루는 제어)와 충돌 안전에도 유리하다.

### 4. Isaac Lab 의 한 스텝과 보상 계산

Isaac Lab 은 Isaac Sim 위에서 돌아가는 로봇 학습 틀이다 (`./isaaclab.sh -p 스크립트.py` = Isaac Sim 의 파이썬으로 실행). Isaac Gym · OIGE · Orbit 를 하나로 합친 것.

- **상태(state)** 는 시뮬레이터가 계산한 참값, **관측(observation)** 은 거기에 잡음을 더해 정책에 넘기는 값이다. 실물 센서는 완벽하지 않으므로 학습 중에 잡음을 넣는다 (재생용 `-Play-` 환경은 잡음 · 밀기를 끈다).
- ANYmal-C 관측 48 = 몸통 선속도 3 + 각속도 3 + 중력 방향 3 + 속도 명령 3 + 관절 각도 12 + 관절 속도 12 + 지난 행동 12.
  - **몸통 선속도는 실물에 직접 재는 센서가 없다** → 실물에서는 상태 추정기(IMU + 다리 기구학)가 계산해 준다.
- 한 스텝의 보상 = 모든 항의 **(함수 값 × 가중치 × dt)** 의 합. $dt = 0.005\ \text{s} \times 4\ (\text{decimation}) = 0.02\ \text{s}$.

| 보상 항 (내 학습 설정에서 읽음 ✅) | 가중치 | 뜻 |
|---|---:|---|
| `track_lin_vel_xy_exp` | 1.0 | 명령한 앞뒤·좌우 속도 따라가기 |
| `track_ang_vel_z_exp` | 0.5 | 명령한 회전 속도 따라가기 |
| `feet_air_time` | 0.5 | 발을 0.5초 넘게 들어야 점수 (질질 끌지 않게) |
| `flat_orientation_l2` | -5.0 | 몸통 기울어짐 |
| `lin_vel_z_l2` | -2.0 | 위아래 출렁임 |
| `undesired_contacts` | -1.0 | 허벅지 등이 땅에 닿음 |
| `ang_vel_xy_l2` · `action_rate_l2` · `dof_torques_l2` · `dof_acc_l2` | -0.05 · -0.01 · -2.5e-5 · -2.5e-7 | 흔들림 · 급한 행동 변화 · 큰 토크 · 큰 가속 |

`_exp` 항은 오차가 0 이면 1, 커질수록 0 에 가까워지고, `_l2` 항은 값을 제곱해 음수 가중치로 깎는다.

$$r_{\text{track}} = \exp\!\left(-\frac{\lVert v_{\text{cmd}} - v \rVert^2}{\sigma^2}\right),\quad \sigma = 0.5$$

- 숫자 예시: 속도 오차 $0.5\ \text{m/s}$ → $\exp(-0.25/0.25) = e^{-1} = 0.368$, 여기에 가중치 $1.0$ 과 $dt = 0.02$ 를 곱하면 그 스텝의 점수는 $0.00736$.
- 오차 $0.1\ \text{m/s}$ → $\exp(-0.01/0.25) = 0.961$ → 스텝 점수 $0.0192$.
- **받는 점수만 있으면** 큰 토크 · 급한 움직임 · 출렁임을 막을 항이 없다 → 깎는 항을 함께 둬서 "걷되 얌전하게" 걷게 만든다.

### 5. 과제를 짜는 두 방식 — Direct vs Manager-Based

| | Direct | Manager-Based |
|---|---|---|
| 보상 | 함수 하나에서 식을 직접 계산 (`compute_rewards()`) | 항 목록(`RewardsCfg`)을 설정으로 적고 매니저가 계산 |
| 장점 | 빠르고 자유로움 · 한 파일에서 전부 보임 | 항을 빼거나 바꾸기 쉬움 · **항별 값이 따로 기록됨** |
| 이 과정 | STEP 2 진자 | STEP 4 PL-2M 팔 (Reach) |
| 이름 규칙 | `Isaac-<과제>-<로봇>-Direct-v0` | `Isaac-<과제>-<로봇>-v0` (`-Play-` 가 붙으면 재생용) |

같은 Cartpole 이 두 방식으로 모두 들어 있어 비교할 수 있다. 보상 다섯 항 · 가중치는 같지만 **끝 조건(Direct 만 막대 각도로 끝냄)과 리셋(Manager-Based 만 카트 위치 · 속도까지 무작위)이 달라** 학습 속도 차이를 보상 숫자로 비교하면 안 된다.

## 수업 흐름 · 실습 체크리스트

| 단원 | 목표 | 핵심 확인 결과 | 상태 |
|---|---|---|:---:|
| **1-1 · 1-2 개념** | 피지컬 AI 범위 · Reality Gap · QDD · Isaac Lab 구조 | 위 개념 1~4 정리 | ✅ |
| **1-3 설치** | Isaac Lab `v2.3.2` + `rsl_rl` · `skrl 1.4.3` | `~/nvidia_dli/IsaacLab` · `_isaac_sim` 링크 · 학습 실행으로 설치 확인 | ✅ |
| **1-4 · 1-5 둘러보기** | 환경 168개 · 데모 로봇 · Ray caster · 접촉 · 카메라 센서 | 센서 데모의 모양(shape)과 갱신 주기 읽기 | ✅ |
| **1-6 다리 로봇 학습** | ANYmal-C 평지 보행 300회 학습 · TensorBoard · 재생 | `20.74` · `963.1` 스텝 · `exported/policy.onnx` 생성 | ✅ |
| **1-7 두 방식** | Cartpole Direct vs Manager-Based 코드 · 학습 비교 | 개념 5 정리 | ✅ |
| **1-8 핑크랩 진자** | 로터리 역진자 띄우기 · 공진 흔들기 · 무작위 정책 | STEP 2 · 3 준비 | ✅ |

## 실습별 실행 결과

### 1-3 설치에서 꼭 지킬 순서

```bash
cd ~/nvidia_dli
git clone -b v2.3.2 https://github.com/isaac-sim/IsaacLab.git
cd IsaacLab && ln -s ~/nvidia_dli/isaacsim _isaac_sim
./isaaclab.sh -p -m pip install --no-build-isolation flatdict==4.0.1   # 본체보다 먼저
./isaaclab.sh --install none                                           # 쓰지 않는 RL 라이브러리 수 GB 생략
./isaaclab.sh -p -m pip install -e "source/isaaclab_rl[skrl,rsl-rl]"
./isaaclab.sh -p -m pip install "skrl==1.4.3"                          # 빠뜨리면 정책 재생에서 멈춤
```

- `flatdict==4.0.1` 은 소스 묶음만 있어 설치 때 빌드한다. 빌드용으로 새로 받는 최신 `setuptools` 에는 `pkg_resources` 가 없어 실패하는데, **본체(`isaaclab`)만 조용히 빠지고 나머지는 설치되어** 지나치기 쉽다 → `pip list | grep -i 'isaaclab\|flatdict'` 로 `isaaclab 0.54.2` 줄을 꼭 확인한다.

### 1-5 센서 데모에서 읽은 숫자

| 센서 | 설정 | 읽은 값 · 모양 |
|---|---|---|
| Ray caster (라이다 흉내) | 100채널 · 상하 ±90° · 좌우 ±90° · 1° 간격 · 1/60 s 갱신 | 로봇 한 대에 광선 **18,100개** → `ray_hits_w` 모양 `(환경 수, 18100, 3)` · 물리 충돌이 아니라 메시 교차 계산이라 빠름 |
| 접촉 센서 | `history_length=6` · `filter_prim_paths_expr` 로 상자와의 힘만 따로 | 발이 상자를 누르는 z 힘 약 **107 N** (강의 화면) · 1-6 의 `feet_air_time` 이 이 센서로 잼 |
| 카메라 3종 | 보통 · Tiled · Ray caster 카메라 (640×480) | Tiled Rendering = 모든 환경의 영상을 큰 이미지 한 장으로 렌더링 → 수천 대 카메라 학습 가능 · `--enable_cameras` 없으면 오류로 멈춤 |

### 1-6 ANYmal-C 평지 보행 학습 (✅ 2026-12-09 직접 실행)

```bash
cd ~/nvidia_dli/IsaacLab
./isaaclab.sh -p scripts/reinforcement_learning/rsl_rl/train.py --task Isaac-Velocity-Flat-Anymal-C-v0 --headless
./isaaclab.sh -p -m tensorboard.main --logdir logs/rsl_rl/anymal_c_flat     # localhost:6006
./isaaclab.sh -p scripts/reinforcement_learning/rsl_rl/play.py --task Isaac-Velocity-Flat-Anymal-C-Play-v0 --num_envs 32 --load_run 2026-12-09_11-58-59
```

| 반복 | 0 | 30 | 60 | 100 | 150 | 200 | 299 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Mean reward | -0.58 | -2.93 | 0.69 | 11.35 | 17.75 | 19.80 | **20.74** |
| 평균 에피소드 길이 (스텝) | 13 | 208 | 220 | 926 | 985 | 970 | **963** |
| 끝난 에피소드 중 몸통 접촉(넘어짐) 비율 | 0.00 | 0.74 | 0.99 | 0.67 | 0.06 | 0.06 | **0.06** |

- **세 구간**: 60회 무렵까지는 거의 모두 넘어지고(넘어짐 99%), 100회 무렵 넘어지지 않는 법을 배워 길이가 900 스텝을 넘고, 150회 이후 넘어짐 6% 안팎에서 평평해진다. 강의에서 설명한 구간과 같은 모양이 내 PC 에서도 나왔다.
- **에피소드가 끝나는 이유**: 마지막에는 94.5% 가 `time_out`(20초를 다 채움), 5.5% 가 `base_contact`(넘어짐).
- **정책이 점점 확신을 갖는 모습**: 행동 잡음 표준편차(`Policy/mean_noise_std`)가 0.99 → 0.30 으로 줄었다. 처음에는 무작위로 탐색하다가 점점 정해진 걸음을 고른다는 뜻이다.
- 재생하면 `exported/policy.pt` · `exported/policy.onnx` 가 생긴다 (STEP 3 에서 실물로 옮길 때 씀).

![내 PC vs 강사 PC](assets/anymal_mine_vs_lecture.svg)

| 측정 항목 | 강사 PC (강의 자료) | 내 PC ✅ (RTX 5070 Ti Laptop 12 GB) |
|---|---:|---:|
| 마지막 Mean reward | 21.24 | **20.74** |
| 마지막 평균 에피소드 길이 | 982.1 | **963.1** |
| 수집 속도 | 173,860 스텝/s | **약 60,600 스텝/s** (중앙값) |
| 학습 시간 (300회) | 174 s | **491 s** (수집 476 s + 정책 갱신 15 s) |

<details><summary>💡 왜 내 PC 가 3배 가까이 느린가?</summary>

- 반복 1회에 걸린 시간이 **수집(collection) 1.6 s + 학습(learning) 0.05 s** 였다. 즉 시간의 97% 는 신경망 갱신이 아니라 **물리 시뮬레이션으로 98,304 스텝을 모으는 데** 쓰였다.
- 그래서 속도 차이는 PPO 알고리즘이 아니라 GPU 의 물리 계산 성능(노트북 GPU 전력 · 클럭)에서 온다. 첫 반복만 4.0 s 로 느린 것은 GPU 초기화 · 캐시 때문.
- 최종 점수 차이(20.74 vs 21.24)는 무작위성 범위 안이다 — 같은 seed 라도 GPU · 드라이버가 다르면 부동소수 연산 순서가 달라 곡선이 조금씩 갈린다.
</details>

### train.py 를 읽으며 확인한 것

- `AppLauncher(args_cli)` 가 **맨 먼저** Isaac Sim 을 띄우고, 그 뒤에 `import isaaclab_tasks` 를 해야 과제 이름이 등록된다 (순서를 바꾸면 안 됨).
- 과제 이름 하나(`Isaac-Velocity-Flat-Anymal-C-v0`)에 **환경 클래스 · 환경 설정(`flat_env_cfg.py`) · 학습 설정(`rsl_rl_ppo_cfg.py`)** 이 `gym.register` 로 묶여 있다. 명령 옵션을 주지 않은 값(4096대 · 300회 · 50회마다 저장)은 모두 설정 파일에서 온다.
- 결과 폴더 `logs/rsl_rl/anymal_c_flat/<날짜_시각>/` 에 곡선 기록 · 정책 파일 · 설정(`params/`)이 함께 있다. **정책 파일만으로는 부족하고 관측 · 행동의 정의가 같이 있어야** 다른 곳에서 정책을 쓸 수 있다.

### 1-8 핑크랩 로터리 역진자

- 팔(모터가 수평으로 돌림) + 진자(모터 없음, 자유 회전). 진자 각도 0° = 아래로 매달림 · 180° = 똑바로 섬.
- 정해 둔 박자로 팔을 흔들면(`--hz`, 기본 2.8) 진자가 크게 흔들리는 빠르기가 따로 있다(공진). 하지만 **박자만으로는 올라갔다 다시 떨어진다** — 세우려면 지금 각도 · 속도를 보고 팔을 움직이는 규칙, 즉 **정책**이 필요하다. 그것을 STEP 2 에서 학습한다.
- 관절 두 개 · 행동 하나라 학습이 빠르면서도 모터 · 마찰 · 지연 · 센서가 모두 있어 **실물과의 차이가 그대로 드러나는** 교재다.

## 막힌 것 · 기억할 것

- 학습 결과 폴더 이름은 PC 마다 다르다 (`--load_run` 에 내 폴더 이름을 넣어야 함). 강의 화면의 `2026-12-03_22-49-50` 은 예시.
- `-Play-` 가 없는 과제 이름으로 재생하면 4096대 · 잡음 · 밀기가 그대로 켜져 화면이 매우 느리다.

## 해 볼 것

- [x] 1-6 ANYmal-C 평지 보행 300회 학습 · TensorBoard 곡선 · 32대 재생 (✅)
- [ ] 50회째 정책(`--checkpoint .../model_50.pt`)을 재생해 학습 곡선의 같은 자리(넘어짐 99%)와 걸음을 견주어 보기
- [ ] 보상 항 하나(`feet_air_time` 가중치 0.5 → 0)를 빼고 학습해 발을 끄는지 확인 (항별 기록 `Episode_Reward/*` 비교)
- [ ] 1-7 Cartpole Direct · Manager-Based 학습을 내 PC 에서 돌려 에피소드 길이로 비교
