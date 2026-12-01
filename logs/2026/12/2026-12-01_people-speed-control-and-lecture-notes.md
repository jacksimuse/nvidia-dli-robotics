---
type: log
title: mask_counter 사람 수 기반 속도 제어 · DLI Day05–06 강의 자료 정리
date: 2026-12-01
project: nvidia-dli-course
tags: [isaac-sim, ros2, vision, amr]
status: done
related: [TS-001]
---

# 2026-12-01 · mask_counter 사람 수 기반 속도 제어 · DLI Day05–06 강의 자료 정리

## 목표
- 6-5 확장 과제를 한 단계 더: 영상 분할 마스크의 **사람 수**에 따라 Nova Carter 속도를 정해 `/cmd_vel` 로 직접 제어.
- 다운로드 폴더의 Day05 · Day06 강의 zip 을 한 폴더로 정리하고, PDF 내용을 요약.

## 한 일
1. Isaac Sim 브리지(`~/nvidia_dli/claude_bridge`, 127.0.0.1:8226)로 장면 확인 — `carter_warehouse_apriltags_worker.usd`, `/World/Nova_Carter_ROS/differential_drive` 그래프가 `/cmd_vel` 구독, `maxLinearSpeed=1.0`.
2. 컨테이너에서 토픽이 안 받아지는 문제 → `FASTDDS_BUILTIN_TRANSPORTS=UDPv4` 로 해결 ([TS-001](../../../troubleshooting/TS-001_container-fastdds-shm.md)).
3. `mask_counter.py` 수정 ([`src/mask_counter.py`](../../../projects/nvidia-dli-course/src/day06/mask_counter.py)):
   - 사람 픽셀(클래스 1)의 연결 성분(`cv2.connectedComponentsWithStats`)을 세어 사람 수로 사용, 화면 0.2% 미만 덩어리는 잡음으로 버림.
   - 속도표 `speeds=[0.5, 0.3, 0.15, 0.0]` (0명 · 1명 · 2명 · 3명 이상, m/s).
   - 사람 픽셀이 15% 넘으면 가깝다고 보고 정지 (`near_ratio`).
   - 10 Hz 로 `/cmd_vel` 발행, 마스크 1초 끊기면 정지, 종료 시 정지 명령. `/speed_hint` 에 문자열도 발행.
4. UNet 노드가 꺼져 있어 가짜 마스크(960×544, 사람 0명/2명 사각형)를 발행해 시험.
5. `~/Downloads` 의 Day zip 2개를 `~/nvidia_dli/lectures/day05`, `day06` (`pdf/` · `present/` · `labs/` · `TITLE.txt`)로 정리, 원본 zip 삭제.
6. PDF 10개를 읽고 [프로젝트 README](../../../projects/nvidia-dli-course/README.md) 에 강의 노트 · 활용법 정리. 원본 PDF · HTML 은 저작권 때문에 저장소에 올리지 않음.

## 결과
| 항목 | 상태 | 근거 (명령·수치·스크린샷) |
|---|---|---|
| 가짜 마스크 0명 → 0.5 m/s, Carter 전진 | ✅ 확인됨 | `/cmd_vel linear.x = 0.5`, chassis x: -2.169 → -3.021 m |
| 가짜 마스크 2명 → 0.15 m/s | ✅ 확인됨 | 로그 `people=2 person=4.6% → speed=0.15 m/s (2명)` |
| 마스크 끊김 → 정지 | ✅ 확인됨 | 2초 뒤 `/cmd_vel linear.x = 0.0` |
| 실제 UNet 출력 · Worker 이동으로 속도 변화 | ⚠️ 작성만 함(미확인) | UNet launch 가 꺼져 있었음 |
| 강의 자료 정리 · 요약 | ✅ 확인됨 | `~/nvidia_dli/lectures/day05`, `day06` |

## 막힌 것 · 해결
- 컨테이너 ↔ 호스트 Isaac Sim 통신 안 됨 → [TS-001](../../../troubleshooting/TS-001_container-fastdds-shm.md)

```bash
export FASTDDS_BUILTIN_TRANSPORTS=UDPv4
python3 /workspaces/isaac_ros-dev/mask_counter.py --ros-args -p use_sim_time:=true
```

## 배운 것
- Isaac Sim 예제 장면의 Carter 는 이미 `/cmd_vel` 구독 그래프가 있어서, ROS 노드에서 Twist 만 보내면 제어됨 — SIL 의 핵심(소프트웨어는 실제 로봇과 동일).
- 사람 "비율"과 "수"는 다르다: 겹친 두 사람은 한 덩어리로 세어짐(6-4 에서도 겹친 작업자가 한 덩어리). 가까움은 비율로, 혼잡도는 수로 판단하는 게 맞음.
- 속도 명령은 마지막 값이 유지되므로 입력이 끊길 때 정지시키는 워치독이 꼭 필요.
- sim time 이 실제보다 느리게 흐름(이 PC 에서 장면이 무거움) → 타이머 · 지연 계산은 `use_sim_time:=true` 기준으로.

## 바뀐 파일
| 파일 | 변경 내용 |
|---|---|
| `projects/nvidia-dli-course/README.md` | 새 프로젝트, Day05–06 강의 노트 · 활용법 |
| `projects/nvidia-dli-course/src/day06/mask_counter.py` | 사람 수 기반 `/cmd_vel` 속도 제어 노드 |
| `troubleshooting/TS-001_container-fastdds-shm.md` | 컨테이너 FastDDS 공유메모리 문제 |
| (저장소 밖) `~/nvidia_dli/isaac_ros-dev/mask_counter.py` | 위 src 와 같은 코드 (컨테이너 실행용) |
| (저장소 밖) `~/nvidia_dli/lectures/` | 강의 자료 정리 |

## 다음 할 일
- [ ] UNet launch 를 띄우고 Worker 를 Carter 앞으로 옮기며 실제 속도 변화 확인
- [ ] `speeds` · `min_blob` · `near_ratio` 튜닝, 사람 위치(화면 중앙 여부)도 반영할지 검토
- [ ] shuffleseg 모델과 비교 (6-5 해 볼 것)
