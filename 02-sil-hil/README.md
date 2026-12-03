# DLI 2 · SIL · HIL 검증 (5~8일차)

[← 전체 로드맵](../README.md)

> 실제 로봇 없이 로봇 소프트웨어를 시험한다 — 먼저 개발 PC 에서(SIL), 다음엔 실제 로봇 컴퓨터에서(HIL).
> 공식 과정: Developing Robots With SIL in Isaac Sim (S-OV-31, L1~L8) · Leveraging ROS 2 and HIL in Isaac Sim (S-OV-32, L1~L4)

```mermaid
flowchart LR
    D5["Day 05<br/>SIL · HIL 개념<br/>/cmd_vel 로 구동"] --> D6["Day 06<br/>Isaac ROS 영상 분할<br/>rosbag → Isaac Sim 카메라"]
    D6 --> D7["Day 07<br/>HIL · SDG<br/>PC 두 대 · 합성 데이터"]
    D7 --> D8["Day 08 🎯<br/>Kit App Streaming<br/>브라우저로 디지털 트윈"]
```

| 일차 | 공식 범위 | 핵심 | 내 확장 실습 |
|:---:|---|---|---|
| [05](day05-sil-hil-ros2/) | SIL L1~L4 · HIL L1~L2 | SIL vs HIL, Twist · sim time, OmniGraph 로 Nova Carter 구동, USD API vs Core API | Action Graph 를 코드로 재생성 (원본과 차이 0건) |
| [06](day06-isaac-ros-segmentation/) | SIL L5~L8 | Isaac ROS 컨테이너 · PeopleSemSegNet · TensorRT · NITROS, 입력만 바꾸는 SIL | 사람 수 → 속도 제어 노드 |
| [07](day07-hil-sdg/) | HIL L3~L4 · SDG L1~L5 | PC A = Isaac Sim, PC B = 로봇 컴퓨터 (유선 LAN · `/diagnostics`), Replicator 로 합성 데이터 → YOLO 미세조정 | 두 모델을 같은 검증셋 · 실제 사진으로 재비교 (mAP50 0.95 vs 0.63) |
| [08](day08-kit-app-streaming/) | Kit App Streaming (S-OV-43) · DLI 2 리뷰 · 미션 | Kit 앱은 GPU 서버, 화면은 브라우저(WebRTC · 49100), 데이터는 JSON 메시지 · 컨테이너 · OKAS | USD Viewer 앱 첫 실행 81 s (강사 PC 449 s) 🔄 |

## 이 모듈에서 꼭 가져갈 것

- **SIL 의 핵심**: 소프트웨어(노드 · 엔진)는 그대로, **입력 토픽만** 바꾼다 (rosbag → 시뮬 카메라 → 실제 카메라).
- 속도 명령은 마지막 값이 유지된다 → `--once 0` 으로 멈추기 · 입력이 끊기면 멈추는 워치독.
- HIL 에서 Isaac ROS 인식은 CPU 를 0.5코어로 줄여도 버팀 → **병목은 GPU**. SDG 모델은 **같은 검증셋**으로 비교해야 공정하다.
- 같은 PC 안 컨테이너 ↔ 호스트는 FastDDS 공유메모리 문제가 날 수 있다 → [TS-001](../troubleshooting/TS-001_container-fastdds-shm.md).
