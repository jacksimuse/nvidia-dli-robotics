# 🧯 문제 해결 기록 (TS)

수업 실습 중 30분 넘게 막혔던 문제를 `TS-번호` 로 남깁니다. 같은 에러가 다시 나면 에러 문구로 검색하세요.

```bash
grep -ril "<에러 문구>" troubleshooting/
```

| 번호 | 일차 | 증상 | 해결 |
|---|:---:|---|---|
| [TS-001](TS-001_container-fastdds-shm.md) | 06 | Isaac ROS 컨테이너에서 호스트 Isaac Sim 토픽이 안 받아짐 | `export FASTDDS_BUILTIN_TRANSPORTS=UDPv4` |
