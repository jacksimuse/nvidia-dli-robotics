---
type: project
title: NVIDIA DLI 피지컬 AI 과정 (Isaac Sim SIL·HIL)
date: 2026-12-01
project: nvidia-dli-course
tags: [isaac-sim, ros2, sil, hil, vision]
status: wip
code_repo: 이 저장소 src/
related: [TS-001]
---

# NVIDIA DLI 피지컬 AI 과정 (Isaac Sim SIL·HIL)

## 한 줄 요약
- NVIDIA DLI(Deep Learning Institute) 과정을 Isaac Sim 5.1 · ROS 2 Jazzy · Ubuntu 24.04 로 옮긴 PinkLAB 강의의 **실습 코드** 모음.
- 📘 **강의 노트는 [`course/`](../../course/README.md)** 에 일차별로 정리 (이 README 는 코드 안내만).
- 강의 원본(PDF · HTML · 강사 배포 코드)은 저작권이 PinkLAB 에 있어 올리지 않는다.

## 코드 지도

| 일차 | 폴더 | 내용 | 노트 |
|:---:|---|---|---|
| 02 | [`src/day02/`](src/day02/) | SimpleRobot 주행 튜닝 · 질량 · 카메라 · 달 탐사 로버 게임 · URDF | [Day 02](../../course/day02.md) |
| 03 | [`src/day03/`](src/day03/) | Carter ROS 2 그래프 · RViz 코스 마커 · 라이다 뷰 · 랩 타이머 · 자율주행 · 서킷 테마 | [Day 03](../../course/day03.md) |
| 04 | [`src/day04/`](src/day04/) | UR10e + Robotiq 2F-140 픽앤플레이스 셀 (장면 생성 · Lula IK) | [Day 04](../../course/day04.md) |
| 05 | [`src/day05/`](src/day05/) | `/cmd_vel` → Nova Carter Action Graph 를 코드로 생성 | [Day 05](../../course/day05.md) |
| 06 | [`src/day06/`](src/day06/) | 영상 분할 마스크 → 사람 수 → `/cmd_vel` 속도 제어 노드 | [Day 06](../../course/day06.md) |

## 실행 방식

| 종류 | 실행 | 해당 파일 |
|---|---|---|
| Isaac Sim 안 스크립트 | Window > Script Editor 에서 열고 Run | day02 · day03 대부분, day05 |
| standalone | `~/nvidia_dli/isaacsim/python.sh <파일>` (새 창) | day04 |
| ROS 2 노드 | `source /opt/ros/jazzy/setup.bash && python3 <파일>` | day03 `course_markers.py`, day06 (컨테이너) |

## 환경
| 항목 | 값 |
|---|---|
| 시뮬레이터 | Isaac Sim 5.1 (`~/nvidia_dli/isaacsim`) |
| ROS 2 | Jazzy (호스트) · `ROS_DOMAIN_ID=27` |
| Isaac ROS | 4.0 개발 컨테이너 (`~/nvidia_dli/isaac_ros-dev` ↔ `/workspaces/isaac_ros-dev`) |

## 진행 현황
| 날짜 | 내용 | 상태 |
|---|---|---|
| 2026-11-25 | Day 02 주행 튜닝 · 달 탐사 로버 게임 | ✅ 측정으로 확인 |
| 2026-11-26 | Day 03 S자 코스 자율주행 1.6 m/s · 11.87 s · 충돌 0 | ✅ |
| 2026-11-27 | Day 04 UR10e 머그 픽앤플레이스 3/3 | ✅ headless 2회 |
| 2026-11-30 | Day 05 Action Graph 코드 재생성 ([로그](../../logs/2026/11/2026-11-30_action-graph-as-code.md)) | ✅ 원본과 차이 0건 |
| 2026-12-01 | Day 06 사람 수 기반 속도 제어 ([로그](../../logs/2026/12/2026-12-01_people-speed-control-and-lecture-notes.md)) | ✅ 가짜 마스크 · ⚠️ 실제 UNet 미확인 |

## 다음 단계
- 실제 UNet 출력으로 `src/day06/mask_counter.py` 속도 제어 확인 (Worker 를 Carter 앞으로 옮기며)
- `src/day05/build_cmdvel_graph.py` 를 빈 장면에서 실행해 teleop 운전 확인
- Day 07 HIL: 짝과 `ROS_DOMAIN_ID` 맞추기, 두 PC 간 DDS 전송 확인 ([TS-001](../../troubleshooting/TS-001_container-fastdds-shm.md) 참고)
