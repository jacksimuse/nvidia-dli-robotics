# 🤖 Physical AI Lab

로봇 제어(ROS 2 · MoveIt 2 · Nav2) 직무를 목표로 하는 **Physical AI 학습 기록**입니다.
지금은 NVIDIA DLI 로보틱스 과정(Isaac Sim 5.1 · ROS 2 Jazzy)을 들으며 배운 내용과 직접 확장한 실습을 정리하고 있습니다.

## 📘 수업 정리 — NVIDIA DLI 로보틱스 과정

**👉 [전체 지도 보기](course/README.md)**

| 일차 | 주제 | 내가 만든 것 |
|:---:|---|---|
| [01](course/day01.md) | 자율로봇 전체 그림 · 차동구동 · PID · A* | 강의 실습 실행 |
| [02](course/day02.md) | 첫 로봇 조립 · OmniGraph 조종 · ROS 2 센서 | 🌕 달 탐사 로버 게임, 주행 튜닝 (선회 5°/s → 60°/s) |
| [03](course/day03.md) | URDF 로봇 가져오기 · ROS 2 · RViz | 🏁 S자 코스 자율주행 1.6 m/s · 충돌 0 |
| [04](course/day04.md) | 통합 미션 — 로봇 + 물체 + 장면 | 🦾 UR10e 머그컵 픽앤플레이스 3/3 |
| [05](course/day05.md) | SIL · HIL 개념 · `/cmd_vel` 로 구동 | ⚙️ Action Graph 를 코드로 재생성 |
| [06](course/day06.md) | Isaac ROS 영상 분할 (UNet · TensorRT) | 🚶 사람 수 → 속도 제어 노드 |

## 📂 폴더

| 폴더 | 담는 것 |
|---|---|
| [`course/`](course/) | 일차별 수업 노트 (개념 · 다이어그램 · 함정 · 확장 실습 결과) |
| [`projects/nvidia-dli-course/src/`](projects/nvidia-dli-course/) | 일차별 실습 코드 |
| [`troubleshooting/`](troubleshooting/) | 문제 해결 기록 (`TS-번호`) — 에러 원문으로 검색 |
| [`logs/`](logs/) | 날짜별 작업 로그 · 데일리 |

## 🕒 최근 기록

<!-- INDEX:START -->

| 날짜 | 상태 | 종류 | 제목 | 프로젝트 |
|---|---|---|---|---|
| 2026-12-01 | ✅ | 문제 해결 | [TS-001 · 컨테이너에서 호스트 Isaac Sim ROS 2 토픽 안 보임 — FastDDS 공유메모리](troubleshooting/TS-001_container-fastdds-shm.md) | nvidia-dli-course |
| 2026-12-01 | ✅ | 작업 로그 | [mask_counter 사람 수 기반 속도 제어 · DLI Day05–06 강의 자료 정리](logs/2026/12/2026-12-01_people-speed-control-and-lecture-notes.md) | nvidia-dli-course |
| 2026-12-01 | ✅ | 작업 로그 | [2026-12-01 데일리](logs/2026/12/2026-12-01_daily.md) | general |
| 2026-11-30 | ✅ | 작업 로그 | [2026-11-30 데일리](logs/2026/11/2026-11-30_daily.md) | general |
| 2026-11-30 | ✅ | 작업 로그 | [Action Graph 분석과 코드로 다시 만들기 (cmd_vel → Nova Carter)](logs/2026/11/2026-11-30_action-graph-as-code.md) | nvidia-dli-course |

진행 중·막힌 항목 **0개** — 수업 정리는 [course/](course/README.md)

<!-- INDEX:END -->

> **표시 규칙** ✅ 직접 실행해서 확인 · ⚠️ 코드만 작성했거나 아직 확인 못 함
> 강의 원본(PDF · 슬라이드 · 강사 배포 코드)은 저작권이 PinkLAB 에 있어 올리지 않습니다.
