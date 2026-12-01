# 기록 규칙 (CONVENTIONS)

## 1. 문서 종류와 위치

| 종류(`type`) | 위치 · 파일 이름 | 만드는 명령 | 상태(`status`) 값 |
|---|---|---|---|
| `log` 작업 로그 | `logs/YYYY/MM/YYYY-MM-DD_<slug>.md` | `/log` | `done` · `wip` · `blocked` |
| `experiment` 실험 | `projects/<프로젝트>/experiments/EXP-001_<slug>.md` (프로젝트별 번호) | `/exp` | `success` · `failed` · `partial` · `wip` |
| `troubleshooting` 문제 해결 | `troubleshooting/TS-001_<slug>.md` (전체 번호) | `/trouble` | `solved` · `workaround` · `open` |
| `concept` 개념 노트 | `docs/concepts/<slug>.md` + `labs/<slug>/index.html` | `/concept` | `wip` · `done` |
| `part` 부품 카드 | `docs/parts/<분류>/<slug>.md` + `docs/parts/<분류>/img/` | `/part` | `wip` · `done` |
| `weekly` 주간 정복 | `capstone/weekly/YYYY-Www_<slug>.md` (ISO 주차) | `/weekly` | `planned` · `wip` · `done` |
| `project` 프로젝트 | `projects/<slug>/README.md` | `new_doc.py project` | `planned` · `wip` · `paused` · `done` |
| `roadmap` 로드맵 | `roadmap/<slug>.md` | 직접 작성 | `wip` · `done` |

부품 분류(`<분류>`) 예: `actuator`(모터·감속기) · `sensor` · `gripper` · `compute`(Jetson·Thor) · `drive`(드라이버·EtherCAT) · `mechanical`

## 2. frontmatter (모든 기록 문서 맨 위)

```yaml
---
type: experiment                 # 위 표의 종류
id: EXP-004                      # experiment · troubleshooting 만
title: 큐브 질량 0.05kg에서 파지 시 밀림
date: 2026-12-01                 # 작성일 (KST)
project: isaac-sim-franka-pick-place   # projects/ 폴더 이름, 없으면 general
tags: [isaac-sim, grasp, friction]     # 영문 소문자
status: failed
related: [TS-002, EXP-003]       # 관련 문서 번호 (선택)
---
```

## 3. 슬러그 · 태그
- 슬러그: 영문 소문자, 숫자, `-` 만. 예: `wsl-ros2-discovery`
- 태그: 영문 소문자. 자주 쓰는 태그 — `ros2` `moveit2` `nav2` `isaac-sim` `unity` `urdf` `ik` `kinematics` `grasp` `wsl` `mcp` `deux` `franka` `ur20` `scara` `amr` `vision`

## 4. 코드는 어디에 두나

| 경우 | 위치 |
|---|---|
| 스크립트 몇 개 수준 (Isaac Sim 스크립트, 실습 코드) | `projects/<프로젝트>/src/` |
| 자체 빌드가 있는 큰 프로젝트 (Unity 프로젝트, ROS2 워크스페이스) | **별도 저장소**로 만들고, 프로젝트 README의 `code_repo`에 링크 |
| 팀 공동 작업 | 팀 저장소에 올리고 여기는 내 기록·회고만 |

## 5. 그림 · 영상 · 큰 파일
- 그림: 문서 옆 `media/`(프로젝트) 또는 `img/`(부품) 폴더. PNG/JPG, 2MB 이하 권장. 파일 이름은 `EXP-004_before.png` 처럼 문서 번호로 시작.
- 영상·USD·메시: Git LFS(`.gitattributes`에 등록됨) 또는 YouTube/드라이브 링크.
- 서드파티 모델: 출처와 라이선스 파일을 같은 폴더에 둔다.

## 6. 커밋 메시지

```
<종류>(<범위>): <요약>
```

| 종류 | 언제 |
|---|---|
| `log` | 작업 로그 |
| `exp` | 실험 기록 |
| `ts` | 문제 해결 기록 |
| `concept` | 개념 노트·실습 페이지 |
| `part` | 부품 카드 |
| `weekly` | 캡스톤 주간 기록 |
| `feat` / `fix` | 코드 추가 / 수정 |
| `docs` | README·규칙 등 그 밖의 문서 |
| `chore` | 설정·스크립트·폴더 정리 |

범위는 프로젝트 이름 또는 폴더 이름. 예:
- `exp(isaac-sim-franka-pick-place): EXP-004 큐브 질량 0.05kg 파지 실패`
- `ts(unity-digital-twin): TS-003 WSL ROS2 노드 탐색 실패 해결`
- `log: 2026-12-01 GitHub 기록 저장소 구성`

## 7. 브랜치
- 기본은 `main` 하나. 혼자 쓰는 기록 저장소라 바로 커밋한다.
- 크게 갈아엎는 실험 코드만 `exp/<slug>` 브랜치를 쓰고 끝나면 합친다.
