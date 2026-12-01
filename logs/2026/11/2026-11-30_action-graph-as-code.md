---
type: log
title: Action Graph 분석과 코드로 다시 만들기 (cmd_vel → Nova Carter)
date: 2026-11-30
project: nvidia-dli-course
tags: [isaac-sim, ros2, omnigraph]
status: done
related: []
---

# 2026-11-30 · Action Graph 분석과 코드로 다시 만들기 (cmd_vel → Nova Carter)

## 목표
- DLI 5-3 실습에서 GUI 로 따라 만든 `/cmd_vel` → Nova Carter Action Graph 가 어떻게 설계되어 있는지 이해한다.
- 같은 그래프를 Python 코드로 다시 만들 수 있게 한다.

## 한 일
1. Isaac Sim 브리지(`~/nvidia_dli/claude_bridge/isaac_exec.py`)로 실행 중인 장면의 `/World/ActionGraph` 노드 · 연결 · 입력값 · 그래프 설정을 읽어 분석.
2. 같은 그래프를 `og.Controller.edit()` 한 번으로 만드는 스크립트 작성 → [`src/build_cmdvel_graph.py`](../../../projects/nvidia-dli-course/src/day05/build_cmdvel_graph.py) (원본 위치 `~/nvidia_dli/work/day05/build_cmdvel_graph.py`).
3. 스크립트로 `/World/ActionGraph_verify` 사본을 만들어 원본과 비교한 뒤 사본 삭제.

## 결과
| 항목 | 상태 | 근거 (명령·수치·스크린샷) |
|---|---|---|
| 스크립트로 만든 그래프 = GUI 원본 | ✅ 확인됨 | 사본 비교: 노드 11개, 연결 13개, 입력값 전부, 그래프 설정(execution evaluator, simulation pipeline) **차이 0건** |
| 스크립트로 새 장면에 처음부터 만들어 운전 | ⚠️ 작성만 함(미확인) | 사본 비교만 했고, 빈 장면에서 실행 후 teleop 운전은 안 해 봄 |

## 그래프 구조 (분석 결과)
```
① 트리거   OnPlaybackTick ─┬─▶ ROS2SubscribeTwist (topic cmd_vel, ROS2Context 로 Domain ID)
                           └─▶ ArticulationController (매 프레임 명령 적용)
③ 변환     linearVelocity → ScaleToFromStageUnits → BreakVector3.x
           angularVelocity → BreakVector3.z
④ 로직     DifferentialController (wheelRadius 0.14, wheelDistance 0.413, maxLinear 2.0, maxAngular 3.0)
⑤ 출력     ConstantToken×2 → ConstructArray[joint_wheel_left, joint_wheel_right] → ArticulationController(/Nova_Carter/chassis_link)
```
- 실행 흐름(언제) 연결 3개와 데이터 흐름(무엇을) 연결 10개로 나뉨 → 총 13개. (강의 5-3 표는 12개로 셈)

## 배운 것
- `ConstructArray` 의 두 번째 입력 `inputs:input1` 은 **동적 속성**이라 코드에서는 `CREATE_ATTRIBUTES` 로 직접 만들어야 함 — GUI 의 Make Array "+" 버튼과 같은 일. 빠지면 5-3 의 `shape mismatch` 경고가 남.
- `og.Controller.edit()` 는 `CREATE_NODES` → `CREATE_ATTRIBUTES` → `SET_VALUES` → `CONNECT` 네 섹션으로 GUI 작업을 그대로 옮길 수 있음.
- 로봇 · 토픽이 바뀌면 스크립트 맨 위 설정값(관절 이름 · 바퀴 반지름 · 간격 · 토픽)만 고치면 다른 차동 구동 로봇에도 재사용 가능.
- 그래프를 코드로 만들거나 지우면 Stage 가 "수정됨" 상태가 되므로 저장할 때 주의.

## 바뀐 파일
| 파일 | 변경 내용 |
|---|---|
| `projects/nvidia-dli-course/src/day05/build_cmdvel_graph.py` | Action Graph 생성 스크립트 (2026-12-01 에 저장소로 복사) |
| (저장소 밖) `~/nvidia_dli/work/day05/build_cmdvel_graph.py` | 원본 |

## 다음 할 일
- [ ] 빈 장면 + Nova Carter 에서 스크립트만으로 그래프를 만들고 teleop 으로 운전되는지 확인
- [ ] 같은 스크립트를 3일차 URDF Carter(관절 `left_wheel` · `right_wheel`, 간격 0.62)에 적용해 보기
