# Day 04 · 통합 미션 — 로봇 + 물체 + 장면 조립 (UR10e 픽앤플레이스)

[← Day 03](day03.md) · [전체 지도](README.md) · [Day 05 →](day05.md)

> **공식 과정** DLI 1 통합 실습 — 로봇 + 물체 + 카메라 장면 조립 미션 (LOUSD: Learn OpenUSD 로봇 예제 에셋 사용)
> **오늘의 질문** 로봇팔에 그리퍼를 붙이고, 창고 장면에 물체를 배치해, 실제로 집어 옮기게 하려면?
>
> ℹ️ 이 날의 강의 PDF 는 로컬에 없어 **내 실습 기록 위주**로 정리했습니다.

## 🎯 한 장 요약

```mermaid
flowchart LR
    A["🦾 UR10e<br/>+ Robotiq 2F-140<br/>(Robot Assembler)"] --> S["🏭 창고 장면<br/>small_warehouse<br/>+ 작업대 · 머그 · 상자"]
    S --> IK["🧮 Lula IK<br/>목표 위치 → 관절 각도"]
    IK --> PP["📦 픽앤플레이스<br/>머그 3개 → KLT 상자"]
```

## 🧩 1단계 · 그리퍼 조립과 IK 예제 고치기

| 문제 | 원인 | 해결 |
|---|---|---|
| Assembler 에서 붙이는 지점이 안 보임 | — | 브리지로 직접 조립, `ur.usd` 에 저장 |
| 창고를 가져오는데 `World` 가 없음 / Set as Default Prim 이 안 보임 | 빈 장면에는 기본 Prim 이 없음 | Xform `World` 를 만들고 기본 Prim 으로 지정 |
| `follow_target.py` IK 가 안 됨 ① | Task 클래스만 있고 **IK 솔버 · 메인 루프 · 로봇 모델 파일이 빠짐** | `follow_target_example.py` · `controller/ik_solver.py` · `rmpflow/` 를 함께 둠 |
| ② | standalone 스크립트(`SimulationApp`)를 이미 켠 GUI 안에서 실행 | 터미널에서 `isaacsim/python.sh` 로 실행 (새 창) |
| ③ 핵심 | 그리퍼가 `wrist_3_link` 안에 직접 붙어 **강체 안에 강체** → 물리 깨짐 (`missing xformstack reset when child of another enabled rigid body`) | Assembler 로 붙인 로봇으로 교체 |
| ④ | IK 용 URDF 는 그리퍼를 Z −90° 로, 실제 조립은 0° | URDF `ee_link_root_joint` 를 `rpy="0 0 0"` 으로 |

## 📦 2단계 · 픽앤플레이스 셀 (✅ headless 2회 연속 3/3)

```mermaid
flowchart LR
    H["준비 자세<br/>(관절 공간)"] --> AP["머그 위<br/>접근"] --> DN["하강"] --> G["잡기"] --> UP["들기"]
    UP --> MV["상자 위<br/>이동"] --> DR["내려놓기"] --> RL["놓기"] --> RT["복귀"]
    RT -->|"× 3"| AP
```

**성공률이 오른 과정** (`RESULT 완료: n/3`)

| 단계 | 결과 | 고친 것 |
|---|:---:|---|
| 처음 | 0/3 | 창고 바닥 메시가 동적 물체를 못 받침 → 머그 · 상자가 바닥을 뚫음 → **보이지 않는 충돌 바닥** 추가 |
| | 0/3 | 팔을 뻗은 초기 자세에서 직선 이동 → 경로가 몸통 통과 → **관절 공간으로 준비 자세 먼저** |
| | 1/3 | 그리퍼가 공구상자 손잡이(z 0.94)를 침 → **이동 높이 1.25 m**, 공구상자를 바닥으로 |
| | 2/3 | 파지 높이 → 그리퍼 충돌 메시 직접 측정 (손끝 0.208 m) → **손끝이 상판 위 1.2 cm** |
| 최종 | **3/3** | 손가락 힘 기본 1000 → 패드가 머그를 파고들어 튕겨냄 → **40 으로** + 잡는 동안 임시 고정 조인트 |

| 주요 값 | |
|---|---|
| 이동 속도 `SPEED` | 0.35 m/s |
| 이동 높이 `SAFE_Z` | 1.25 m |
| 그리퍼 힘 `GRIP_EFFORT` | 40 N·m |
| 물리 주기 | 1/120 s |

**배운 것**
- 🔑 시뮬레이션 그리퍼는 마찰만으로 안정적으로 들기 어렵다 → 손가락 사이에 물체가 **실제로 있을 때만** 임시 Fixed Joint 로 붙이는 방식이 Isaac 데모에서 흔함 (우회임을 알고 쓰기).
- 🔑 IK 는 "어디로"만 풀어 줌 → **어떤 경로로** 가는지(관절 공간 vs 직선)와 **장애물 높이**는 따로 설계해야 함.
- 장면 배치를 코드로 만들면([`build_scene.py`](../projects/nvidia-dli-course/src/day04/build_scene.py)) 위치를 바꿔 다시 생성하기 쉽다.

**남은 점** ⚠️ 상자 안 머그가 기울어져 쌓임 · 머그 하나가 상자 바닥 아래로 몇 mm 파고듦 (원인 미확인)

```bash
~/nvidia_dli/isaacsim/python.sh build_scene.py                 # pick_place_cell.usd 생성
~/nvidia_dli/isaacsim/python.sh pick_place.py                  # GUI
~/nvidia_dli/isaacsim/python.sh pick_place.py --headless --test # 결과만
```

> IK 솔버(`controller/ik_solver.py`)와 `rmpflow/` 설정은 NVIDIA 예제(Apache-2.0) 그대로라 저장소에 넣지 않았다. `pick_place.py` 를 돌리려면 LOUSD 예제의 두 폴더를 같은 위치에 둔다.
