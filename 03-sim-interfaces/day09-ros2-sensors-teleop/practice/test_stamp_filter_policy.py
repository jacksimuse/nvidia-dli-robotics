"""Day 09-3 자습 과제 단위 테스트 — TwistStamped 시각 필터 · 워치독 (ROS 미의존)."""
import math
import pytest

from stamp_filter_policy import StampFilterConfig, StampFilterPolicy, StampState


def test_initial_step_is_wait_and_zero():
    p = StampFilterPolicy(StampFilterConfig())
    out = p.step(10.0)
    assert out.state == StampState.WAIT
    assert out.linear == 0.0 and out.angular == 0.0


def test_fresh_command_passes_with_age_ms():
    p = StampFilterPolicy(StampFilterConfig(max_age=0.2))
    out = p.on_command(stamp_sec=10.0, linear=0.4, angular=-0.3, now_sec=10.05)
    assert out.state == StampState.PASS
    assert out.linear == pytest.approx(0.4)
    assert out.angular == pytest.approx(-0.3)
    assert out.age_ms == pytest.approx(50.0)


def test_boundary_at_exact_max_age_passes():
    p = StampFilterPolicy(StampFilterConfig(max_age=0.2))
    out = p.on_command(stamp_sec=10.0, linear=0.5, angular=0.0, now_sec=10.2)
    assert out.state == StampState.PASS
    assert out.linear == pytest.approx(0.5)


def test_stale_command_is_dropped_and_stops_immediately():
    p = StampFilterPolicy(StampFilterConfig(max_age=0.2))
    # 먼저 정상 주행 중
    ok = p.on_command(stamp_sec=10.0, linear=0.5, angular=0.2, now_sec=10.02)
    assert ok.state == StampState.PASS and ok.linear == pytest.approx(0.5)

    # 0.25 s 오래된 명령 도착 → 이전 속도를 유지하지 않고 즉시 0
    stale = p.on_command(stamp_sec=10.0, linear=0.5, angular=0.2, now_sec=10.25)
    assert stale.state == StampState.DROP_STALE
    assert stale.linear == 0.0 and stale.angular == 0.0
    assert stale.dropped_stale == 1
    assert stale.age_ms == pytest.approx(250.0)


def test_future_command_beyond_tolerance_is_dropped():
    p = StampFilterPolicy(StampFilterConfig(max_future=0.05))
    out = p.on_command(stamp_sec=10.10, linear=0.5, angular=0.1, now_sec=10.0)
    assert out.state == StampState.DROP_FUTURE
    assert out.linear == 0.0 and out.angular == 0.0
    assert out.dropped_future == 1
    assert out.age_ms == pytest.approx(-100.0)


def test_small_future_skew_within_tolerance_passes():
    p = StampFilterPolicy(StampFilterConfig(max_future=0.05))
    out = p.on_command(stamp_sec=10.03, linear=0.3, angular=0.0, now_sec=10.0)
    assert out.state == StampState.PASS
    assert out.linear == pytest.approx(0.3)


def test_missing_stamp_is_dropped():
    p = StampFilterPolicy(StampFilterConfig())
    out = p.on_command(stamp_sec=0.0, linear=0.4, angular=0.0, now_sec=10.0)
    assert out.state == StampState.DROP_MISSING_STAMP
    assert out.linear == 0.0 and out.angular == 0.0
    assert out.dropped_missing == 1


@pytest.mark.parametrize("bad_lin,bad_ang", [
    (math.nan, 0.0),
    (0.0, math.inf),
    (-math.inf, 0.1),
])
def test_non_finite_velocity_is_blocked(bad_lin, bad_ang):
    p = StampFilterPolicy(StampFilterConfig())
    out = p.on_command(stamp_sec=10.0, linear=bad_lin, angular=bad_ang, now_sec=10.01)
    assert out.state == StampState.DROP_INVALID
    assert out.linear == 0.0 and out.angular == 0.0
    assert out.dropped_invalid == 1


def test_velocity_clamped_to_safety_limits():
    p = StampFilterPolicy(StampFilterConfig(max_linear=0.8, max_angular=1.5))
    out = p.on_command(stamp_sec=10.0, linear=2.5, angular=-3.0, now_sec=10.01)
    assert out.state == StampState.PASS
    assert out.linear == pytest.approx(0.8)
    assert out.angular == pytest.approx(-1.5)


def test_rx_timeout_stops_robot_when_commands_cease():
    p = StampFilterPolicy(StampFilterConfig(max_age=0.2, rx_timeout=0.5))
    p.on_command(stamp_sec=10.0, linear=0.5, angular=0.0, now_sec=10.05)

    still_ok = p.step(10.50)
    assert still_ok.state == StampState.PASS and still_ok.linear == pytest.approx(0.5)

    timed_out = p.step(10.56)
    assert timed_out.state == StampState.STOP_TIMEOUT
    assert timed_out.linear == 0.0 and timed_out.angular == 0.0


def test_recovery_after_stale_and_timeout():
    p = StampFilterPolicy(StampFilterConfig(max_age=0.2, rx_timeout=0.5))
    p.on_command(stamp_sec=10.0, linear=0.5, angular=0.0, now_sec=10.5)
    assert p.state == StampState.DROP_STALE

    p.step(11.2)
    fresh = p.on_command(stamp_sec=11.25, linear=0.4, angular=0.1, now_sec=11.30)
    assert fresh.state == StampState.PASS
    assert fresh.linear == pytest.approx(0.4)
    assert fresh.angular == pytest.approx(0.1)


@pytest.mark.parametrize("kwargs", [
    {"max_age": 0.0},
    {"max_age": -0.1},
    {"max_age": 3.0},
    {"max_future": -0.01},
    {"rx_timeout": 0.0},
    {"rx_timeout": 6.0},
    {"max_linear": 0.0},
    {"max_angular": -1.0},
])
def test_invalid_config_rejected(kwargs):
    with pytest.raises(ValueError):
        StampFilterPolicy(StampFilterConfig(**kwargs))
