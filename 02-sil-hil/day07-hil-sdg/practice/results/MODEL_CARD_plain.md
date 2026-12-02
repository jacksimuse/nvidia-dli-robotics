# 모델 카드 — palletjack 탐지 `plain`

| 항목 | 값 |
|---|---|
| 모델 | YOLO11n (Ultralytics) · COCO 사전학습에서 미세조정 · 입력 640 |
| 가중치 | `runs_v1/plain/weights/best.pt` |
| 학습 데이터 | `~/nvidia_dli/work/day07/ds_v1/plain/data.yaml` — 합성(Isaac Sim Replicator) 그림 82장 · 실제 사진 0장 |
| 데이터셋 | 분할표: `manifest.csv` (sha1 `c0530c85ee6e`) · 분할 방식: 프레임 ID 해시 (salt `day07-v1`) · val 10% · test 10% |
| 클래스 | `palletjack` 하나 |

## 성능 (공통 시험지)

| 셋 | 정밀도 P | 재현율 R | mAP50 | mAP50-95 | 처리 시간 (ms/장, PyTorch) |
|---|---|---|---|---|---|
| val (모델 선택용) | 0.599 | 0.588 | 0.619 | 0.457 | 2.05 |
| **test (최종 1회)** | **0.74** | **0.536** | **0.673** | **0.491** | 1.74 |
| 실제 창고 사진 LOCO | — | — | 정답 없음 | — | 42장 중 33장에서 67개 (conf 0.4) |

## 쓰는 곳 · 쓰면 안 되는 곳

- ✅ 연습 · 연구용: 창고 통로 영상에서 팔레트잭 위치를 2D 상자로 찾기 (로봇이 피하거나 다가갈 대상 후보)
- ❌ 안전 기능의 유일한 근거로 쓰지 않는다 (사람 · 장애물 회피는 별도 안전 센서 · 규격이 필요)
- ❌ 실제 사진으로 정량 검증되지 않음 — 실제 정답 상자로 잰 mAP 가 없다

## 알려진 한계

- 실제 사진에서 **철망 카고 · 선반 칸 · 천장 쪽 구조물을 팔레트잭으로 잡는 오탐** (합성 장면에 없던 물체 = 내용 차이)
- 학습 장면은 `Simple_Warehouse` 하나 · 팔레트잭 에셋 3종 → 다른 모양 · 색 · 창고 구조에서는 성능을 모름
- 상자 8px 미만은 학습에서 버림 → 아주 먼 팔레트잭은 못 찾을 수 있음

## 다시 만들기

```bash
python make_dataset.py ...   # DATASET_CARD.md 의 분할표 해시가 같아야 같은 데이터
yolo detect train model=yolo11n.pt data=<data.yaml> epochs=40 imgsz=640 batch=16 seed=0 deterministic=True
python evaluate.py --ds <ds> --model <이름>=<best.pt> --loco <LOCO 폴더>
```
