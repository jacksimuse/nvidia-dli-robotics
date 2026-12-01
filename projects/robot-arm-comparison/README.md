---
type: project
title: 로봇팔 3종 픽앤플레이스 비교
date: 2026-11-13
project: robot-arm-comparison
tags: [franka, ur5e, kinova]
status: wip
code_repo: https://github.com/Zero-Iron-J/pickNplace
related: []
---

# 로봇팔 3종 픽앤플레이스 비교

> 코드는 팀 저장소 [`Zero-Iron-J/pickNplace`](https://github.com/Zero-Iron-J/pickNplace) 에 올립니다.
> 이 폴더에는 **내 실험 기록·회고만** 남깁니다 (팀 코드 복사 금지).

## 한 줄 요약
- Control 팀 주간 과제(2026-11-13~18): 연습 데이터에 많이 쓰이는 로봇팔 3종으로 픽앤플레이스 최적 동선·끝점 좌표를 코드로 구현해 비교.

## 대상
| 로봇팔 | 선택 이유 |
|---|---|
| Franka Panda | Isaac Sim 프로젝트에서 이미 사용 |
| UR5e | 산업 현장 대표 협동로봇 |
| Kinova Gen3 | 연구·데이터셋에서 자주 쓰이는 7축 팔 |

## 비교 항목
| 항목 | Franka | UR5e | Kinova Gen3 |
|---|---|---|---|
| 자유도(DoF, Degrees of Freedom) |  |  |  |
| 최적 동선 길이 |  |  |  |
| 끝점 좌표 오차 |  |  |  |
| 사이클 시간 |  |  |  |

## 진행 현황
| 날짜 | 내용 | 상태 |
|---|---|---|
| 2026-11 | 팀 저장소 초대, 3종 선정 | ✅ |

## 기록
- 실험: [`experiments/`](experiments/)

## 다음 단계
- 3종 결과 수치를 EXP 문서로 정리하고 위 비교 표 채우기
