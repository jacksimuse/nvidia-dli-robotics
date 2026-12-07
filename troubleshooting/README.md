# 🧯 문제 해결 기록 (TS)

수업 실습 중 30분 넘게 막혔던 문제를 `TS-번호` 로 남깁니다. 같은 에러가 다시 나면 에러 문구로 검색하세요.

```bash
grep -ril "<에러 문구>" troubleshooting/
```

| 번호 | 일차 | 증상 | 해결 |
|---|:---:|---|---|
| [TS-001](TS-001_container-fastdds-shm.md) | 06 | Isaac ROS 컨테이너에서 호스트 Isaac Sim 토픽이 안 받아짐 | `export FASTDDS_BUILTIN_TRANSPORTS=UDPv4` |
| [TS-002](TS-002_rviz-lidar-domain-graph.md) | 09 | RViz 에 Nova Carter 라이다 점 구름이 안 나옴 (도메인 불일치 + 라이다 그래프 연결 누락) | 도메인 27 로 통일 (`isaac-sim-ros.sh`), `cameraPrim`=`PandarXT_32_10hz` · `renderProductPath` 연결 |
| [TS-003](TS-003_omnigraph-set-not-saved-to-usd.md) | 09 | 코드(`og.Controller`)로 만든 차동 구동 그래프의 바퀴 이름이 USD 에 저장 안 됨 | 값을 USD 속성으로 직접 저장하도록 생성 스크립트 수정 |
| [TS-004](TS-004_lidar-clock-amcl-goal-rejected.md) | 10 | Nav2 목표가 0 초 만에 거절 (라이다 시각이 `/clock` 보다 160 초 앞서 AMCL 이 스캔을 버림 · `map` TF 없음) | 라이다 헬퍼 `resetSimulationTimeOnStop` · `fullScan` 켜고 Stop→Play, Nav2 lifecycle 다시 세우기 |
| [TS-005](TS-005_lidar-renderproduct-buildup.md) | 10 | Isaac Sim 화면이 뚝뚝 끊김 (라이다 RenderProduct 51 개 누적, 파일에도 저장됨) | Stop → `Replicator*` 삭제 → 저장 → 재시작 (실행 중 삭제 금지) |
| [TS-006](TS-006_delete-articulation-invalidates-physx-view.md) | 10 | 재생 중 limo 를 지우자 모든 로봇이 안 움직임 (`Simulation view object is invalidated`) | Stop→Play 로 복구, 관절 로봇은 지우지 말고 순간이동으로 재사용 |
