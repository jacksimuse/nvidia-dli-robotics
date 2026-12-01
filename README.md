# Physical AI Lab

로봇 제어(ROS2 · MoveIt2 · Nav2) 직무를 목표로 진행하는 **Physical AI 학습·프로젝트 기록 저장소**입니다.
시뮬레이션(Isaac Sim · Unity 디지털트윈)부터 캡스톤 로봇 DEUX 실물 제어까지의 과정, 실험의 성공·실패, 문제 해결 기록을 모두 남깁니다.

## 한눈에 보기

| 폴더 | 담는 것 |
|---|---|
| [`projects/`](projects/) | 프로젝트별 README · 실험 기록(`experiments/EXP-번호`) · 작은 코드 |
| [`logs/`](logs/) | 작업 세션 로그 (날짜별) — Claude Code `/log` 로 생성 |
| [`troubleshooting/`](troubleshooting/) | 문제 해결 기록 (`TS-번호`) — 에러 원문으로 검색 가능 |
| [`docs/concepts/`](docs/concepts/) | 이론 개념 노트 (회전행렬, 기구학 …) |
| [`docs/parts/`](docs/parts/) | 부품 카드 (모터·감속기·센서·그리퍼 …, 그림 포함) |
| [`labs/`](labs/) | 개념 노트와 짝을 이루는 실습 페이지(HTML) — GitHub Pages로 공개 |
| [`capstone/`](capstone/) | 캡스톤 디자인 주간 정복 주제 기록 |
| [`roadmap/`](roadmap/) | 로봇 제어 역량 보강 로드맵 |
| [`INDEX.md`](INDEX.md) | 전체 목차 (자동 생성) |

## 프로젝트

| 프로젝트 | 상태 | 요약 | 코드 위치 |
|---|---|---|---|
| [Isaac Sim Franka 픽앤플레이스](projects/isaac-sim-franka-pick-place/) | 진행 중 | MCP(Model Context Protocol)로 Isaac Sim을 제어해 Franka Panda 픽앤플레이스, 성공·실패 실험 기록 | 이 저장소 `src/` |
| [Unity 물류 라인 디지털트윈](projects/unity-digital-twin/) | 진행 중 | Unity + ROS2(WSL) 연동 물류 라인 트윈 (AMR · SCARA · UR20 · DEUX) | 별도 저장소 (README 참고) |
| [로봇팔 3종 픽앤플레이스 비교](projects/robot-arm-comparison/) | 진행 중 | Franka · UR5e · Kinova Gen3 최적 동선·끝점 좌표 비교 | 팀 저장소 `Zero-Iron-J/pickNplace` |

## 최근 기록

<!-- INDEX:START -->

| 날짜 | 상태 | 종류 | 제목 | 프로젝트 |
|---|---|---|---|---|
| 2026-12-01 | ✅ | 문제 해결 | [TS-001 · 컨테이너에서 호스트 Isaac Sim ROS 2 토픽 안 보임 — FastDDS 공유메모리](troubleshooting/TS-001_container-fastdds-shm.md) | nvidia-dli-course |
| 2026-12-01 | ✅ | 작업 로그 | [mask_counter 사람 수 기반 속도 제어 · DLI Day05–06 강의 자료 정리](logs/2026/12/2026-12-01_people-speed-control-and-lecture-notes.md) | nvidia-dli-course |
| 2026-12-01 | ✅ | 작업 로그 | [GitHub 기록 저장소 구성](logs/2026/12/2026-12-01_github-repo-setup.md) | general |
| 2026-12-01 | ✅ | 작업 로그 | [2026-12-01 데일리](logs/2026/12/2026-12-01_daily.md) | general |
| 2026-11-30 | ✅ | 작업 로그 | [2026-11-30 데일리](logs/2026/11/2026-11-30_daily.md) | general |
| 2026-11-30 | ✅ | 작업 로그 | [Action Graph 분석과 코드로 다시 만들기 (cmd_vel → Nova Carter)](logs/2026/11/2026-11-30_action-graph-as-code.md) | nvidia-dli-course |

진행 중·막힌 항목 **0개** — 전체 목록은 [INDEX.md](INDEX.md)

<!-- INDEX:END -->

## 기록 방법

- 규칙: [`docs/CONVENTIONS.md`](docs/CONVENTIONS.md)
- 처음 설정·업로드: [`SETUP.md`](SETUP.md)
- Claude Code 명령: `/log` `/exp` `/trouble` `/concept` `/part` `/weekly` `/migrate` `/ship`
