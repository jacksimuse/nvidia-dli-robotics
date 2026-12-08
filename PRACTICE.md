# 🏋️ 자습 방법 — 수업 다음 날 산업 예제로 다지기

[← 전체 로드맵](README.md)

수업 노트를 올린 뒤, 같은 일차 폴더에 `practice/` 를 만들어 **현장에서 실제로 부딪힐 상황**으로 다시 풀어 본다.
수업은 "기능이 돈다"까지, 자습은 **"남에게 넘길 수 있다"** 까지.

```
dayNN-<주제>/
├─ README.md          수업 노트
├─ code/              수업 실습 · 확장 코드
└─ practice/          자습
   ├─ README.md       🔧 풀이 예제 1~2개 + 📝 자습 과제 2~3개
   ├─ *.py            풀이 코드 · 테스트
   └─ results/        풀이 결과 (카드 · 보고서 · 측정값)
```

## 예제 형식

| | 🔧 풀이 예제 | 📝 자습 과제 |
|---|---|---|
| 내용 | 구현 · 실행 · 결과 · **실제로 겪은 함정**까지 | 상황 · 해야 할 것 · **합격 기준** · 힌트(접어 둠) |
| 끝난 기준 | 실행해서 확인한 숫자가 README 에 있음 (✅) | 합격 기준 체크박스가 모두 참 |

## 산업 수준 체크리스트 — 풀이 · 과제 모두 이 기준으로

| 관점 | 질문 |
|---|---|
| **요구사항** | 수업 코드의 어떤 점이 현장에서 문제가 되나? 그걸 숫자로 된 요구사항으로 바꿨나? |
| **안전 기본값** | 입력이 끊기거나 · 느려지거나 · 설정이 틀리거나 · 프로그램이 꺼질 때 로봇이 안전한 쪽(정지 · 감속)으로 가나? |
| **테스트** | 로직을 ROS · 시뮬레이터 없이 테스트할 수 있게 나눴나? 테스트가 버그를 정말 잡는지(일부러 망가뜨려) 확인했나? |
| **통합 확인** | 단위 테스트와 별개로 실제로 실행해 봤나? (로그 · 종료 · 통신 버그는 실행해야 보인다) |
| **공정한 비교** | 비교하는 두 대상이 같은 데이터 · 같은 전처리 · 같은 장치 조건인가? 데이터 누수는 없나? |
| **측정** | 평균이 아니라 p95 · 최악값을 봤나? 측정 조건(장치 · 부하)을 결과에 적었나? |
| **재현성** | 시드 · 버전 · 분할표 해시 · 실행 명령이 남아 있어 다른 사람이 같은 숫자를 낼 수 있나? |
| **문서** | 모델 카드 · 데이터셋 카드 · 보고서에 "쓰면 안 되는 곳"과 "알려진 한계"가 있나? |
| **환경 보호** | 수업 환경(가상환경 · 패키지 버전)을 바꾸지 않았나? 바꿔야 하면 `pip install --dry-run` 으로 먼저 확인했나? |
| **실무 제어 확장 (Tier 3)** | 핵심 안전·제어 노드를 C++(`rclcpp_lifecycle` · `ComposableNode`) 및 `ros2_control` 로 추상화했고, 제어 주기 지터(p99)를 쟀나? |

## 자습 목록

| 일차 | 상황 | 🔧 풀이 예제 | 📝 자습 과제 |
|:---:|---|---|---|
| [06](02-sil-hil/day06-isaac-ros-segmentation/practice/) | 사람과 통로를 같이 쓰는 창고 AMR | 6-1 안전 감속 노드 고도화 (히스테리시스 · 워치독 · `/diagnostics` · pytest) | 6-2 rosbag 회귀 테스트 · 6-3 화면 영역별 감속 |
| [07](02-sil-hil/day07-hil-sdg/practice/) | 합성 데이터 탐지 모델을 로봇 팀에 넘기기 | 7-1 누수 없는 데이터셋 · 모델 카드 · 7-2 배포 형식별 지연 예산 | 7-3 오탐 줄이기 SDG · 7-4 실제 조건 지연 · 7-5 FP16 · INT8 |
| [09](03-sim-interfaces/day09-ros2-sensors-teleop/practice/) | 정비 모드에서 사람이 직접 모는 AMR | 9-1 데드맨 키보드 텔레옵 (손 떼면 정지 · 비상 정지 · 가감속 · 종료 시 0 · 통합 확인) · 9-3 `TwistStamped` 오래된 명령 필터 | 9-2 받는 쪽 워치독 |
| [10](03-sim-interfaces/day10-nav2-sil-testing/practice/) | 창고 다중 AMR 배송 SIL 자동 검증 | 14-5 챌린지 ①~⑦ 풀이 (42/42 PASS · 테이블 재배치 · 큐브 2개 · 병렬 실행 · 단계 진행 · limo 밀기) | carter2 테이블 각도 일반화 · 의도적 FAIL 검증 · 교차로 우선순위 |

## 실무 도약 트랙 (Lab A~H)

수업 일차 자습을 넘어 실무 로봇 제어(C++ · `ros2_control` · Nav2 · MoveIt 2 · Isaac Lab Sim-to-Real · OpenUSD) 수준으로 확장하는 단계별 트랙이다.

| 단계 | Lab | 주제 | 핵심 스택 |
|---|:---:|---|---|
| Phase 1 | **Lab A** | `ros2_control` 하드웨어 추상화 | `ros2_control` · `topic_based_ros2_control` |
| Phase 1 | **Lab B** | C++ Safety & Control Lifecycle 노드 | `rclcpp_lifecycle` · `ComposableNode` · `gtest` · PlotJuggler |
| Phase 1 | **Lab C** | Nav2 + Isaac ROS `nvblox` 자율주행 SIL | Nav2 MPPI · `collision_monitor` · `isaac_ros_nvblox` |
| Phase 1 | **Lab D** | MoveIt 2 + `cuMotion` + MTC 매니퓰레이션 | MoveIt 2 · MTC · `isaac_ros_cumotion` · FoundationPose |
| Phase 2 | **Lab E** | Isaac Lab 커스텀 태스크 · DR Ablation | Isaac Lab 2.3.2 · RSL-RL PPO · Domain Randomization |
| Phase 2 | **Lab F** | Sim-to-Real 독립 ROS 2 정책 배포 | ONNX/TensorRT · 독립 제어 노드 · 안전 필터 |
| Phase 3 | **Lab G** | OpenUSD 로봇 에셋 자동 검증·조립 CLI | `pxr` · `usdchecker` · `usd-validate` · NCP-OUSD |
| Phase 3 | **Lab H** | ROS 2 ↔ Kit App Streaming 디지털 트윈 | Kit 107.3 · WebRTC · `/joint_states` · 원격 E-Stop |
