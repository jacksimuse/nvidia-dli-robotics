"""Day 06 풀이 예제 6-1: 사람 인식 → 주행 속도 결정 로직 (ROS 없이 테스트 가능한 순수 Python).

산업용 AMR 의 '사람 감지 감속' 기능처럼 만든다.
  - 비대칭 응답: 더 위험한 쪽(감속 · 정지)은 즉시, 더 안전해 보이는 쪽(가속 · 재출발)은 confirm_frames 동안 확인 후
  - 히스테리시스: '가깝다(정지)' 판정은 near_ratio 이상에서 켜지고 near_release 미만에서야 꺼짐 → 경계에서 깜빡이지 않음
  - 가감속 제한: 명령 속도는 max_accel / max_decel 로만 바뀜 (급정지는 max_decel 이 크게)
  - 워치독: 입력이 timeout 초 끊기면 정지(STOP_STALE) · 입력 주기가 min_hz 미만이면 속도 상한(DEGRADED)

사용:
    policy = SpeedPolicy(PolicyConfig())
    policy.on_perception(people=1, ratio=0.03, t=12.3)   # 인식 결과가 올 때마다
    out = policy.step(t=12.35)                            # 제어 주기마다 → out.cmd, out.state, out.level
"""
from dataclasses import dataclass, field
from enum import Enum


class State(str, Enum):
    WAIT = "WAIT"                # 아직 입력이 한 번도 없음 → 정지
    CLEAR = "CLEAR"              # 사람 없음 → 최고 속도
    PEOPLE = "PEOPLE"            # 사람 수에 따라 감속
    STOP_NEAR = "STOP_NEAR"      # 사람이 가까움 → 정지
    DEGRADED = "DEGRADED"        # 인식 주기가 느림 → 속도 상한
    STOP_STALE = "STOP_STALE"    # 인식 입력 끊김 → 정지


OK, WARN, ERROR = 0, 1, 2        # diagnostic_msgs/DiagnosticStatus 의 level 과 같은 값


@dataclass
class PolicyConfig:
    speeds: list = field(default_factory=lambda: [0.5, 0.3, 0.15, 0.0])  # 사람 i명일 때 속도 [m/s], 마지막 = 그 이상
    near_ratio: float = 0.15       # 사람 픽셀 비율이 이 이상이면 정지
    near_release: float = 0.10     # 정지를 풀려면 이 미만으로 내려가야 함 (히스테리시스)
    confirm_frames: int = 5        # 더 빠른 속도로 올리기 전에 연속으로 확인할 프레임 수
    max_accel: float = 0.3         # [m/s²]
    max_decel: float = 1.5         # [m/s²] 감속은 가속보다 빠르게
    timeout: float = 1.0           # [s] 입력이 이만큼 끊기면 정지
    min_hz: float = 5.0            # 입력 주기가 이보다 낮으면 DEGRADED
    degraded_speed: float = 0.15   # DEGRADED 일 때 속도 상한 [m/s]
    hz_window: float = 2.0         # 입력 주기를 계산할 시간 창 [s]

    def validate(self):
        """잘못된 설정은 노드 시작 단계에서 막는다 (산업 현장에서는 '설정 실수 = 사고')."""
        errs = []
        if not self.speeds:
            errs.append("speeds 가 비어 있음")
        if any(s < 0 for s in self.speeds):
            errs.append("speeds 에 음수가 있음")
        if any(a < b for a, b in zip(self.speeds, self.speeds[1:])):
            errs.append("speeds 는 사람이 늘수록 같거나 작아야 함 (비증가)")
        if not 0 < self.near_release < self.near_ratio <= 1:
            errs.append("0 < near_release < near_ratio <= 1 이어야 함")
        if self.confirm_frames < 1 or self.max_accel <= 0 or self.max_decel <= 0 or self.timeout <= 0:
            errs.append("confirm_frames ≥ 1, max_accel · max_decel · timeout > 0 이어야 함")
        if self.speeds and not 0 <= self.degraded_speed <= self.speeds[0]:
            errs.append("degraded_speed 는 0 이상, 최고 속도 이하여야 함")
        if errs:
            raise ValueError("; ".join(errs))
        return self


@dataclass
class Output:
    cmd: float          # 이번 주기에 보낼 속도 명령 [m/s] (가감속 제한 적용)
    target: float       # 목표 속도 [m/s]
    state: State
    level: int          # OK / WARN / ERROR
    reason: str
    input_hz: float


class SpeedPolicy:
    def __init__(self, cfg: PolicyConfig):
        self.cfg = cfg.validate()
        self.cmd = 0.0
        self.last_t = None            # 마지막 step 시각
        self.last_input_t = None      # 마지막 인식 입력 시각
        self.input_times = []         # 최근 입력 시각들 (Hz 계산)
        self.near = False             # 히스테리시스 상태
        self.wanted = None            # 인식만 보고 정한 (상태, 목표)
        self.applied = (State.WAIT, 0.0)
        self.pending, self.pending_n = None, 0

    # ---------- 인식 입력 ----------
    def on_perception(self, people: int, ratio: float, t: float):
        c = self.cfg
        self.last_input_t = t
        self.input_times = [x for x in self.input_times if t - x <= c.hz_window] + [t]

        if self.near:
            self.near = ratio >= c.near_release
        else:
            self.near = ratio >= c.near_ratio

        if self.near:
            self.wanted = (State.STOP_NEAR, 0.0)
        elif people == 0:
            self.wanted = (State.CLEAR, c.speeds[0])
        else:
            self.wanted = (State.PEOPLE, c.speeds[min(people, len(c.speeds) - 1)])

        # 비대칭: 목표가 같거나 낮아지면 즉시 적용, 높아지면 confirm_frames 연속 확인 후 적용
        # (WAIT 의 목표는 0 이므로 첫 출발 · 끊김 뒤 재출발도 자동으로 '확인 후')
        if self.wanted[1] > self.applied[1]:
            self._confirm()
        else:
            self.applied, self.pending, self.pending_n = self.wanted, None, 0

    def _confirm(self):
        if self.pending == self.wanted:
            self.pending_n += 1
        else:
            self.pending, self.pending_n = self.wanted, 1
        if self.pending_n >= self.cfg.confirm_frames:
            self.applied, self.pending, self.pending_n = self.wanted, None, 0

    # ---------- 제어 주기 ----------
    def input_hz(self, t: float) -> float:
        ts = [x for x in self.input_times if t - x <= self.cfg.hz_window]
        if len(ts) < 2:
            return 0.0
        span = max(ts[-1] - ts[0], 1e-6)
        return (len(ts) - 1) / span

    def step(self, t: float) -> Output:
        c = self.cfg
        dt = 0.0 if self.last_t is None else max(t - self.last_t, 0.0)
        self.last_t = t
        hz = self.input_hz(t)

        if self.last_input_t is None:
            state, target, level, reason = State.WAIT, 0.0, WARN, "인식 입력을 기다리는 중"
        elif t - self.last_input_t > c.timeout:
            state, target, level, reason = State.STOP_STALE, 0.0, ERROR, f"인식 입력 끊김 {t - self.last_input_t:.2f}s"
            self.applied, self.pending, self.pending_n = (State.WAIT, 0.0), None, 0   # 복구 후 재출발은 다시 확인
            self.input_times = []
        else:
            state, target = self.applied
            level, reason = OK, {State.CLEAR: "사람 없음", State.PEOPLE: "사람 감지 → 감속",
                                 State.STOP_NEAR: "사람 가까움 → 정지", State.WAIT: "출발 확인 중"}[state]
            if state in (State.STOP_NEAR, State.WAIT):
                level = WARN
            if len(self.input_times) >= 3 and hz < c.min_hz and target > c.degraded_speed:
                state, target, level, reason = State.DEGRADED, c.degraded_speed, WARN, f"인식 주기 {hz:.1f} Hz < {c.min_hz}"

        # 가감속 제한
        if target > self.cmd:
            self.cmd = min(target, self.cmd + c.max_accel * dt)
        else:
            self.cmd = max(target, self.cmd - c.max_decel * dt)
        return Output(cmd=round(self.cmd, 4), target=target, state=state, level=level, reason=reason, input_hz=hz)
