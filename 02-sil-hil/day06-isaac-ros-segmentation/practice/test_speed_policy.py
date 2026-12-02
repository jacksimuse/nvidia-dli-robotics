"""Day 06 풀이 예제 6-1 테스트 — 요구사항을 시나리오로 적은 것.   실행:  python3 -m pytest -q

테스트 하나 = 요구사항 하나. 실패하면 '어떤 안전 요구가 깨졌는지' 이름으로 바로 보인다.
"""
import pytest

from speed_policy import ERROR, OK, WARN, PolicyConfig, SpeedPolicy, State

DT = 0.1   # 인식 · 제어 모두 10 Hz 로 가정


def run(policy, frames, t0=0.0):
    """frames = [(people, ratio), ...] 를 10 Hz 로 넣고 매 프레임 step 결과를 돌려준다."""
    outs, t = [], t0
    for people, ratio in frames:
        policy.on_perception(people, ratio, t)
        outs.append(policy.step(t))
        t += DT
    return outs, t


def test_starts_stopped_until_first_input():
    p = SpeedPolicy(PolicyConfig())
    out = p.step(0.0)
    assert out.state == State.WAIT and out.cmd == 0.0 and out.level == WARN


def test_clear_path_ramps_up_to_max_speed_without_jump():
    p = SpeedPolicy(PolicyConfig())
    outs, _ = run(p, [(0, 0.0)] * 40)
    cmds = [o.cmd for o in outs]
    assert cmds[-1] == pytest.approx(0.5)
    assert max(b - a for a, b in zip(cmds, cmds[1:])) <= 0.3 * DT + 1e-9      # max_accel 지킴
    assert outs[-1].state == State.CLEAR and outs[-1].level == OK


def test_first_start_needs_confirmation():
    cfg = PolicyConfig(confirm_frames=5)
    p = SpeedPolicy(cfg)
    outs, _ = run(p, [(0, 0.0)] * 4)
    assert all(o.target == 0.0 for o in outs)                                 # 4프레임으로는 출발 안 함
    outs, _ = run(p, [(0, 0.0)], t0=0.4)
    assert outs[-1].target == pytest.approx(0.5)


def test_person_appears_slows_down_immediately():
    p = SpeedPolicy(PolicyConfig())
    _, t = run(p, [(0, 0.0)] * 40)                                            # 0.5 m/s 로 주행 중
    outs, _ = run(p, [(1, 0.03)], t0=t)
    assert outs[0].target == pytest.approx(0.3)                               # 첫 프레임에 바로 목표 감속
    assert outs[0].cmd < 0.5


def test_flicker_between_0_and_1_person_does_not_speed_up():
    """경계에 선 사람이 프레임마다 보였다 말았다 해도 빨라지면 안 된다 (속도 출렁임 방지)."""
    p = SpeedPolicy(PolicyConfig(confirm_frames=5))
    _, t = run(p, [(1, 0.03)] * 20)
    outs, _ = run(p, [(0, 0.0), (1, 0.03)] * 15, t0=t)
    assert all(o.target <= 0.3 + 1e-9 for o in outs)


def test_near_stop_has_hysteresis():
    p = SpeedPolicy(PolicyConfig(near_ratio=0.15, near_release=0.10, confirm_frames=3))
    _, t = run(p, [(1, 0.05)] * 20)
    outs, t = run(p, [(1, 0.16)], t0=t)
    assert outs[-1].state == State.STOP_NEAR and outs[-1].target == 0.0
    outs, t = run(p, [(1, 0.12)] * 10, t0=t)                                  # 0.15 아래지만 0.10 위 → 계속 정지
    assert all(o.state == State.STOP_NEAR for o in outs)
    outs, _ = run(p, [(1, 0.08)] * 3, t0=t)                                   # 0.10 아래 + 3프레임 확인 → 재출발
    assert outs[-1].state == State.PEOPLE and outs[-1].target == pytest.approx(0.3)


def test_emergency_stop_decelerates_fast():
    p = SpeedPolicy(PolicyConfig(max_decel=1.5))
    _, t = run(p, [(0, 0.0)] * 40)
    outs, _ = run(p, [(1, 0.3)] * 5, t0=t)
    assert outs[-1].cmd == 0.0                                                # 0.5 m/s → 0 을 0.5 s 안에


def test_lost_input_stops_with_error_and_restart_needs_confirmation():
    p = SpeedPolicy(PolicyConfig(timeout=1.0, confirm_frames=5))
    _, t = run(p, [(0, 0.0)] * 40)
    out = p.step(t + 1.2)                                                     # 1.2 s 동안 입력 없음
    assert out.state == State.STOP_STALE and out.level == ERROR and out.target == 0.0
    outs, _ = run(p, [(0, 0.0)] * 4, t0=t + 1.3)                              # 복구 직후 4프레임은 아직 정지
    assert all(o.target == 0.0 for o in outs)


def test_slow_perception_caps_speed():
    p = SpeedPolicy(PolicyConfig(min_hz=5.0, degraded_speed=0.15, confirm_frames=2))
    outs, t = [], 0.0
    for _ in range(10):                                                       # 2.5 Hz 로만 들어옴
        p.on_perception(0, 0.0, t)
        outs.append(p.step(t))
        t += 0.4
    assert outs[-1].state == State.DEGRADED and outs[-1].target == pytest.approx(0.15) and outs[-1].level == WARN


def test_more_people_than_table_uses_last_speed():
    p = SpeedPolicy(PolicyConfig())
    outs, _ = run(p, [(7, 0.05)] * 3)
    assert outs[-1].target == 0.0 and outs[-1].state == State.PEOPLE


@pytest.mark.parametrize("bad", [
    dict(speeds=[]),
    dict(speeds=[0.3, 0.5]),                      # 사람이 늘었는데 빨라짐
    dict(speeds=[0.5, -0.1]),
    dict(near_ratio=0.1, near_release=0.2),       # 히스테리시스 거꾸로
    dict(degraded_speed=0.9),                     # 최고 속도보다 큼
    dict(confirm_frames=0),
])
def test_invalid_config_is_rejected(bad):
    with pytest.raises(ValueError):
        PolicyConfig(**bad).validate()
