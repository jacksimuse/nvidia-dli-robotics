"""Day 09 풀이 예제 9-1 — 키보드 텔레옵 판단 로직 (ROS 를 import 하지 않음).

키 입력 → 목표 속도 → 가감속 제한 → 발행할 속도.  시간은 밖에서 넣어 주므로
pytest 로 시뮬레이터 · ROS 없이 시나리오를 그대로 재현할 수 있다.

안전 규칙
  - 데드맨(hold-to-run): 마지막 이동 키 뒤 key_timeout 이 지나면 목표 0
  - 비상 정지(Space): 가감속 제한 없이 즉시 0
  - 가속은 천천히(max_accel), 감속은 빠르게(max_decel)
  - 속도 배율은 [min_scale, max_scale] 안에서만, 최고 속도는 max_linear · max_angular 를 넘지 않음
  - 설정이 잘못되면 시작하지 않는다 (ValueError)
"""
from dataclasses import dataclass
from enum import Enum

# 키 → (선속도 방향, 각속도 방향)
KEYMAP = {
    "w": (1.0, 0.0),
    "s": (-1.0, 0.0),
    "a": (0.0, 1.0),
    "d": (0.0, -1.0),
    "q": (1.0, 1.0),
    "e": (1.0, -1.0),
}
ESTOP_KEYS = (" ",)
FASTER_KEYS = ("+", "=")
SLOWER_KEYS = ("-", "_")
QUIT_KEYS = ("x", "\x03")      # \x03 = Ctrl+C (raw 모드에서는 글자로 들어옴)


class State(str, Enum):
    IDLE = "IDLE"          # 목표 0, 속도 0
    DRIVE = "DRIVE"        # 이동 키를 누르고 있음
    STOPPING = "STOPPING"  # 목표 0, 아직 감속 중
    ESTOP = "ESTOP"        # Space 로 즉시 정지한 직후 (다음 이동 키까지)


@dataclass
class TeleopConfig:
    linear_speed: float = 0.5     # m/s   배율 1.0 일 때 선속도
    angular_speed: float = 1.0    # rad/s 배율 1.0 일 때 각속도
    max_linear: float = 1.0       # m/s   배율을 올려도 넘지 않는 상한
    max_angular: float = 2.0      # rad/s
    max_accel: float = 1.0        # m/s²   선 가속
    max_decel: float = 2.0        # m/s²   선 감속 (정지 쪽은 더 빠르게)
    max_ang_accel: float = 4.0    # rad/s² 각 가감속
    key_timeout: float = 0.6      # s  키 반복 시작 지연(보통 0.5 s)보다 길어야 처음에 덜컥이지 않음
    scale_step: float = 0.1
    min_scale: float = 0.1
    max_scale: float = 2.0

    def validate(self):
        pos = ["linear_speed", "angular_speed", "max_linear", "max_angular", "max_accel",
               "max_decel", "max_ang_accel", "key_timeout", "scale_step", "min_scale", "max_scale"]
        for name in pos:
            v = getattr(self, name)
            if not (v > 0):
                raise ValueError(f"{name} 는 0 보다 커야 합니다 (지금 {v})")
        if self.min_scale > self.max_scale:
            raise ValueError("min_scale 이 max_scale 보다 큽니다")
        if self.linear_speed > self.max_linear:
            raise ValueError(f"linear_speed {self.linear_speed} > max_linear {self.max_linear}")
        if self.angular_speed > self.max_angular:
            raise ValueError(f"angular_speed {self.angular_speed} > max_angular {self.max_angular}")
        if self.key_timeout > 2.0:
            raise ValueError("key_timeout 이 2 s 를 넘으면 손을 떼도 너무 오래 달립니다")


@dataclass
class Output:
    linear: float
    angular: float
    state: State
    scale: float


def _approach(current, target, up, down, dt):
    """current 를 target 쪽으로, 크기가 커질 때는 up, 작아질 때는 down 한도로 옮긴다."""
    if dt <= 0:
        return current
    speeding_up = abs(target) > abs(current) and (current == 0 or (target > 0) == (current > 0))
    limit = (up if speeding_up else down) * dt
    delta = target - current
    if abs(delta) <= limit:
        return target
    return current + limit * (1 if delta > 0 else -1)


class TeleopPolicy:
    def __init__(self, cfg: TeleopConfig):
        cfg.validate()
        self.cfg = cfg
        self.scale = 1.0
        self.dir = (0.0, 0.0)
        self.last_move_t = None
        self.lin = 0.0
        self.ang = 0.0
        self.last_t = None
        self.estop = False
        self.quit = False

    # ---- 입력 -------------------------------------------------------------
    def on_key(self, key: str, t: float):
        c = self.cfg
        if key in KEYMAP:
            self.dir = KEYMAP[key]
            self.last_move_t = t
            self.estop = False
        elif key in ESTOP_KEYS:
            self.dir = (0.0, 0.0)
            self.last_move_t = None
            self.lin = self.ang = 0.0          # 가감속 제한 없이 즉시
            self.estop = True
        elif key in FASTER_KEYS:
            self.scale = min(round(self.scale + c.scale_step, 6), c.max_scale)
        elif key in SLOWER_KEYS:
            self.scale = max(round(self.scale - c.scale_step, 6), c.min_scale)
        elif key in QUIT_KEYS:
            self.quit = True

    # ---- 주기 처리 ----------------------------------------------------------
    def target(self, t: float):
        c = self.cfg
        if self.last_move_t is None or t - self.last_move_t > c.key_timeout:
            self.dir = (0.0, 0.0)
            self.last_move_t = None
        lin = min(c.linear_speed * self.scale, c.max_linear) * self.dir[0]
        ang = min(c.angular_speed * self.scale, c.max_angular) * self.dir[1]
        return lin, ang

    def step(self, t: float) -> Output:
        c = self.cfg
        dt = 0.0 if self.last_t is None else max(0.0, t - self.last_t)
        self.last_t = t
        tl, ta = self.target(t)
        self.lin = _approach(self.lin, tl, c.max_accel, c.max_decel, dt)
        self.ang = _approach(self.ang, ta, c.max_ang_accel, c.max_ang_accel, dt)

        if self.estop and self.lin == 0.0 and self.ang == 0.0:
            state = State.ESTOP
        elif tl != 0.0 or ta != 0.0:
            state = State.DRIVE
        elif self.lin != 0.0 or self.ang != 0.0:
            state = State.STOPPING
        else:
            state = State.IDLE
        return Output(self.lin, self.ang, state, self.scale)

    def stop_now(self):
        """종료 · 예외 때 쓰는 즉시 정지."""
        self.dir = (0.0, 0.0)
        self.last_move_t = None
        self.lin = self.ang = 0.0
