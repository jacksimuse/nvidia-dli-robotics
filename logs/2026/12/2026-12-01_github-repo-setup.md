---
type: log
title: GitHub 기록 저장소 구성
date: 2026-12-01
project: general
tags: [git, claude-code]
status: done
related: []
---

# 2026-12-01 · GitHub 기록 저장소 구성

## 목표
- 지금까지의 Physical AI 작업을 GitHub에 올리고, 앞으로 Claude Code 작업 내용이 같은 형식으로 계속 쌓이게 한다.

## 한 일
1. 저장소 구조 설계 — 프로젝트 / 작업 로그 / 실험(EXP) / 문제 해결(TS) / 개념 노트 + 실습 페이지 / 부품 카드 / 캡스톤 주간 기록 / 로드맵
2. 문서 종류별 템플릿과 frontmatter 규칙 작성 (`docs/CONVENTIONS.md`)
3. Claude Code 명령 8종 작성 (`/log` `/exp` `/trouble` `/concept` `/part` `/weekly` `/migrate` `/ship`) — 어느 폴더에서 작업해도 이 저장소에 기록되도록 사용자 전역 설치
4. 자동화 스크립트: 문서 생성(번호 자동), 목차 생성, 규칙 검사, 세션 시작 상태 요약
5. GitHub Actions: 푸시 때 규칙 검사, `labs/` 실습 페이지 GitHub Pages 배포
6. 기존 프로젝트 3개 README 작성 (Isaac Sim Franka, Unity 디지털트윈, 로봇팔 3종 비교)

## 결과
| 항목 | 상태 | 근거 |
|---|---|---|
| `new_doc.py` 문서 생성·번호 매김·오류 처리 | ✅ 확인됨 | 클라우드 작업 환경에서 실행 |
| `build_index.py` / `check_docs.py` | ✅ 확인됨 | 오류 0개 |
| Claude Code 슬래시 명령 실제 동작 | ⚠️ 작성만 함(미확인) | 내 PC에서 설치 후 확인 필요 |
| GitHub Actions | ⚠️ 작성만 함(미확인) | 첫 푸시 후 Actions 탭에서 확인 |

## 배운 것
- Unity 프로젝트·ROS2 워크스페이스처럼 빌드 산출물이 큰 코드는 별도 저장소로 두고, 기록 저장소에는 링크만 거는 편이 관리가 쉽다.

## 다음 할 일
- [ ] `SETUP.md` 대로 GitHub에 올리기
- [ ] `python3 scripts/install_claude.py` 로 명령 설치
- [ ] 기존 자료를 `_inbox/` 에 모아 `/migrate` 실행
- [ ] Unity 트윈 별도 저장소 만들기
