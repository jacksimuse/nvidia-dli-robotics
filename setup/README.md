# 🛠️ 실습 환경 · 코드 실행 방법

[← 전체 로드맵](../README.md)

## 환경

| 항목 | 값 |
|---|---|
| 장비 | ASUS ROG STRIX G16 — Ubuntu 24.04 (Windows 멀티부팅), RTX 5070 급, 드라이버 580+, RAM 32 GB+, SSD 여유 200 GB+ |
| 시뮬레이터 | Isaac Sim 5.1 (`~/nvidia_dli/isaacsim`) · Isaac Lab 2.3.2 |
| ROS 2 | Jazzy (호스트). `~/.bashrc` 에 `export ROS_DOMAIN_ID=<좌석 번호>` — 강의장 PC 끼리 토픽 섞임 방지 |
| Isaac ROS | 4.0 Docker 개발 컨테이너 (`isaac-ros activate`) |
| Python 가상환경 | `~/nvidia_dli/venv` (Day 01 실습) |

## 폴더 약속 (로컬)

```
~/nvidia_dli/
├─ isaacsim/              Isaac Sim 5.1
├─ IsaacSim-ros_workspaces/jazzy_ws   NVIDIA ROS 2 예제 워크스페이스 (Nav2 데모)
├─ dayNN/labs/            강사 배포 파일 (원본은 고치지 않음)
├─ work/dayNN/            내 작업 → 정리해서 이 저장소 dayNN/code/ 로
├─ lectures/dayNN/        강의 PDF · 슬라이드 (저장소에 올리지 않음)
└─ isaac_ros-dev/         ↔ 컨테이너 /workspaces/isaac_ros-dev (모델 · rosbag 유지)
```

## 코드 실행 방법

| 종류 | 실행 | 해당 코드 |
|---|---|---|
| Isaac Sim 안 스크립트 | Window > Script Editor 에서 열고 Run (탭끼리 Python 환경 공유) | Day 02 · 03 대부분, Day 05 |
| standalone 앱 | `~/nvidia_dli/isaacsim/python.sh <파일>` — Isaac Sim 창이 새로 뜸. 이미 켠 GUI 에서는 실행하지 않음 | Day 04 |
| ROS 2 노드 (호스트) | `source /opt/ros/jazzy/setup.bash && python3 <파일>` | Day 03 `course_markers.py` |
| ROS 2 노드 (컨테이너) | `export FASTDDS_BUILTIN_TRANSPORTS=UDPv4` 후 실행 ([TS-001](../troubleshooting/TS-001_container-fastdds-shm.md)) | Day 06 |

## 매번 하는 것 · 자주 막히는 것

- `source /opt/ros/jazzy/setup.bash` 는 **Isaac Sim 보다 먼저** (브리지가 이 환경의 Jazzy 라이브러리를 씀).
- Isaac Sim 은 한 번에 하나만 (두 개면 VRAM 부족). 처음 여는 장면은 에셋을 받느라 몇 분 걸림.
- Isaac ROS 컨테이너는 `--rm` → 첫 터미널을 닫으면 삭제. apt 설치는 들어올 때마다, 모델은 처음 한 번.
- 강의 PDF 의 **"공식 과정과 다른 점"** 박스를 먼저 읽기 — 버전 차이(4.5 · Humble ↔ 5.1 · Jazzy)로 막히는 곳이 거의 다 여기 ([정리표](../glossary/dli-exam.md#4-공식-과정45--humble--이-과정51--jazzy-차이--퀴즈-함정)).
- **"강사 PC" 수치**를 내 결과와 비교 — 크게 다르면 설정 문제 신호.
