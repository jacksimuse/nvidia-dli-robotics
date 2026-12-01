---
type: troubleshooting
id: TS-001
title: 컨테이너에서 호스트 Isaac Sim ROS 2 토픽 안 보임 — FastDDS 공유메모리
date: 2026-12-01
project: nvidia-dli-course
tags: [ros2, isaac-sim, docker, fastdds]
status: solved
related: []
---

# TS-001 · 컨테이너에서 호스트 Isaac Sim ROS 2 토픽 안 보임 — FastDDS 공유메모리

## 증상
Isaac Sim(호스트)은 Play 중이고 호스트에서는 `/clock` 이 잘 받아지는데, Isaac ROS 개발 컨테이너 안에서는 메시지를 하나도 못 받음.
`ros2 topic list` 는 (데몬 캐시 때문에) 토픽 이름을 보여 줘서 더 헷갈림.

```text
$ ros2 topic echo --once --no-daemon --field header /front_stereo_camera/left/image_rect_color
WARNING: topic [/front_stereo_camera/left/image_rect_color] does not appear to be published yet
Could not determine the type for the passed topic
```
`ros2 topic hz /unet/raw_segmentation_mask`, `ros2 topic echo /clock` 도 출력 없음.

## 환경
| 항목 | 값 |
|---|---|
| OS · 위치 | Ubuntu 24.04 호스트 + Isaac ROS 4.0 Docker 컨테이너 (`isaac_ros_dev_container`) |
| 관련 소프트웨어 · 버전 | Isaac Sim 5.1, ROS 2 Jazzy, `RMW_IMPLEMENTATION=rmw_fastrtps_cpp`, `ROS_DOMAIN_ID=27` |
| 컨테이너 설정 | `--network host`, `--ipc host`, 컨테이너 사용자 `root`(uid 0) / Isaac Sim 은 호스트 사용자 `choi` |

## 원인
- 추정(⚠️ 직접 증명은 안 함): FastDDS 는 같은 머신의 참여자끼리 **공유메모리(SHM) 전송**을 우선 쓴다. 컨테이너(root)와 호스트(choi)의 사용자가 달라 SHM 세그먼트 · 잠금 파일 권한이 맞지 않아 데이터가 오가지 않는다.
- 근거(✅ 확인됨): 같은 명령에 UDP 전송만 쓰도록 강제하니 바로 받아짐.
- 강의(6-1)는 `--network host` 라서 그대로 보인다고 설명하지만, 이 PC 에서는 아니었음.

## 해결
```bash
# 컨테이너 안에서, ROS 2 명령 · 노드 실행 전에
export FASTDDS_BUILTIN_TRANSPORTS=UDPv4
ros2 topic echo --once --no-daemon --field clock /clock
```
```text
sec: 138
nanosec: 933340579
```

## 확인 방법
- 위 명령으로 컨테이너에서 `/clock` 수신 ✅
- 이 설정으로 띄운 `mask_counter.py` 가 낸 `/cmd_vel` 을 Isaac Sim Carter 가 받아 실제로 이동 ✅ (x: -2.17 → -3.02 m)

## 시도했지만 안 된 것
- `ROS_DOMAIN_ID` 확인 — 호스트 · 컨테이너 · Isaac Sim 모두 27 로 같았음 (원인 아님).
- `ros2 topic list` 로 확인 — 데몬 캐시라 실제 수신 여부를 알 수 없음. `--no-daemon` 으로 메시지를 직접 받아 봐야 함.

## 재발 방지
- 컨테이너 터미널마다 `export FASTDDS_BUILTIN_TRANSPORTS=UDPv4` (UNet launch 터미널 포함). 컨테이너는 `--rm` 이라 매번 다시 해야 하므로 들어올 때 실행하는 설치 스크립트에 넣어 두기.
- Day 07 HIL(PC 두 대)은 어차피 네트워크(UDP) 전송이라 이 문제와 무관하지만, 같은 PC 안 컨테이너 ↔ 호스트 조합에서는 다시 생김.

## 검색 키워드
`does not appear to be published yet`, `Could not determine the type for the passed topic`, `FASTDDS_BUILTIN_TRANSPORTS`, `isaac-ros activate`, `shared memory`, `공유메모리`
