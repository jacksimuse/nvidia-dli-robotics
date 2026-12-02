# 데이터셋 카드 — ds_v1

- 분할표: `manifest.csv` (sha1 `c0530c85ee6e`) · 분할 방식: 프레임 ID 해시 (salt `day07-v1`) · val 10% · test 10%
- 클래스: `palletjack` 하나 · 8px 미만 상자는 버림
- 누수 검사: 같은 그림 내용이 여러 분할에 있는 경우 **0건** (완전히 같은 그림 0장)

## 소스별 · 분할별 그림 수

| 소스 | 경로 | train | val | test |
|---|---|---|---|---|
| no_distractors | `sdg/v2_no_distractors` | 82 | 6 | 12 |
| warehouse | `sdg/v2_warehouse` | 403 | 58 | 39 |

## 분할별 요약

| 분할 | 그림 | 상자 | 상자 없는 그림 | 버린 작은 상자 |
|---|---|---|---|---|
| train | 485 | 1444 | 46 | 3 |
| val | 64 | 170 | 7 | 0 |
| test | 51 | 151 | 4 | 1 |

## 학습용 부분 데이터셋

| 이름 | 학습 소스 | train 그림 | train 상자 | 검증 · 시험 |
|---|---|---|---|---|
| plain | no_distractors | 82 | 236 | 공통 `common/val` · `common/test` |
| all | no_distractors, warehouse | 485 | 1444 | 공통 `common/val` · `common/test` |

> 모든 부분 데이터셋이 같은 val · test 를 쓰므로 모델끼리 점수를 바로 비교할 수 있다. test 는 모델 · 설정을 다 고른 뒤 **마지막에 한 번만** 본다.
