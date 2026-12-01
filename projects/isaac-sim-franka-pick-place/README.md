---
type: project
title: Isaac Sim Franka 픽앤플레이스
date: 2026-11-13
project: isaac-sim-franka-pick-place
tags: [isaac-sim, franka, mcp]
status: wip
code_repo: 이 저장소 src/
related: []
---

# Isaac Sim Franka 픽앤플레이스

## 한 줄 요약
- Claude ↔ Isaac Sim을 MCP(Model Context Protocol, `isaacsim-mcp-server`)로 연결해 Franka Panda 픽앤플레이스를 구현하고, 시도마다 성공·실패를 실험 기록으로 남기는 프로젝트.

## 목표 · 범위
- Franka Panda로 큐브 집어 옮기기 (동선·끝점 좌표)
- 성공·실패 원인을 실험 단위(EXP)로 쌓아 다음 시도의 기준으로 삼기
- 이후 물류 라인 시나리오(AMR 입고 → DEUX 투입 → SCARA 분류 → UR20 팔레타이징)로 확장 → 시각화는 [Unity 디지털트윈](../unity-digital-twin/)으로 이어짐

## 구조
```
Claude (MCP 클라이언트) ──MCP──▶ isaacsim-mcp-server ──▶ Isaac Sim
                                                        └ Franka Panda + 큐브 + 테이블
```

## 환경
| 항목 | 값 |
|---|---|
| 시뮬레이터 | Isaac Sim (버전: 이관 시 기록) |
| 연결 | isaacsim-mcp-server |
| 로봇 | Franka Panda |

## 진행 현황
| 날짜 | 내용 | 상태 |
|---|---|---|
| 2026-11 | MCP로 Isaac Sim 연결, Franka 픽앤플레이스 시도 및 성공·실패 기록 | 🔄 |
| 2026-11 | 다음 과제: 큐브 마찰·질량 문제(집을 때 밀림) | 📝 |
| 2026-11 | 물리 시뮬레이션 시연은 Unity 디지털트윈으로 방향 전환 | ✅ 결정 |

## 기록
- 실험: [`experiments/`](experiments/) — 기존 성공·실패 기록은 `/migrate` 로 EXP-001부터 날짜 순으로 이관 예정
- 관련 로그·문제 해결: [`INDEX.md`](../../INDEX.md)의 이 프로젝트 항목

## 다음 단계
- 큐브 마찰계수·질량 변수 실험 (EXP로 기록)
- Unity 트윈의 "파지 보조" 방식과 마찰 기반 파지 결과 비교
