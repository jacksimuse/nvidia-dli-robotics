"""Day 09 자습 과제 9-3 — TwistStamped 시각 검사 · 수신 워치독 판단 로직 (ROS 미의존).

네트워크 지연 뒤 몰려오는 오래된 속도 명령을 버리고, 수신이 끊겨도 정지한다.
시간은 외부에서 주입하므로 pytest 로 시뮬레이터 · ROS 없이 결정론적으로 검증할 수 있다.

안전 규칙
  - 타임스탬프 누락(stamp <= 0) 명령은 버리고 0 출력
  - 오래된 명령(now - stamp > max_age)은 버리고 즉시 0 출력 (이전 속도 유지 금지)
  - 미래 시각 명령(stamp - now > max_future)은 시계 어긋남으로 판단해 버리고 0 출력
  - 수신 간격 워치독: 마지막 유효 명령 뒤 rx_timeout 초과 시 0 출력
  - NaN / Inf 입력 차단 및 선속도 · 각속도 상한 클램핑
  - 잘못된 설정은 시작 시 ValueError 로 거부
"""
from dataclasses import dataclass
from enum import Enum
import math


class StampState(str, Enum):
    WAIT = "WAIT"                              # 유효 명령 수신 전
    PASS = "PASS"                              # 정상 통과
    DROP_STALE = "DROP_STALE"                  # 오래된 명령 차단 → 0
    DROP_FUTURE = "DROP_FUTURE"                # 미래 시각 명령 차단 → 0
    DROP_MISSING_STAMP = "DROP_MISSING_STAMP"  # stamp 미기입 차단 → 0
    DROP_INVALID = "DROP_INVALID"              # NaN/Inf 입력 차단 → 0
    STOP_TIMEOUT = "STOP_TIMEOUT"              # 수신 끊김 워치독 → 0


@dataclass
class StampFilterConfig:
    max_age: float = 0.2         # s  이보다 오래된 명령은 폐기
    max_future: float = 0.05     # s  소폭 시계 오차 허용치 (초과 시 미래 시각으로 폐기)
    rx_timeout: float = 0.5      # s  새 유효 명령이 이 시간 동안 없으면 정지
    max_linear: float = 1.0      # m/s   방어적 선속도 상한
    max_angular: float = 2.0     # rad/s 방어적 각속도 상한

    def validate(self) -> None:
        for name in ("max_age", "rx_timeout", "max_linear", "max_angular"):
            v = getattr(self, name)
            if not (math.isfinite(v) and v > 0.0):
                raise ValueError(f"{name} 는 0 보다 큰 유한값이어야 합니다 (지금 {v})")
        if not (math.isfinite(self.max_future) and self.max_future >= 0.0):
            raise ValueError(f"max_future 는 0 이상이어야 합니다 (지금 {self.max_future})")
        if self.max_age > 2.0:
            raise ValueError(f"max_age 가 2.0 s 를 넘으면 오래된 명령을 막지 못합니다 (지금 {self.max_age})")
        if self.rx_timeout > 5.0:
            raise ValueError(f"rx_timeout 이 5.0 s 를 넘으면 정지가 너무 늦습니다 (지금 {self.rx_timeout})")


@dataclass
class FilterOutput:
    linear: float
    angular: float
    state: StampState
    age_ms: float | None
    dropped_stale: int
    dropped_future: int
    dropped_missing: int
    dropped_invalid: int


def _clamp(value: float, limit: float) -> float:
    if value > limit:
        return limit
    if value < -limit:
        return -limit
    return value


class StampFilterPolicy:
    def __init__(self, cfg: StampFilterConfig):
        cfg.validate()
        self.cfg = cfg
        self.state = StampState.WAIT
        self.lin = 0.0
        self.ang = 0.0
        self.last_valid_rx_t: float | None = None
        self.last_age_ms: float | None = None
        self.dropped_stale = 0
        self.dropped_future = 0
        self.dropped_missing = 0
        self.dropped_invalid = 0

    def _zero(self, state: StampState, age_ms: float | None) -> FilterOutput:
        self.state = state
        self.lin = 0.0
        self.ang = 0.0
        self.last_age_ms = age_ms
        return self._output()

    def _output(self) -> FilterOutput:
        return FilterOutput(
            linear=self.lin,
            angular=self.ang,
            state=self.state,
            age_ms=self.last_age_ms,
            dropped_stale=self.dropped_stale,
            dropped_future=self.dropped_future,
            dropped_missing=self.dropped_missing,
            dropped_invalid=self.dropped_invalid,
        )

    def on_command(self, stamp_sec: float, linear: float, angular: float, now_sec: float) -> FilterOutput:
        if not (
            math.isfinite(stamp_sec)
            and math.isfinite(now_sec)
            and math.isfinite(linear)
            and math.isfinite(angular)
        ):
            self.dropped_invalid += 1
            return self._zero(StampState.DROP_INVALID, None)

        if stamp_sec <= 0.0:
            self.dropped_missing += 1
            return self._zero(StampState.DROP_MISSING_STAMP, None)

        age = now_sec - stamp_sec
        age_ms = age * 1000.0

        if age > self.cfg.max_age:
            self.dropped_stale += 1
            return self._zero(StampState.DROP_STALE, age_ms)

        if -age > self.cfg.max_future:
            self.dropped_future += 1
            return self._zero(StampState.DROP_FUTURE, age_ms)

        self.state = StampState.PASS
        self.lin = _clamp(linear, self.cfg.max_linear)
        self.ang = _clamp(angular, self.cfg.max_angular)
        self.last_valid_rx_t = now_sec
        self.last_age_ms = age_ms
        return self._output()

    def step(self, now_sec: float) -> FilterOutput:
        """주기적 워치독 검사. 마지막 유효 명령 뒤 rx_timeout 초과 시 정지."""
        if not math.isfinite(now_sec):
            return self._zero(StampState.DROP_INVALID, None)

        if self.last_valid_rx_t is None:
            return self._zero(self.state if self.state != StampState.PASS else StampState.WAIT, self.last_age_ms)

        if now_sec - self.last_valid_rx_t > self.cfg.rx_timeout:
            return self._zero(StampState.STOP_TIMEOUT, self.last_age_ms)

        return self._output()
