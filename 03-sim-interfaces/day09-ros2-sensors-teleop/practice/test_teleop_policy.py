"""Day 09 풀이 예제 9-1 테스트 — 요구사항 하나 = 테스트 하나.   실행:  python3 -m pytest -q"""
import pytest

from teleop_policy import State, TeleopConfig, TeleopPolicy

DT = 0.05   # 20 Hz


def hold(p, key, seconds, t0=0.0, repeat_delay=0.5, repeat_rate=30.0):
    """실제 키보드처럼: 처음 한 번 → repeat_delay 뒤부터 repeat_rate Hz 로 반복 입력. 매 주기 step."""
    outs, t = [], t0
    next_key = t0
    first = True
    while t < t0 + seconds - 1e-9:
        while next_key <= t + 1e-9:
            p.on_key(key, next_key)
            next_key += repeat_delay if first else 1.0 / repeat_rate
            first = False
        outs.append(p.step(t))
        t = round(t + DT, 9)
    return outs, t


def idle(p, seconds, t0):
    outs, t = [], t0
    while t < t0 + seconds - 1e-9:
        outs.append(p.step(t))
        t = round(t + DT, 9)
    return outs, t


def test_starts_idle_with_zero_command():
    p = TeleopPolicy(TeleopConfig())
    o = p.step(0.0)
    assert (o.linear, o.angular, o.state) == (0.0, 0.0, State.IDLE)


def test_holding_w_reaches_speed_without_jump():
    cfg = TeleopConfig()
    p = TeleopPolicy(cfg)
    outs, _ = hold(p, "w", 2.0)
    lins = [o.linear for o in outs]
    assert lins[-1] == pytest.approx(0.5)
    assert max(b - a for a, b in zip(lins, lins[1:])) <= cfg.max_accel * DT + 1e-9


def test_no_stutter_during_key_repeat_delay():
    """처음 누른 뒤 0.5 s 키 반복 공백 동안 멈추면 안 된다 (key_timeout 0.6 > 0.5)."""
    p = TeleopPolicy(TeleopConfig())
    outs, _ = hold(p, "w", 1.0)
    assert all(o.state == State.DRIVE for o in outs)


def test_release_stops_within_timeout_plus_decel():
    cfg = TeleopConfig()
    p = TeleopPolicy(cfg)
    _, t = hold(p, "w", 2.0)
    outs, _ = idle(p, 2.0, t)
    t_zero = next(i for i, o in enumerate(outs) if o.linear == 0.0) * DT
    # 마지막 키 입력은 t 직전 → 늦어도 key_timeout + v/decel (+ 한 주기) 안에 0
    assert t_zero <= cfg.key_timeout + 0.5 / cfg.max_decel + 2 * DT
    assert outs[-1].state == State.IDLE


def test_decel_is_faster_than_accel():
    cfg = TeleopConfig()
    p = TeleopPolicy(cfg)
    _, t = hold(p, "w", 2.0)
    outs, _ = idle(p, 2.0, t)
    lins = [o.linear for o in outs]
    drops = [a - b for a, b in zip(lins, lins[1:]) if a > b]
    assert max(drops) == pytest.approx(cfg.max_decel * DT)


def test_space_is_immediate_estop():
    p = TeleopPolicy(TeleopConfig())
    _, t = hold(p, "w", 2.0)
    p.on_key(" ", t)
    o = p.step(t)
    assert (o.linear, o.angular, o.state) == (0.0, 0.0, State.ESTOP)


def test_estop_cleared_by_next_move_key():
    p = TeleopPolicy(TeleopConfig())
    _, t = hold(p, "w", 1.0)
    p.on_key(" ", t)
    p.step(t)
    outs, _ = hold(p, "s", 1.0, t0=t + DT)
    assert outs[-1].state == State.DRIVE and outs[-1].linear < 0


def test_reverse_passes_through_zero_with_decel_limit():
    """전진 중 바로 후진 키: 방향 전환은 감속 한도로 0 을 지나야 한다 (급반전 금지)."""
    cfg = TeleopConfig()
    p = TeleopPolicy(cfg)
    _, t = hold(p, "w", 2.0)
    outs, _ = hold(p, "s", 2.0, t0=t)
    lins = [0.5] + [o.linear for o in outs]
    assert max(abs(b - a) for a, b in zip(lins, lins[1:])) <= cfg.max_decel * DT + 1e-9
    assert lins[-1] == pytest.approx(-0.5)


def test_speed_scale_is_clamped_by_max_linear():
    # 0.8 × 2.0 = 1.6 m/s 가 되려 하지만 max_linear 1.0 에서 막혀야 한다.
    # (기본값 0.5 × 2.0 = 1.0 은 상한과 같아서 상한이 없어도 통과 → 돌연변이 테스트로 발견)
    cfg = TeleopConfig(linear_speed=0.8, angular_speed=1.5)
    p = TeleopPolicy(cfg)
    for _ in range(50):
        p.on_key("+", 0.0)
    assert p.scale == cfg.max_scale
    outs, _ = hold(p, "q", 3.0)
    assert outs[-1].linear == pytest.approx(cfg.max_linear)
    assert outs[-1].angular == pytest.approx(cfg.max_angular)


def test_speed_scale_never_reaches_zero():
    cfg = TeleopConfig()
    p = TeleopPolicy(cfg)
    for _ in range(50):
        p.on_key("-", 0.0)
    assert p.scale == pytest.approx(cfg.min_scale)


def test_turn_in_place_and_arc():
    p = TeleopPolicy(TeleopConfig())
    outs, t = hold(p, "a", 1.0)
    assert outs[-1].linear == 0.0 and outs[-1].angular == pytest.approx(1.0)
    p2 = TeleopPolicy(TeleopConfig())
    outs, _ = hold(p2, "e", 2.0)
    assert outs[-1].linear == pytest.approx(0.5) and outs[-1].angular == pytest.approx(-1.0)


def test_unknown_key_does_not_extend_deadman():
    """다른 키를 눌러도 데드맨 시간이 늘어나면 안 된다."""
    cfg = TeleopConfig()
    p = TeleopPolicy(cfg)
    _, t = hold(p, "w", 1.0)
    for k in range(40):
        p.on_key("z", t + k * DT)
        o = p.step(t + k * DT)
    assert o.linear == 0.0


def test_quit_key_sets_flag_and_stop_now_zeroes():
    p = TeleopPolicy(TeleopConfig())
    hold(p, "w", 1.0)
    p.on_key("x", 1.0)
    assert p.quit
    p.stop_now()
    assert p.step(1.05).linear == 0.0


@pytest.mark.parametrize("field,value", [
    ("linear_speed", 0.0), ("max_decel", -1.0), ("key_timeout", 0.0),
    ("key_timeout", 5.0), ("linear_speed", 3.0), ("min_scale", 3.0),
])
def test_bad_config_refuses_to_start(field, value):
    cfg = TeleopConfig(**{field: value})
    with pytest.raises(ValueError):
        TeleopPolicy(cfg)
